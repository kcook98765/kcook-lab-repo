#!/usr/bin/env python3
"""Prepare an additive first release against a pinned deployed Pages baseline.

No remote writes, approval issuance, recovery of withdrawals, or release transport.
The operator must independently verify the current Pages parent and withdrawal list.
"""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import urlsplit

import approval_contract
import audit_candidate
from check_publication import scan_bytes
import repository as repo


LANES = {'matrix', 'nexus', 'omega', 'piers'}
INDEX = 'index.html'
CARDS = b'<ul class="cards" role="list">'
SHA = r'[a-f0-9]{64}'
COMMIT = r'[a-f0-9]{40}'
ID = r'[a-z][a-z0-9_.-]{1,79}'
MAX_FILES = 3000
MAX_BYTES = 512 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':')).encode()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def safe_name(name):
    p = PurePosixPath(name)
    require(p.as_posix() == name and not p.is_absolute() and
            all(re.fullmatch(r'[a-zA-Z0-9_.+ -]+', s) and s not in ('.','..')
                for s in p.parts) and bool(p.parts) and
            all(not s.startswith('.') for s in p.parts if name != '.nojekyll'),
            'Unsafe baseline or output path')
    return name


def load_site(root):
    require(root.is_dir() and not root.is_symlink(), 'Expected a regular directory')
    result = {}
    size = 0
    for p in root.rglob('*'):
        require(not p.is_symlink(), 'Symlink in site')
        if p.is_dir():
            continue
        require(p.is_file(), 'Nonregular site file')
        n = safe_name(p.relative_to(root).as_posix())
        size += p.stat().st_size
        require(size <= MAX_BYTES and len(result)<MAX_FILES,'Site limits exceeded')
        result[n] = p.read_bytes()
    return result


def site_manifest(tree):
    return {safe_name(n):digest(b) for n,b in sorted(tree.items())}


def verify_baseline(tree, freeze, freeze_sha256, observed_pages_parent, withdrawn):
    require(re.fullmatch(SHA, freeze_sha256) and digest(json_bytes(freeze))==freeze_sha256,
            'Baseline receipt does not match trusted digest')
    require(set(freeze)=={'pages_parent','site_files','withdrawn_paths'} and
            re.fullmatch(COMMIT, observed_pages_parent) and freeze['pages_parent']==observed_pages_parent,
            'Missing or stale deployed Pages parent')
    require(freeze['site_files']==site_manifest(tree), 'Deployed baseline bytes changed')
    require(isinstance(withdrawn,list) and sorted(set(withdrawn))==sorted(withdrawn)
            and freeze['withdrawn_paths']==sorted(withdrawn), 'Withdrawal list changed')
    require(not set(map(safe_name,withdrawn))&tree.keys(),
            'Baseline still exposes a withdrawn path; use separate withdrawal workflow')


