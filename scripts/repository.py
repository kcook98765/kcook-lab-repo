#!/usr/bin/env python3
"""Offline deterministic repository builder. No publication or source execution."""
from __future__ import annotations
import argparse
import approval_contract
import copy
import hashlib
from html import escape
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tarfile
import zlib
import xml.etree.ElementTree as ET
import zipfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
ID = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)+\Z")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+\Z")
DENIED = {'.git', '.opencode', '.agents', 'tests', 'test', 'docs', 'tools',
          'node_modules', '.venv', 'venv', '__pycache__', 'reports', 'profile', 'profiles'}
# Tessera's LoginScreen uses this stock runtime texture, not user profile data.
# xbmc/xbmc a3a448d26b8d560a65655dab2cd122994dc4e146:
# addons/skin.estuary/media/icons/profiles/profile-diffuse.png
ESTUARY_PROFILE_TEXTURE = 'media/icons/profiles/profile-diffuse.png'
ESTUARY_PROFILE_TEXTURE_SHA256 = '08a3c70ea19ed0fff9e64f53efd06452c94ff965f0eb02f671f6be932a2d4d08'
MAX_ZIP_BYTES = 64_000_000
MAX_ENTRIES = 10000
MAX_RUNTIME_BYTES = 256_000_000

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def version(value):
    require(isinstance(value, str) and bool(VERSION.fullmatch(value)), 'Only reviewed numeric x.y.z versions are supported')
    return tuple(map(int, value.split('.')))

def dependency_version(value):
    """Bounded, numeric-led Kodi dependency grammar, NOT package identity.

    Kodi 21.3 AddonVersion.cpp (a3a448d26b8d560a65655dab2cd122994dc4e146)
    defines epoch/upstream/revision and the URL-safe alphabet. We support
    nonempty alphanumeric spans separated by .+_@~, rejecting empty spans and
    numeric runs outside portable signed-32-bit strtol range rather than
    emulating Kodi's invalid-input fallback or integer overflow.
    """
    require(isinstance(value, str) and 0 < len(value) <= 128 and re.fullmatch(
        r'(?:[0-9]+:)?[0-9][A-Za-z0-9]*(?:[.+_@~][A-Za-z0-9]+)*'
        r'(?:-[A-Za-z0-9]+(?:[.+_@~][A-Za-z0-9]+)*)?', value),
        'Invalid or unsupported Kodi dependency version')
    require(all(len(n) <= 10 and int(n) <= 2147483647 for n in re.findall(r'[0-9]+', value)),
            'Kodi dependency numeric component out of range')
    epoch, colon, rest = value.partition(':')
    if not colon:
        epoch, rest = '0', value
    upstream, _, revision = rest.lower().partition('-')
    return int(epoch), upstream, revision

def dependency_ge(provided, minimum):
    left, right = dependency_version(provided), dependency_version(minimum)
    if left[0] != right[0]:
        return left[0] > right[0]
    # Same alternating literal/integer comparison as the pinned Kodi source.
    for a, b in zip(left[1:], right[1:]):
        i = j = 0
        while i < len(a) and j < len(b):
            x, y = a[i], b[j]
            if x.isdigit() and y.isdigit():
                ai, bj = i, j
                while i < len(a) and a[i].isdigit(): i += 1
                while j < len(b) and b[j].isdigit(): j += 1
                n, m = int(a[ai:i]), int(b[bj:j])
                if n != m: return n > m
            else:
                if x != y:
                    if x == '~': return False
                    if y == '~': return True
                    return not x.isdigit() if x.isdigit() != y.isdigit() else x > y
                i += 1; j += 1
        if i < len(a): return a[i] != '~'
        if j < len(b): return b[j] == '~'
    return True

def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def xml_bytes(element):
    element = copy.deepcopy(element)
    element.tail = None
    ET.indent(element, space='  ')
    return ET.tostring(element, encoding='utf-8', xml_declaration=True) + b'\n'

def parse_xml(data):
    require(len(data) <= 2_000_000, 'XML size limit exceeded')
    text = data.decode('utf-8-sig')
    require('\0' not in text, 'Only UTF-8 XML is accepted')
    require('<!DOCTYPE' not in text.upper() and '<!ENTITY' not in text.upper(), 'XML entities forbidden')
    return ET.fromstring(data)

def safe_path(base, name, exists=True):
    p = PurePosixPath(name)
    require(bool(name) and not p.is_absolute() and '..' not in p.parts and
            '\\' not in name and ':' not in name and '\0' not in name,
            'Unsafe relative path')
    require(p.as_posix() == name, 'Noncanonical relative path')
    require(p.parts and all(not any(ord(c) < 32 or c in '<>"|?*' for c in part) and
            not part.endswith((' ', '.')) and
            part.split('.')[0].upper() not in {'CON', 'PRN', 'AUX', 'NUL',
                *('COM'+str(i) for i in range(1,10)), *('LPT'+str(i) for i in range(1,10))}
            for part in p.parts), 'Unsafe portable path')
    result = base.joinpath(*p.parts)
    require(result.resolve().is_relative_to(base.resolve()), 'Path escapes scope')
    for item in [result, *result.parents]:
        require(not item.is_symlink(), 'Linked path forbidden')
        if item == base:
            break
    if exists:
        require(result.is_file(), 'Missing file: ' + name)
    return result

def runtime_name(name, data=None):
    parts = PurePosixPath(name).parts
    require(not any(x.lower() in DENIED or x.startswith('.') for x in parts) or
            (name == ESTUARY_PROFILE_TEXTURE and data is not None and
             sha(data) == ESTUARY_PROFILE_TEXTURE_SHA256), 'Development/hidden payload forbidden')
    require(not name.lower().endswith(('.pyc', '.pyo', '.log', '.toml', '.lock')) and
            PurePosixPath(name).name.lower() not in {'opencode.json', 'agents.md', 'development.md',
                'contributing.md', 'requirements.txt', 'pyproject.toml', 'credentials.json', 'auth.json'},
            'Development payload forbidden')

def inventory_paths(names):
    folded = {name.casefold() for name in names}
    require(len(folded) == len(names), 'Duplicate/case-colliding paths')
    for name in names:
        safe_path(ROOT, name, exists=False)
        require(not any(p.as_posix().casefold() in folded for p in PurePosixPath(name).parents
                        if p.as_posix() != '.'), 'File/directory path collision')