def assess_new(blob, record, record_sha256, lanes, history, evidence_reader):
    require(digest(json_bytes(record))==record_sha256,'Review record does not match trusted digest')
    require(record.get('schema_version')==2 and record.get('approval_policy')=='strict-v1' and
            record.get('fixture_only') is False and record.get('approval_lanes')==lanes and
            bool(lanes) and lanes==sorted(set(lanes)) and set(lanes)<=LANES,
            'Only ordinary v2 releases with explicit selected lanes are supported')
    require(record.get('package_sha256')==digest(blob) and
            bool(re.fullmatch(COMMIT,record.get('source_commit',''))),'Missing frozen package/source binding')
    src=urlsplit(record.get('source_repository',''))
    require(src.scheme=='https' and src.netloc=='github.com' and
            re.fullmatch(r'/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',src.path) and not src.query and not src.fragment,
            'Unexpected source repository URL')
    manifest, files=repo.inspect_zip(blob,record['runtime_files'])
    other, other_files=audit_candidate.archive_files(blob)
    require(repo.xml_bytes(manifest)==repo.xml_bytes(other) and files==other_files,
            'Independent ZIP inspection differs')
    aid,ver=manifest.get('id'),manifest.get('version')
    require(re.fullmatch(ID,aid) and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',ver) and
            not aid.startswith('repository.') and not any(x['id']==aid for x in history),
            'Only a previously unlisted add-on can use the initial-release path')
    result=approval_contract.assess(record,lanes,package_identity=(aid,ver),
                                    release_history=history,package_manifest=manifest,read_evidence=evidence_reader)
    require(not result['release_blockers'] and record['rights_approved'] is True and
            record['release_approved'] is True and record['technical_release']['status']=='approved',
            'The new release is missing independent rights, technical, or owner approval')
    decisions=[record[k] for k in ('rights_review','technical_release','release_decision')]
    owner=decisions[-1]
    require(owner['role']=='owner','An explicit owner release decision is required')
    owner_id=owner['actor'].strip().casefold()
    for action in decisions[:2]:
        same_owner=action['actor'].strip().casefold()==owner_id
        require((action['role']=='owner' and same_owner) or
                (action['role']=='independent_reviewer' and not same_owner),
                'Review must be attributed to the authorizing owner or a distinct reviewer')
    decision_evidence=list(decisions)
    for lane in lanes:
        acceptance=record['compatibility'][lane]
        require(acceptance['static_accepted'] is True and acceptance['runtime_accepted'] is True and
                acceptance['runtime_test']['status']=='passed','No passing native evidence for '+lane)
        decision_evidence.append(acceptance['runtime_test'])
    for action in decision_evidence:
        for ref in action['evidence']:
            m=re.fullmatch(r'(.+) sha256:([a-f0-9]{64})',ref)
            require(m is not None and digest(evidence_reader(safe_name(m[1])))==m[2],
                    'A review evidence reference is unpinned or changed')
    for name,data in files.items():
        scan_bytes(aid+'/'+name,data)
    return manifest,files


def site_delta(base, blob, manifest, files, lanes, source, settings, withdrawn):
    """Build a deterministic comparison. Admission must run separately."""
    aid,ver=manifest.get('id'),manifest.get('version')
    require(re.fullmatch(ID,aid) and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',ver) and
            not aid.startswith('repository.') and bool(lanes) and lanes==sorted(set(lanes))
            and set(lanes)<=LANES, 'Invalid single-add-on scope')
    require(not any(n.startswith(('packages/'+aid+'/',)) for n in base)
            and not any(n.startswith(f'artwork/{lane}/{aid}/') for n in base for lane in LANES),
            'Add-on already has published files')
    for lane in sorted(LANES):
        current=f'catalogs/{lane}/addons.xml'
        root=repo.parse_xml(base[current])
        ids=[m.get('id') for m in root]
        require(root.tag=='addons' and all(m.tag=='addon' for m in root) and len(ids)==len(set(ids)) and
                aid not in ids and ids==sorted(ids) and repo.xml_bytes(root)==base[current] and
                base[current+'.sha256']==(digest(base[current])+'\n').encode(),
                'An existing catalog is not a clean, unique baseline')
    desired=dict(base)
    edited={INDEX}
    package=f'packages/{aid}/{aid}-{ver}.zip'
    additions={package:blob,package+'.sha256':(digest(blob)+'\n').encode()}
    meta=manifest.find("extension[@point='xbmc.addon.metadata']")
    require(meta is not None, 'Missing metadata')
    for lane in lanes:
        # Initially allow only core dependencies. Other dependency bindings need
        # a full release with a separately checked external/installed closure.
        core=settings[lane]['builtins']
        require(all(imp.get('addon') in core for imp in manifest.findall('requires/import')),
                'Single-add-on path requires core-only dependencies')
        repo.dependencies([manifest],core)
        current=f'catalogs/{lane}/addons.xml'
        old=repo.parse_xml(base[current])
        old.append(manifest)
        old[:]=sorted(old,key=lambda m:m.get('id'))
        desired[current]=repo.xml_bytes(old)
        edited.update({current,current+'.sha256'})
        desired[current+'.sha256']=(digest(desired[current])+'\n').encode()
        for art in meta.findall('assets/*'):
            p=safe_name(f'artwork/{lane}/{aid}/{art.text}')
            require(p not in additions,'Duplicate artwork path')
            additions[p]=files[art.text]
    require(not set(additions)&base.keys(),'Attempt to change an existing file')
    require(not set(map(safe_name,withdrawn)) & (desired.keys()|additions.keys()),
            'Candidate serves a withdrawn file')
    desired.update(additions)
    shown=', '.join(f"{settings[x]['major']} {x.title()}" for x in lanes)
    name=manifest.get('name')
    summary=meta.findtext("summary[@lang='en_GB']") or meta.findtext('summary','')
    # No old card or notice is re-rendered. Only add a reviewed package card.
    route=('Program add-ons' if manifest.find("extension[@point='xbmc.python.script']") is not None else
           'Look and feel → Skin' if manifest.find("extension[@point='xbmc.gui.skin']") is not None else 'Add-ons')
    card=(f'<li class="card"><h3><a href="{escape(source)}"><span>{escape(name)}</span></a></h3>'
          f'<p>{escape(summary)}</p><p class="route">{escape(route)}</p><ul class="versions" role="list">'
          f'<li>Kodi {escape(shown)} · {escape(ver)}</li></ul><p class="project-support">'
          f'<a href="{escape(source)}/issues" aria-label="GitHub Issues for {escape(name)}">GitHub Issues</a></p></li>\n').encode()
    require(base[INDEX].count(CARDS)==1, 'Landing page anchor changed')
    desired[INDEX]=base[INDEX].replace(CARDS,CARDS+card,1)
    require(len(desired)<=MAX_FILES and sum(map(len,desired.values()))<=MAX_BYTES,
            'Candidate site limits exceeded')
    return desired, set(additions), edited