def manifest_files(files):
    require('addon.xml' in files, 'Manifest missing')
    root = parse_xml(files['addon.xml'])
    require(root.tag == 'addon' and bool(ID.fullmatch(root.get('id', ''))), 'Invalid add-on ID')
    version(root.get('version', ''))
    require(root.get('name') and root.get('provider-name'), 'Required identity metadata missing')
    metadata = root.find("extension[@point='xbmc.addon.metadata']")
    require(metadata is not None and len(root.findall("extension[@point='xbmc.addon.metadata']")) == 1,
            'Exactly one metadata extension required')
    require(any(e.get('point') and e.get('point') != 'xbmc.addon.metadata' for e in root.findall('extension')),
            'Runtime extension missing')
    for tag in ('summary', 'description', 'platform', 'license'):
        require(bool(metadata.findtext(tag)), 'Required metadata missing: ' + tag)
    require(any(PurePosixPath(x).name.lower().startswith(('license', 'copying')) for x in files), 'License missing')
    for extension in root.findall('extension'):
        library = extension.get('library')
        if library:
            require(library in files, 'Declared entry point missing')
    for asset in metadata.findall('assets/*'):
        require(asset.text in files, 'Declared artwork missing')
    requires = root.findall('requires')
    require(len(requires) <= 1 and all(d.tag == 'import' for group in requires for d in group),
            'Malformed dependency declarations')
    dependency_ids = set()
    for dep in root.findall('requires/import'):
        require(bool(ID.fullmatch(dep.get('addon', ''))), 'Invalid dependency ID')
        require(dep.get('addon') not in dependency_ids, 'Duplicate dependency ID')
        dependency_ids.add(dep.get('addon'))
        dependency_version(dep.get('version'))
        require(dep.get('optional', 'false') in ('true', 'false'), 'Invalid optional dependency flag')
    return root

def zip_bytes(files):
    inventory_paths(files)
    root = manifest_files(files)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            safe_path(ROOT, name, exists=False)
            runtime_name(name, data)
            info = zipfile.ZipInfo(root.get('id') + '/' + name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return buffer.getvalue()

def inspect_zip(blob, expected=None):
    require(len(blob) <= MAX_ZIP_BYTES, 'ZIP size limit exceeded')
    files = {}
    roots = set()
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        infos = archive.infolist()
        require(0 < len(infos) <= MAX_ENTRIES, 'ZIP entry limit exceeded')
        require(len({i.filename for i in infos}) == len(infos), 'Duplicate ZIP paths')
        require(len({i.filename.casefold() for i in infos}) == len(infos), 'Case-colliding ZIP paths')
        inventory_paths([i.filename for i in infos])
        require(sum(i.file_size for i in infos) <= MAX_RUNTIME_BYTES, 'Uncompressed ZIP size limit exceeded')
        for info in infos:
            require(info.orig_filename == info.filename, 'Noncanonical ZIP member name')
            require(not info.is_dir() and not info.flag_bits & 1, 'Directories/encryption not accepted')
            mode = info.external_attr >> 16
            require(not stat.S_ISLNK(mode) and (stat.S_IFMT(mode) in (0, stat.S_IFREG)), 'Non-regular ZIP entry')
            safe_path(ROOT, info.filename, exists=False)
            parts = PurePosixPath(info.filename).parts
            require(len(parts) >= 2, 'Single add-on root required')
            roots.add(parts[0])
            name = '/'.join(parts[1:])
            data = archive.read(info) if name == ESTUARY_PROFILE_TEXTURE else None
            runtime_name(name, data)
            files[name] = archive.read(info) if data is None else data
        require(archive.testzip() is None, 'CRC failure')
    manifest = manifest_files(files)
    require(roots == {manifest.get('id')}, 'ZIP root differs from manifest ID')
    if expected is not None:
        require({n: sha(v) for n, v in files.items()} == expected, 'ZIP differs from reviewed runtime allowlist')
    return manifest, files

def config_path(profile=None):
    candidate = ROOT/'config/candidate-repository.json'
    return candidate if profile == 'candidate' and candidate.exists() else ROOT/'config/repository.json'

def ledger_path(profile=None):
    return ROOT/('releases/candidate-manifest.json' if profile == 'candidate' and
                 config_path(profile).name == 'candidate-repository.json' else 'releases/manifest.json')

def load_config(profile=None):
    config = json.loads(config_path(profile).read_text())
    if profile == 'candidate' and config_path(profile).name == 'candidate-repository.json':
        production = json.loads((ROOT/'config/repository.json').read_text())
        context = config['candidate_context']
        require(set(context) == {'task_id', 'production_config_sha256', 'production_ledger_sha256'},
                'Malformed candidate identity context')
        require(re.fullmatch('[0-9a-f]{32}', context['task_id']) and
                config['addon_id'] == 'repository.ai.kodi.candidate.'+context['task_id'], 'Candidate identity mismatch')
        require(context['production_config_sha256'] == sha((ROOT/'config/repository.json').read_bytes()) and
                context['production_ledger_sha256'] == sha((ROOT/'releases/manifest.json').read_bytes()),
                'Candidate production baseline changed')
        require(production['addon_id'] == 'repository.ai.kodi' and config['lanes'] == production['lanes'],
                'Candidate lane policy differs from production baseline')
        candidate_url, production_url = urlsplit(config['base_url']), urlsplit(production['base_url'])
        require((candidate_url.hostname.lower().rstrip('.'),candidate_url.port or 443) !=
                (production_url.hostname.lower().rstrip('.'),production_url.port or 443)
                and '%' not in config['base_url'] and '..' not in urlsplit(config['base_url']).path.split('/'),
                'Candidate destination is not isolated')
        history = json.loads(ledger_path(profile).read_text())
        require(history.get('repository_id') == config['addon_id'], 'Candidate retention namespace mismatch')
    else:
        require('candidate_context' not in config, 'Candidate context requires the dedicated candidate profile/config')
        require(config['addon_id'] == 'repository.ai.kodi', 'Repository identity mismatch')
    require(config['publication_authorized'] is False, 'This builder has no publication authority')
    url = urlsplit(config['base_url'])
    require(url.scheme == 'https' and url.hostname and not url.username and not url.password and
            not url.query and not url.fragment and url.path.endswith('/'), 'Invalid HTTPS base URL')
    previous = None
    for lane in config['lanes'].values():
        low, high = version(lane['minversion']), version(lane['maxversion'])
        require(low <= high and (previous is None or low > previous), 'Overlapping/invalid lane ranges')
        previous = high
    return config

def installer(config, profile):
    root = ET.Element('addon', {'id': config['addon_id'], 'version': config['fixture_version'] if profile == 'fixture' else config['version'],
        'name': 'kcook-lab-repo' + (' LOCAL FIXTURE' if profile == 'fixture' else
                 ' LOCAL CANDIDATE' if 'candidate_context' in config else ''),
        'provider-name': config['provider']})
    requires = ET.SubElement(root, 'requires')
    ET.SubElement(requires, 'import', {'addon': 'xbmc.addon', 'version': '19.0.0'})
    ext = ET.SubElement(root, 'extension', {'point': 'xbmc.addon.repository'})
    base = config['base_url'] + ('qualification/' if profile == 'fixture' else '')
    for name, lane in config['lanes'].items():
        directory = ET.SubElement(ext, 'dir', {k: lane[k] for k in ('minversion', 'maxversion')})
        ET.SubElement(directory, 'info').text = base + 'catalogs/' + name + '/addons.xml'
        ET.SubElement(directory, 'checksum', {'verify': 'sha256'}).text = base + 'catalogs/' + name + '/addons.xml.sha256'
        ET.SubElement(directory, 'datadir').text = base + 'packages/'
        ET.SubElement(directory, 'artdir').text = base + 'artwork/' + name + '/'
        ET.SubElement(directory, 'hashes').text = 'sha256'
    meta = ET.SubElement(root, 'extension', {'point': 'xbmc.addon.metadata'})
    for tag, text in [('summary', 'Independent Kodi add-on distribution'),
                      ('description', 'Local qualification only. Not published.' if profile == 'fixture' else
                       'LOCAL CANDIDATE. Unapproved packages for separately authorized testing only.' if 'candidate_context' in config else
                       'Reviewed independent add-ons, selected by Kodi version.'),
                      ('platform', 'all'), ('license', 'MIT'),
                      ('source', 'https://github.com/' + config['github_repository'])]:
        ET.SubElement(meta, tag, {'lang': 'en_GB'} if tag in ('summary', 'description') else {}).text = text
    ET.SubElement(ET.SubElement(meta, 'assets'), 'icon').text = 'resources/icon.png'
    return {'addon.xml': xml_bytes(root),
            'LICENSE.txt': (ROOT/'LICENSE').read_bytes(),
            'resources/ICON-LICENSE.txt': (ROOT/'packages/repository.ai.kodi/resources/ICON-LICENSE.txt').read_bytes(),
            'resources/icon.png': (ROOT/'packages/repository.ai.kodi/resources/icon.png').read_bytes()}

def fixture_packages():
    result = []
    for release, lanes in [('1.0.0', ['matrix', 'nexus']), ('1.1.0', ['omega', 'piers'])]:
        source = ROOT/'fixtures'/release/'script.toolkit.sample'
        names = ['LICENSE.txt', 'addon.xml', 'default.py', 'resources/icon.png']
        files = {name: safe_path(source, name).read_bytes() for name in names}
        blob = zip_bytes(files)
        require(blob == zip_bytes(files), 'Non-reproducible fixture package')
        validation_path = ROOT/'reports'/('toolkit-'+release+'.json')
        validation = json.loads(validation_path.read_text())
        from kodi_agent_toolkit.evidence import source_snapshot
        require(validation['passed'] and validation['branch'] == 'nexus' and
                validation['source_snapshot'] == source_snapshot(source), 'Missing/stale fixture Nexus validation')
        result.append({'blob': blob, 'lanes': lanes, 'fixture_only': True,
            'provenance': {'source': 'Kodi Agent Toolkit MIT disposable fixture',
                'toolkit_revision': '552b0b949220f2d545ab42a7f27d1826a535c686',
                'runtime_files': {n: sha(v) for n,v in files.items()},
                'static_lane': 'nexus', 'runtime_tested': False,
                'validation_sha256': sha(validation_path.read_bytes())}})
    return result

def skin_alpha_notice(approval):
    if approval.get('approval_policy') == 'aura-cast-fix-2.1.1-v1':
        import aura_patch
        return escape('Omega skin ALPHA; incomplete formal coverage.\n' +
                      json.dumps(aura_patch.public_notice(approval), sort_keys=True, ensure_ascii=True))
    value = approval.get('skin_alpha_evidence')
    if value is None:
        return ''
    native = value['owner_native_use']
    public = {'alpha':True, 'native_evidence':'owner_reported_general_use',
        'reported_version':native['reported_version'], 'platform':native['platform'],
        'duration':native['duration'], 'result':native['result'], 'known_limitations':native['known_limitations'],
        'formal_scripted_acceptance':False, 'cleaned_package_native_accepted':False,
        'installed_identity':native['identity_disposition'], 'identity_limitation':native['identity_limitation'],
            'reviewed_package_delta':{k:value['reviewed_package_delta'].get(k) for k in ('status','scope')},
        'outstanding_scenarios':[{k:s[k] for k in ('id','lane','kind','observation','description')} for s in value['scenarios']],
        'owner_coverage_decision':value['owner_coverage_decision']['status'], 'expires_at':value['expires_at']}
    if approval.get('schema_version') == 5:
        material = approval['original_assets_admission']
        public.pop('cleaned_package_native_accepted')
        public['distribution_package_native_accepted'] = False
        public['material_rights'] = {
            'rights_approved':False, 'rights_review':'pending',
            'admission':'owner_directed_exact_package_exception',
            'third_party_permission_established':False, 'legal_clearance_claimed':False,
            'notice':'This owner policy changes repository admission only; it grants no third-party rights and overrides no license restrictions.',
            'findings':[{k:r[k] for k in ('id','category','description')} for r in approval['unresolved_risks'] if r['category']=='rights'],
            'expires_at':material['expires_at']}
        public['accepted_technical_findings'] = {k:v for k,v in material['technical_findings'].items() if k != 'evidence'}
    return escape('Omega skin ALPHA; incomplete formal coverage.\n' + json.dumps(public, sort_keys=True, ensure_ascii=True))


def runtime_notice(approval):
    value = approval.get('runtime_acceptance_exception')
    if value is None:
        return ''
    # Publish classifications and supplemental outcomes, never private evidence paths.
    public = [{'id': s['id'], 'lane': s['lane'], 'kind': s['kind'],
               'observation': s['observation'], 'description': s['description'],
               'supporting_evidence': [{k: e[k] for k in ('method', 'status', 'scope')}
                                       for e in s['supporting_evidence']]} for s in value['scenarios']]
    return escape('\nRuntime coverage limitations (not passed):\n' +
                  json.dumps(public, sort_keys=True, ensure_ascii=True) +
                  '\nRuntime owner decision: ' + value['owner_decision']['status'] +
                  '; exception expires: ' + value['expires_at'])


def retained_installers(config, inputs, ledger):
    """Restore only exact ledger-pinned historical infrastructure, never new intake.

    This is not an ordinary add-on approval route. Historical installers have no
    catalog lanes and carry no invented rights, runtime or release decisions.
    """
    packages = []
    seen = set()
    for item in inputs.get('retained_installers', []):
        require(set(item) == {'id', 'version', 'sha256', 'zip'}, 'Malformed retained installer')
        key = (item['id'], item['version'])
        require(item['id'] == config['addon_id'] and key not in seen and
                version(item['version']) < version(config['version']), 'Not a historical installer')
        require(item['zip'] == f'{key[0]}-{key[1]}.zip', 'Retained installer filename mismatch')
        require(sum(old == {k: item[k] for k in ('id', 'version', 'sha256')}
                    for old in ledger['packages']) == 1, 'Retained installer not pinned in ledger')
        blob = safe_path(ROOT/'incoming', item['zip']).read_bytes()
        require(sha(blob) == item['sha256'], 'Retained installer checksum mismatch')
        manifest, files = inspect_zip(blob)
        require((manifest.get('id'), manifest.get('version')) == key and
                manifest.find("extension[@point='xbmc.addon.repository']") is not None,
                'Retained installer identity mismatch')
        seen.add(key)
        packages.append({'blob': blob, 'lanes': [], 'fixture_only': False,
                         'provenance': {'source': 'ledger-pinned historical repository installer',
                                        'runtime_files': {n: sha(v) for n, v in files.items()}}})
    return packages


def verify_skin_evidence_files(record):
    """Skin attestations bind retained evidence bytes, not plausible references."""
    if record.get('schema_version') not in (4, 5):
        return
    def inspect(value):
        if isinstance(value, dict):
            for key, child in value.items():
                if key in ('evidence', 'static_package_evidence'):
                    require(approval_contract.pinned_references(child), 'Skin-alpha evidence must be hash-pinned')
                    for ref in child:
                        name, digest = ref.rsplit(' sha256:', 1)
                        require(sha(safe_path(ROOT/'incoming', name).read_bytes()) == digest,
                                'Skin-alpha retained evidence hash mismatch: ' + name)
                else:
                    inspect(child)
        elif isinstance(value, list):
            for child in value:
                inspect(child)
    inspect(record)


def archived_retention(profile):
    if profile == 'fixture':
        return []
    inputs = json.loads((ROOT/f'config/{profile}.json').read_text())
    if 'private_archive_retention' not in inputs:
        return []
    a = inputs['private_archive_retention']
    k = {'id': 'skin.aura', 'version': '2.2.0',
         'sha256': '03ff16d2131afd38bb909f0a78c0eed5de72c90a8fe3d449c078b8b27bceff0f'}
    require(profile == 'production' and isinstance(a, dict)
            and set(a) == {*k, 'archive_sha256', 'successor', 'pages_commit'}
            and all(a[x] == v for x, v in k.items())
            and a['archive_sha256'] == '07b8e04e8fa0cfb4feea0cfb48a8a64204b5747ebb8c1686f2b667736082e3a2'
            and a['successor'] == {'id': 'skin.aura', 'version': '2.2.1', 'sha256': '5e9fe004ae92f558bdc6a84e7652ededd5dfca2526760bf3c69539283be28b2b'}
            and a['pages_commit'] == '2340354b744b43332fa6a00ba5fa458781e1d115',
            'Archive retention is limited to the exact retired Aura package')
    ledger = json.loads(ledger_path(profile).read_text())['packages']
    require(ledger.count(k) == 1 and ledger.count(a['successor']) == 1,
            'Both retired and replacement Aura must be pinned in the retention ledger')
    require(not any(item['sha256'] == k['sha256'] for item in inputs['packages']),
            'Privately archived Aura cannot also enter public intake')
    bundle = safe_path(ROOT/'incoming', 'private-retention/aura-2.2.0-private-retention.tar.gz')
    require(0 < bundle.stat().st_size <= MAX_ZIP_BYTES, 'Archive retention bundle size exceeded')
    data = bundle.read_bytes()
    require(sha(data) == a['archive_sha256'], 'Private archive bundle hash mismatch')
    member = 'intake/aura-revised-03ff16d2131a/skin.aura-2.2.0.zip'
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tf:
        item = tf.getmember(member)
        require(item.isfile() and 0 < item.size <= MAX_ZIP_BYTES, 'Archive member is not a bounded regular file')
        blob = tf.extractfile(item).read()
    require(sha(blob) == k['sha256'], 'Archived ZIP differs from original approved bytes')
    m,_ = inspect_zip(blob)
    require((m.get('id'),m.get('version')) == (k['id'],k['version']), 'Archived Aura manifest mismatch')
    return [k]


def verify_archive_absent(output, archived, expected):
    for a in archived:
        aid,ver = a['id'],a['version']
        name=f'{aid}-{ver}.zip'
        require((aid,ver) not in expected, 'Archive-only identity present in public package set')
        for p in (output/'site/packages'/aid/name,output/'release-assets'/name):
            require(not p.exists() and not p.is_symlink() and not Path(str(p)+'.sha256').exists(),
                    'Archive-only ZIP found in public output; start with clean staging')


def production_packages(config, profile='production'):
    require(profile in ('production', 'candidate'), 'Invalid intake profile')
    inputs = json.loads((ROOT/f'config/{profile}.json').read_text())
    require(isinstance(inputs['external_dependencies'], dict), 'Malformed external dependency configuration')
    require(set(inputs['external_dependencies']) <= {'official_omega', 'official_nexus', 'official_matrix'},
            'External dependencies require a separately reviewed adapter (exact-root official enrollment)')
    ledger = json.loads(ledger_path(profile).read_text())
    packages = []
    for item in inputs['packages']:
        blob = safe_path(ROOT/'incoming', item['zip']).read_bytes()
        require(sha(blob) == item['sha256'], 'Reviewed input checksum mismatch')
        record_path = safe_path(ROOT/'incoming', item['review_record'])
        require(sha(record_path.read_bytes()) == item['review_record_sha256'], 'Review record hash mismatch')
        record = json.loads(record_path.read_text())
        if 'candidate_context' in config:
            strict_pending = (record.get('schema_version') == 2 and record.get('approval_policy') == 'strict-v1' and
                record.get('rights_approved') is False and record.get('release_approved') is False and
                all(record.get(k) == {'status':'pending'} for k in ('rights_review','technical_release','release_decision')) and
                all(c['static_accepted'] is False and c['runtime_accepted'] is False for c in record['compatibility'].values()))
            skin_pending = (((record.get('schema_version') == 4 and
                record.get('approval_policy') == approval_contract.SKIN_ALPHA_POLICY) or
                (record.get('schema_version') == 5 and record.get('approval_policy') == approval_contract.ORIGINAL_ASSETS_POLICY)) and
                record.get('release_approved') is False and record.get('release_decision') == {'status':'pending'} and
                record.get('owner_acknowledgment') == {'status':'not_recorded'} and
                record.get('skin_alpha_evidence', {}).get('owner_coverage_decision') == {'status':'pending'})
            require(strict_pending or skin_pending,
                    'Isolated candidate context requires pending strict-v2 or unapproved skin-alpha decisions')
        require(record['package_sha256'] == sha(blob) and record['fixture_only'] is False,
                'Independent package approval/hash evidence missing')
        require(all(type(record[k]) is bool for k in ('release_approved','rights_approved')),
                'Malformed approval evidence')
        require(re.fullmatch('[0-9a-f]{40}', record['source_commit']) and record['source_repository'].startswith('https://github.com/'), 'Source provenance missing')
        require(len(set(item['lanes'])) == len(item['lanes']), 'Duplicate lane')
        for lane in item['lanes']:
            require(lane in config['lanes'], 'Unknown lane')
            acceptance = record['compatibility'][lane]
            require(all(type(acceptance[k]) is bool for k in ('static_accepted','runtime_accepted')) and
                    isinstance(acceptance['evidence'], list) and
                    all(isinstance(e, str) and e.strip() for e in acceptance['evidence']), 'Malformed lane evidence')
        manifest, files = inspect_zip(blob, record['runtime_files'])
        verify_skin_evidence_files(record)
        if record.get('approval_policy') == approval_contract.AURA_BETA_POLICY:
            import aura_beta
            aura_beta.destination(config, len(blob))
        elif record.get('schema_version') == 5:
            import importlib
            material = importlib.import_module('aura_patch' if record.get('approval_policy') ==
                'aura-cast-fix-2.1.1-v1' else 'original_assets')
            material.destination(json.loads((ROOT/'config/repository.json').read_text())
                                 if 'candidate_context' in config else config)
        read_evidence = lambda name: safe_path(ROOT/'incoming', name).read_bytes()
        predecessor = None
        if record.get('approval_policy') == approval_contract.SUCCESSOR_POLICY:
            predecessor = approval_contract.successor_predecessor(
                record, inputs['packages'], read_evidence, inspect_zip)
        approval = approval_contract.assess(record, item['lanes'],
            package_identity=(manifest.get('id'), manifest.get('version')), release_history=ledger['packages'],
            package_manifest=manifest, predecessor=predecessor, read_evidence=read_evidence)
        approval['review_record_sha256'] = item['review_record_sha256']
        approval['package_sha256'] = sha(blob)
        blockers = approval['release_blockers']
        require(profile == 'candidate' or not blockers, 'Independent package approval evidence missing: ' + '; '.join(blockers))
        if record.get('schema_version') == 3:
            disclosure = record['unofficial_integration']['disclosure']
            safe_path(ROOT/'incoming', disclosure['package_path'], exists=False)
            require(bool(files[disclosure['package_path']].decode('utf-8').strip()), 'Empty bundled disclosure')
            if not item['lanes']:
                require(any((old['id'], old['version'], old['sha256']) ==
                            (manifest.get('id'), manifest.get('version'), sha(blob))
                            for old in ledger['packages']), 'Empty v3 lanes require retained release')
        if record.get('schema_version') in (4, 5) and not item['lanes']:
            require(any((old['id'],old['version'],old['sha256']) ==
                        (manifest.get('id'),manifest.get('version'),sha(blob)) for old in ledger['packages']),
                    'Empty skin-alpha lanes require exact retained release')
        packages.append({'blob': blob, 'lanes': item['lanes'], 'fixture_only': False,
                         'provenance': record, 'approval': approval, 'release_blockers': blockers})
    packages.extend(retained_installers(config, inputs, ledger))
    archived = archived_retention(profile)
    current = {}
    for item in packages:
        manifest, _ = inspect_zip(item['blob'])
        current[(manifest.get('id'), manifest.get('version'))] = sha(item['blob'])
    for old in ledger['packages']:
        if old in archived:
            require((old['id'],old['version']) not in current, 'Archive-only package appeared in intake')
            continue
        if (old['id'], old['version']) == (config.get('addon_id'), config.get('version')):
            # The generated installer is appended in build(); check its bytes there.
            continue
        require(current.get((old['id'], old['version'])) == old['sha256'], 'Historical release removed or changed')
    return packages

def external_dependency_report(profile, manifests, builtins, lane, bindings):
    if profile == 'fixture':
        return {}
    inputs = json.loads((ROOT/f'config/{profile}.json').read_text())
    spec = inputs['external_dependencies']
    require(isinstance(spec, dict), 'Malformed external dependency configuration')
    if not spec:
        return {}
    require(set(spec) <= {'official_omega', 'official_nexus', 'official_matrix'}, 'Unsupported external provider')
    reports = []
    import importlib
    current = 'official_' + lane if lane in ('matrix', 'nexus', 'omega') else None
    order = ([current] if current in spec else []) + sorted(set(spec) - {current})
    tv_enrolled = False
    for name in order:
        # Only a successfully reconstructed exact current-lane TV Guide root may
        # defer the inactive adapters' historical wrong-lane TV Guide prohibition.
        # Never hide Aura/foreign roots, or skip inactive input integrity/expiry.
        selected = [m for m in manifests if m.get('id') != 'script.tvguide.fullscreen'] if tv_enrolled and name != current else manifests
        report = importlib.import_module(name).resolve(selected, builtins, {name: spec[name]}, ROOT/'incoming', lane, bindings)
        reports.append(report)
        if name == current and report['active']:
            root = report.get('roots', {}).get('script.tvguide.fullscreen')
            tv_enrolled = root is not None and root == spec[name]['roots'].get('script.tvguide.fullscreen')
    active = [report for report in reports if report['active']]
    require(len(active) <= 1, 'Conflicting active exact-root dependency adapters')
    return active[0] if active else reports[0]


def original_assets_toolchain(profile):
    """Only opt-in inputs require the new module and its frozen policy sources.

    Legacy lifecycle candidates intentionally stage the existing fixed toolset.
    Do not require unrelated policy files or broaden that staging allowlist.
    """
    if profile == 'fixture':
        return {}
    inputs = json.loads((ROOT/f'config/{profile}.json').read_text())
    records = [json.loads(safe_path(ROOT/'incoming', item['review_record']).read_text())
               for item in inputs['packages']]
    if not any(record.get('schema_version') == 5 for record in records):
        return {}
    import original_assets
    result = original_assets.toolchain()
    if any(record.get('approval_policy') == 'aura-cast-fix-2.1.1-v1' for record in records):
        import aura_patch
        result.update(aura_patch.toolchain())
    if any(record.get('approval_policy') == approval_contract.AURA_BETA_POLICY for record in records):
        import aura_beta
        result.update(aura_beta.toolchain())
    return result


def dependency_toolchain(profile):
    if profile == 'fixture' or not json.loads((ROOT/f'config/{profile}.json').read_text())['external_dependencies']:
        return {}
    spec = json.loads((ROOT/f'config/{profile}.json').read_text())['external_dependencies']
    require(set(spec) <= {'official_omega', 'official_nexus', 'official_matrix'}, 'Unsupported external provider')
    names = ['official_omega', 'audit_official_omega']
    if 'official_nexus' in spec:
        names += ['official_nexus', 'audit_official_nexus']
    if 'official_matrix' in spec:
        names += ['official_matrix', 'audit_official_matrix']
    return {name+'_sha256':sha((Path(__file__).parent/(name+'.py')).read_bytes()) for name in names}


def dependencies(selected, builtins, external_versions=None):
    external_versions = external_versions or {}
    available = {**external_versions, **builtins, **{m.get('id'): m.get('version') for m in selected}}
    edges = {}
    warnings = []
    for manifest in selected:
        edges[manifest.get('id')] = []
        for dep in manifest.findall('requires/import'):
            name = dep.get('addon')
            dependency_version(dep.get('version'))
            satisfied = name in available and dependency_ge(available[name], dep.get('version'))
            if dep.get('optional') == 'true':
                if not satisfied:
                    warnings.append('Optional dependency unresolved: ' + name)
                continue
            require(satisfied, 'Required dependency unavailable/too old: ' + name)
            if name not in builtins:
                edges[manifest.get('id')].append(name)
    def visit(node, active, done):
        require(node not in active, 'Dependency cycle')
        if node in done:
            return
        for child in edges.get(node, []):
            visit(child, active | {node}, done)
        done.add(node)
    done = set()
    for node in edges:
        visit(node, set(), done)
    return warnings

def write_output(path, data, immutable=False):
    safe_path(ROOT, path.relative_to(ROOT).as_posix(), exists=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    if immutable and path.exists():
        require(path.read_bytes() == data, 'Immutable version/path would change: ' + str(path))
    path.write_bytes(data)

def package_sidecar(profile, addon_id, version, checksum):
    """Preserve the published sidecar only for its exact immutable Reset release."""
    frozen = ('script.reset_watchedstate', '0.0.10',
              'b628d8d357a79d3f65f61e4270c3ea2a7e60ee4605d2c7d899df1bacbb2e87e3')
    if profile == 'production' and (addon_id, version, checksum) == frozen:
        history = json.loads(ledger_path(profile).read_text())['packages']
        if {'id': addon_id, 'version': version, 'sha256': checksum} in history:
            return (checksum + '  script.reset_watchedstate-0.0.10.zip\n').encode()
    return (checksum + '\n').encode()


def build(profile):
    require(profile in ('fixture', 'production', 'candidate'), 'Invalid profile')
    config = load_config(profile)
    output = ROOT/'dist'/profile
    site = output/'site'
    prefix = 'qualification/' if profile == 'fixture' else ('candidate/' if profile == 'candidate' else '')
    feedroot = site/prefix
    inputs = fixture_packages() if profile == 'fixture' else production_packages(config, profile)
    archived = archived_retention(profile)
    installer_files = installer(config, profile)
    if profile == 'candidate':
        # Private preview only: never point its installer at the production feed.
        root = parse_xml(installer_files['addon.xml'])
        for directory in root.findall("extension[@point='xbmc.addon.repository']/dir"):
            for tag in ('info','checksum','datadir','artdir'):
                node = directory.find(tag)
                node.text = node.text.replace(config['base_url'], config['base_url']+'candidate/', 1)
        installer_files['addon.xml'] = xml_bytes(root)
    installer_blob = zip_bytes(installer_files)
    inputs.append({'blob': installer_blob, 'lanes': list(config['lanes']),
                   'fixture_only': profile == 'fixture',
                   'provenance': {'runtime_files': {n:sha(v) for n,v in installer_files.items()},
                                  'source': 'local repository installer', 'runtime_tested': False}})
    if profile != 'fixture':
        retained = {}
        for item in inputs:
            manifest, _ = inspect_zip(item['blob'])
            retained[(manifest.get('id'), manifest.get('version'))] = sha(item['blob'])
        verify_archive_absent(output, archived, retained)
        for old in json.loads(ledger_path(profile).read_text())['packages']:
            if old in archived: continue
            require(retained.get((old['id'], old['version'])) == old['sha256'],
                    'Historical release removed or changed (including installer)')
    records = []
    parsed = []
    identities = set()
    for item in inputs:
        manifest, files = inspect_zip(item['blob'], item['provenance']['runtime_files'])
        aid, ver = manifest.get('id'), manifest.get('version')
        require((aid,ver) not in identities, 'Duplicate release identity')
        identities.add((aid,ver))
        relative = f'packages/{aid}/{aid}-{ver}.zip'
        checksum = package_sidecar(profile, aid, ver, sha(item['blob']))
        for target in [feedroot/relative, output/'release-assets'/f'{aid}-{ver}.zip']:
            write_output(target, item['blob'], immutable=True)
            write_output(Path(str(target)+'.sha256'), checksum, immutable=True)
        record = {'id': aid, 'version': ver, 'sha256': sha(item['blob']), 'bytes': len(item['blob']),
                  'path': prefix+relative, 'lanes': item['lanes'], 'fixture_only': item['fixture_only'],
                  'provenance': item['provenance']}
        if 'approval' in item:
            record['approval'] = item['approval']
        records.append(record)
        parsed.append((item,manifest,files))
        if aid == config['addon_id']:
            # Versioned bootstrap mirrors are copies, never a second packaging
            # operation. Retain every installer version just like canonical ZIPs.
            bootstrap = site/f'{aid}-{ver}.zip'
            write_output(bootstrap, item['blob'], immutable=True)
            write_output(Path(str(bootstrap)+'.sha256'), checksum, immutable=True)
    catalogs = {}
    public_entries = []
    for lane, settings in config['lanes'].items():
        selected = [(item,m,f) for item,m,f in parsed if lane in item['lanes']]
        require(len({m.get('id') for _,m,_ in selected}) == len(selected), 'Multiple current versions in one lane')
        bindings = {m.get('id'):{'package_sha256':sha(item['blob']), 'source_commit':item['provenance']['source_commit'], 'source_repository':item['provenance']['source_repository']}
                    for item,m,_ in selected if 'source_commit' in item['provenance']}
        external = external_dependency_report(profile, [m for _,m,_ in selected], settings['builtins'], lane, bindings)
        warnings = dependencies([m for _,m,_ in selected], {**settings['builtins'], **external.get('core_versions', {})}, external.get('external_versions'))
        catalog = ET.Element('addons')
        for item,m,files in sorted(selected,key=lambda v:v[1].get('id')):
            catalog.append(copy.deepcopy(m))
            if profile == 'production' and m.get('id') != config['addon_id']:
                metadata = m.find("extension[@point='xbmc.addon.metadata']")
                summary = metadata.findtext("summary[@lang='en_GB']") or metadata.findtext('summary', '')
                public_entries.append((lane, m.get('id'), m.get('version'), m.get('name'), summary,
                    [(e.get('point'), e.findtext('provides', '')) for e in m.findall('extension')],
                    item['provenance']['source_repository'], metadata.findtext('forum', '').strip()))
            for asset in m.findall("extension[@point='xbmc.addon.metadata']/assets/*"):
                target = feedroot/'artwork'/lane/m.get('id')/asset.text
                write_output(target, files[asset.text])
        data = xml_bytes(catalog)
        path = feedroot/'catalogs'/lane/'addons.xml'
        write_output(path, data)
        write_output(Path(str(path)+'.sha256'), (sha(data)+'\n').encode())
        catalogs[lane] = {'path': path.relative_to(site).as_posix(), 'sha256': sha(data),
                          'ids': {m.get('id'):m.get('version') for _,m,_ in selected}, 'warnings': warnings}
        if external:
            catalogs[lane]['official_dependencies'] = external
    write_output(site/'.nojekyll', b'')
    current_version = config['fixture_version'] if profile == 'fixture' else config['version']
    filename = f'{config["addon_id"]}-{current_version}.zip'
    # Kodi HTTPDirectory compares the anchor text with its relative href.
    # Keep the anchor attribute-free for Matrix and retain trailing markup.
    links = f'<li><a href="{filename}">{filename}</a></li>'
    notices = ''.join('<section data-unofficial-package="'+r['id']+'-'+r['version']+'"><h2>'
                      +r['id']+' '+r['version']+'</h2><pre>'
                      +escape(r['approval']['unofficial_integration']['disclosure']['release_text'])
                      +runtime_notice(r.get('approval', {}))
                      +'</pre></section>' for r in records
                      if r.get('approval', {}).get('schema_version') == 3)
    notices += ''.join('<section data-skin-alpha-package="'+r['id']+'-'+r['version']+'"><h2>'+r['id']+' '+r['version']+' ALPHA</h2><pre>'+skin_alpha_notice(r['approval'])+'</pre></section>'
                       for r in records if r.get('approval', {}).get('schema_version') in (4, 5)
                       and r['approval'].get('approval_policy') != approval_contract.AURA_BETA_POLICY)
    notices += ''.join('<section data-aura-beta-package="skin.aura-2.2.0"><h2>skin.aura 2.2.0 BETA</h2><pre>'
                       +escape(r['approval']['aura_beta_public_disclosure'])+'</pre></section>'
                       for r in records if r.get('approval', {}).get('aura_beta_policy_active'))
    notices += ''.join('<section data-incremental-alpha-package="'+r['id']+'-'+r['version']+'"><h2>'
                       +r['id']+' '+r['version']+' ALPHA coverage</h2><pre>'
                       +escape(approval_contract.successor_notice(r['approval']['incremental_alpha']))
                       +'</pre></section>' for r in records if 'incremental_alpha' in r.get('approval', {}))
    if profile == 'fixture':
        page = ('<!doctype html><title>kcook-lab-repo: local draft</title>'
                '<p>Not published. Fixture artifacts must never be deployed.</p><ul>'+links+'</ul>\n')
    elif profile == 'candidate':
        page = ('<!doctype html><title>Private Kodi candidate</title>'
                '<p>Not approved for release. Native acceptance and rights must be resolved.</p><ul>'+links+'</ul>\n')
    else:
        # Keep the renderer in the pinned auditor so the auditor never has to
        # import the builder; it still reconstructs all rendering inputs itself.
        from audit_candidate import render_public_index
        page = render_public_index(config['base_url'], config['github_repository'], filename,
                                   config['lanes'], public_entries, notices)
    if profile != 'production':
        page += notices
    write_output(site/'index.html', page.encode())
    site_files = {p.relative_to(site).as_posix():sha(p.read_bytes()) for p in sorted(site.rglob('*')) if p.is_file()}
    release_assets = {p.name:sha(p.read_bytes()) for p in sorted((output/'release-assets').iterdir()) if p.is_file()}
    plan = {'schema':1, 'profile':profile, 'fixture_only':profile=='fixture',
            'publication_authorized':False, 'github_repository':config['github_repository'],
            'proposed_tag':('qualification-'+config['fixture_version'] if profile=='fixture' else 'repository-'+config['version']),
            'config_sha256':sha(config_path(profile).read_bytes()),
            'input_config_sha256':sha((ROOT/('config/candidate.json' if profile=='candidate' else 'config/production.json')).read_bytes()),
            'retention_ledger_sha256':sha(ledger_path(profile).read_bytes()),
            'toolchain': {'python':sys.version.split()[0], 'zlib':zlib.ZLIB_RUNTIME_VERSION,
                          'builder_sha256':sha(Path(__file__).read_bytes()),
                          **{name+'_sha256':sha((Path(__file__).parent/filename).read_bytes())
                             for name,filename in [('auditor', 'audit_candidate.py'), ('qualifier', 'qualify.py'),
                                                   ('preflight', 'check_publication.py')]},
                          'review_schema_sha256':sha((Path(__file__).parents[1]/'docs/REVIEW-RECORD-SCHEMA.json').read_bytes()),
                          'approval_contract_sha256':sha(Path(approval_contract.__file__).read_bytes()),
                          **dependency_toolchain(profile), **original_assets_toolchain(profile)},
            'release_assets':release_assets, 'site_files':site_files,
            'site_manifest_sha256':sha(json_bytes(site_files)),
            'proposed_actions':['create approved GitHub repository (not authorized)',
                                'push approved source snapshot (not authorized)',
                                'upload pinned reviewed Release assets (not authorized)',
                                'deploy approved production Pages artifact (not authorized)'],
            'packages':records, 'catalogs':catalogs,
            'required_approvals':['source package review','compatibility and runtime evidence','rights','exact release hashes','GitHub creation','release and Pages deployment'],
            'remote_actions_executed':[], 'live_https_verified':False}
    plan['release_blockers'] = sorted({blocker for item in inputs for blocker in item.get('release_blockers', [])}
        | ({'Private candidate profile cannot authorize publication'} if profile == 'candidate' else set()))
    if archived:
        plan['private_archived_releases'] = archived
    if 'candidate_context' in config:
        plan['candidate_context'] = config['candidate_context']
        plan['proposed_actions'] = ['Local candidate feed preparation only; no remote writes']
    write_output(output/'release-plan.json', json_bytes(plan))
    sums = ''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in sorted((output/'release-assets').iterdir()) if p.is_file())
    write_output(output/'SHA256SUMS', sums.encode())
    return {'status':'PASS', 'profile':profile, 'output':str(output), 'plan_sha256':sha(json_bytes(plan)),
            'packages':[{k:r[k] for k in ('id','version','bytes','sha256')} for r in records],
            'catalogs':catalogs, 'publication_authorized':False}

def verify(profile):
    config = load_config(profile)
    output = ROOT/'dist'/profile
    site = output/'site'
    plan = json.loads((output/'release-plan.json').read_text())
    require(plan['publication_authorized'] is False and plan['profile'] == profile, 'Plan profile mismatch')
    require(plan['config_sha256'] == sha(config_path(profile).read_bytes()), 'Stale configuration')
    require(plan['input_config_sha256'] == sha((ROOT/('config/candidate.json' if profile=='candidate' else 'config/production.json')).read_bytes()), 'Stale intake configuration')
    require(plan['retention_ledger_sha256'] == sha(ledger_path(profile).read_bytes()), 'Stale retention ledger')
    require(plan['toolchain']['builder_sha256'] == sha(Path(__file__).read_bytes()), 'Stale builder evidence')
    for name,filename in [('auditor', 'audit_candidate.py'), ('qualifier', 'qualify.py'),
                          ('preflight', 'check_publication.py')]:
        require(plan['toolchain'][name+'_sha256'] == sha((Path(__file__).parent/filename).read_bytes()),
                'Stale '+name+' evidence')
    require(plan['toolchain']['review_schema_sha256'] ==
            sha((Path(__file__).parents[1]/'docs/REVIEW-RECORD-SCHEMA.json').read_bytes()), 'Stale review schema')
    require(plan['toolchain']['approval_contract_sha256'] == sha(Path(approval_contract.__file__).read_bytes()), 'Stale approval contract')
    for key,value in original_assets_toolchain(profile).items():
        require(plan['toolchain'].get(key) == value, 'Stale original-assets admission policy')
    for key,value in dependency_toolchain(profile).items():
        require(plan['toolchain'].get(key) == value, 'Stale official dependency adapter')
    reviewed = production_packages(config, profile) if profile != 'fixture' else []
    archived = archived_retention(profile)
    require(plan.get('private_archived_releases', []) == archived, 'Changed archive retention record')
    if archived:
        verify_archive_absent(output, archived, {(p['id'],p['version']) for p in plan['packages']})
    bindings_by_lane = {lane: {} for lane in config['lanes']}
    for item in reviewed:
        manifest, _ = inspect_zip(item['blob'])
        provenance = item['provenance']
        if 'source_commit' in provenance:
            binding = {'package_sha256':sha(item['blob']), 'source_commit':provenance['source_commit'],
                       'source_repository':provenance['source_repository']}
            for lane in item['lanes']:
                bindings_by_lane[lane][manifest.get('id')] = binding
        if 'approval' in item:
            pinned = next(r for r in plan['packages'] if r['sha256'] == sha(item['blob']))
            require(pinned.get('approval') == item['approval'], 'Stale package approval evidence')
    actual_site = {p.relative_to(site).as_posix():sha(p.read_bytes()) for p in sorted(site.rglob('*')) if p.is_file()}
    require(actual_site == plan['site_files'] and sha(json_bytes(actual_site)) == plan['site_manifest_sha256'], 'Site contains missing/changed/unreviewed files')
    require({p.name:sha(p.read_bytes()) for p in sorted((output/'release-assets').iterdir()) if p.is_file()} == plan['release_assets'], 'Release asset set differs')
    for line in (output/'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        require(sha(safe_path(output/'release-assets', name).read_bytes()) == digest, 'Release checksum list mismatch')
    for record in plan['packages']:
        blob = safe_path(site,record['path']).read_bytes()
        require(sha(blob) == record['sha256'], 'Package hash mismatch')
        checksum = package_sidecar(profile, record['id'], record['version'], sha(blob))
        require(Path(str(site/record['path'])+'.sha256').read_bytes() == checksum, 'Package sidecar mismatch')
        require((output/'release-assets'/(Path(record['path']).name+'.sha256')).read_bytes() == checksum,
                'Release sidecar mismatch')
        manifest, _ = inspect_zip(blob, record['provenance']['runtime_files'])
        require(manifest.get('id') == record['id'] and manifest.get('version') == record['version'], 'Package identity mismatch')
        require((output/'release-assets'/Path(record['path']).name).read_bytes() == blob, 'Release mirror mismatch')
        if record['id'] == config['addon_id']:
            bootstrap = site/f'{record["id"]}-{record["version"]}.zip'
            require(safe_path(site, bootstrap.name).read_bytes() == blob, 'Bootstrap installer copy mismatch')
            require(safe_path(site, bootstrap.name+'.sha256').read_bytes() == (sha(blob)+'\n').encode(),
                    'Bootstrap installer sidecar mismatch')
    for lane, record in plan['catalogs'].items():
        data = safe_path(site, record['path']).read_bytes()
        require(sha(data) == record['sha256'] == Path(str(site/record['path'])+'.sha256').read_text().strip(), 'Catalog checksum mismatch')
        root = parse_xml(data)
        require(root.tag == 'addons', 'Invalid catalog root')
        actual = {m.get('id'):m.get('version') for m in root}
        require(actual == record['ids'], 'Catalog identity mismatch')
        external = external_dependency_report(profile, list(root), config['lanes'][lane]['builtins'], lane, bindings_by_lane[lane])
        require(record.get('official_dependencies', {}) == external, 'Official dependency report differs from pinned inputs')
        dependencies(list(root), {**config['lanes'][lane]['builtins'], **external.get('core_versions', {})}, external.get('external_versions'))
        for entry in root:
            package = next(r for r in plan['packages'] if r['id']==entry.get('id') and r['version']==entry.get('version'))
            manifest, files = inspect_zip((site/package['path']).read_bytes())
            require(xml_bytes(entry) == xml_bytes(manifest), 'Catalog/package manifest mismatch')
            for asset in entry.findall("extension[@point='xbmc.addon.metadata']/assets/*"):
                prefix = 'qualification/' if profile=='fixture' else ('candidate/' if profile=='candidate' else '')
                require(safe_path(site, prefix+f'artwork/{lane}/{entry.get("id")}/{asset.text}').read_bytes() == files[asset.text], 'Artwork mismatch')
    return {'status':'PASS','profile':profile,'catalogs':len(plan['catalogs']),'packages':len(plan['packages']),
            'live_https_verified':False,'runtime_tested':False,'publication_authorized':False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['build','verify'])
    parser.add_argument('--profile', choices=['fixture','production','candidate'], default='fixture')
    args = parser.parse_args()
    print(json.dumps((build if args.operation=='build' else verify)(args.profile), indent=2))

if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'status':'FAIL','error':type(error).__name__,'detail':str(error)}))
        sys.exit(1)