def verify_delta(base, candidate, expected, added, edited, aid, lanes):
    require(set(base)<=set(candidate) and set(candidate)-set(base)==added,'Unexpected added or removed file')
    require({p for p in base if base[p]!=candidate[p]}==edited,'Unrelated existing file changed')
    for lane in lanes:
        p=f'catalogs/{lane}/addons.xml'
        now=repo.parse_xml(candidate[p])
        matches=[m for m in now if m.get('id')==aid]
        require(len(matches)==1,'Unexpected new catalog rows')
        now.remove(matches[0])
        require(repo.xml_bytes(now)==base[p], 'Existing catalog entries or order changed')
        require(candidate[p+'.sha256']==(digest(candidate[p])+'\n').encode(),'Catalog sidecar mismatch')
    require(candidate==expected,'Prepared site differs from the reproducible delta')


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('baseline','freeze','withdrawals','ledger','package','review','evidence','candidate'):
        p.add_argument('--'+key,type=Path,required=True)
    for key in ('freeze-sha256','review-sha256','ledger-sha256','pages-parent'):
        p.add_argument('--'+key,required=True)
    p.add_argument('--lane',action='append',required=True)
    args=p.parse_args(argv)
    try:
        require(__debug__,'Do not disable independent archive assertions')
        base=load_site(args.baseline)
        freeze=json.loads(args.freeze.read_bytes())
        withdrawals=json.loads(args.withdrawals.read_bytes())
        verify_baseline(base,freeze,args.freeze_sha256,args.pages_parent,withdrawals)
        ledger=args.ledger.read_bytes()
        require(digest(ledger)==args.ledger_sha256,'Trusted release ledger changed')
        history=json.loads(ledger)['packages']
        require(args.package.stat().st_size<=repo.MAX_ZIP_BYTES,'Package too large')
        blob=args.package.read_bytes()
        record=json.loads(args.review.read_bytes())
        lanes=sorted(args.lane)
        manifest,files=assess_new(blob,record,args.review_sha256,lanes,history,
                                  lambda n:repo.safe_path(args.evidence,n).read_bytes())
        config=repo.load_config()
        expected,added,edited=site_delta(base,blob,manifest,files,lanes,record['source_repository'],
                                        config['lanes'],withdrawals)
        verify_delta(base,load_site(args.candidate),expected,added,edited,manifest.get('id'),lanes)
        for name in sorted(added|edited):
            scan_bytes(name,expected[name])
        print(json.dumps({'status':'VERIFIED_SINGLE_RELEASE_DELTA','publication_authorized':False,
                         'pages_parent':args.pages_parent,'package_sha256':digest(blob),
                         'site_sha256':digest(json_bytes(site_manifest(expected)))},sort_keys=True))
        return 0
    except (AssertionError,ValueError,KeyError,TypeError,OSError) as exc:
        print(json.dumps({'status':'BLOCKED','reason':str(exc),'publication_authorized':False}))
        return 1


if __name__=='__main__':
    raise SystemExit(main())
