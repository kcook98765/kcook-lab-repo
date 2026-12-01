"""Failure controls for package admission and repository trust boundaries."""
import copy
from html import escape
import io
import json
from pathlib import Path
import stat
import sys
import tempfile
import shutil
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import repository as r
import audit_candidate as audit
import qualify as q
import check_publication as publication
import test_intake

class BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (r.ROOT/'reports').mkdir(exist_ok=True)
    def setUp(self):
        self.files = r.installer(r.load_config(),'fixture')
    def malicious_zip(self, name, mode=0o100644):
        out = io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:
            for n,b in self.files.items():
                z.writestr('repository.ai.kodi/'+n,b)
            info = zipfile.ZipInfo(name);info.external_attr=mode<<16
            z.writestr(info,b'forbidden')
        return out.getvalue()
    def test_traversal_and_absolute(self):
        for name in ['../escape','/absolute','C:/escape','repository.ai.kodi/../escape','repository.ai.kodi/..\\escape','repository.ai.kodi//escape','repository.ai.kodi/./escape']:
            with self.subTest(name=name),self.assertRaises(ValueError):r.inspect_zip(self.malicious_zip(name))
    def test_symlink_and_device(self):
        for mode in [stat.S_IFLNK|0o777,stat.S_IFCHR|0o600]:
            with self.assertRaises(ValueError):r.inspect_zip(self.malicious_zip('repository.ai.kodi/link',mode))
    def test_development_contamination(self):
        for name in ['.git/config','.opencode/agents/a.md','tests/test.py','docs/PLAN.md','AGENTS.md','opencode.json','__pycache__/a.pyc','.env','requirements.txt']:
            with self.subTest(name=name),self.assertRaises(ValueError):r.inspect_zip(self.malicious_zip('repository.ai.kodi/'+name))
    def test_duplicate_and_wrong_root(self):
        for name in ['repository.ai.kodi/addon.xml','repository.ai.kodi/ADDON.XML','wrong/root.txt']:
            with self.assertRaises((ValueError,ET.ParseError)):r.inspect_zip(self.malicious_zip(name))
    def test_allowlist_mismatch(self):
        with self.assertRaises(ValueError):r.inspect_zip(r.zip_bytes(self.files),{'addon.xml':'0'*64})
    def test_xml_entities(self):
        text='<!DOCTYPE addon [<!ENTITY x "y">]><addon/>'
        for encoding in ['utf-8','utf-16','utf-16le','utf-16be']:
            with self.subTest(encoding=encoding),self.assertRaises(ValueError):r.parse_xml(text.encode(encoding))
    def test_catalog_indentation_is_not_a_manifest_change(self):
        manifest=r.parse_xml(self.files['addon.xml'])
        catalog=ET.Element('addons');catalog.append(copy.deepcopy(manifest))
        entry=r.parse_xml(r.xml_bytes(catalog))[0]
        self.assertEqual(r.xml_bytes(entry),r.xml_bytes(manifest))
        entry.set('version','9.0.0')
        self.assertNotEqual(r.xml_bytes(entry),r.xml_bytes(manifest))
    def test_missing_entry_and_asset(self):
        files = dict(self.files);del files['resources/icon.png']
        with self.assertRaises(ValueError):r.zip_bytes(files)
    def test_missing_and_too_old_dependency(self):
        manifest = r.parse_xml(self.files['addon.xml'])
        for available in [{},{'xbmc.addon':'12.0.0'}]:
            with self.assertRaises(ValueError):r.dependencies([manifest],available)
    def test_dependency_cycles(self):
        a=ET.fromstring('<addon id="script.a" version="1.0.0"><requires><import addon="script.b" version="1.0.0"/></requires></addon>')
        b=ET.fromstring('<addon id="script.b" version="1.0.0"><requires><import addon="script.a" version="1.0.0"/></requires></addon>')
        with self.assertRaises(ValueError):r.dependencies([a,b],{})
    def test_optional_dependency_is_reported(self):
        a=ET.fromstring('<addon id="script.a" version="1.0.0"><requires><import addon="script.b" version="1.0.0" optional="true"/></requires></addon>')
        self.assertEqual(len(r.dependencies([a],{})),1)
    def test_version_reuse_is_rejected(self):
        with tempfile.TemporaryDirectory(dir=r.ROOT/'reports') as temp:
            p=Path(temp)/'same-1.0.0.zip';r.write_output(p,b'first',immutable=True)
            with self.assertRaises(ValueError):r.write_output(p,b'changed',immutable=True)
            self.assertEqual(p.read_bytes(),b'first')
    def test_piers_rc_and_future_exclusion(self):
        manifest=r.parse_xml(self.files['addon.xml'])
        self.assertEqual(len(q.selection(manifest,'21.90.901')),1)
        self.assertEqual(q.selection(manifest,'23.0.0'),[])
    def test_stale_production_approval_rejected(self):
        with tempfile.TemporaryDirectory(dir=r.ROOT/'reports') as temp:
            root=Path(temp);(root/'config').mkdir();(root/'incoming').mkdir();(root/'releases').mkdir()
            blob=r.zip_bytes(self.files);(root/'incoming/package.zip').write_bytes(blob)
            record={'package_sha256':'0'*64,'release_approved':True,'rights_approved':True,'fixture_only':False}
            raw=r.json_bytes(record);(root/'incoming/review.json').write_bytes(raw)
            (root/'config/production.json').write_bytes(r.json_bytes({'external_dependencies':{},'packages':[{'zip':'package.zip','sha256':r.sha(blob),'review_record':'review.json','review_record_sha256':r.sha(raw),'lanes':['nexus']}]}))
            (root/'releases/manifest.json').write_bytes(r.json_bytes({'packages':[]}))
            with patch.object(r,'ROOT',root),self.assertRaisesRegex(ValueError,'approval'):r.production_packages({})
    def test_historical_release_removal_rejected(self):
        with tempfile.TemporaryDirectory(dir=r.ROOT/'reports') as temp:
            root=Path(temp);(root/'config').mkdir();(root/'releases').mkdir()
            (root/'config/production.json').write_bytes(r.json_bytes({'external_dependencies':{},'packages':[]}))
            (root/'releases/manifest.json').write_bytes(r.json_bytes({'packages':[{'id':'script.previous','version':'1.0.0','sha256':'0'*64}]}))
            with patch.object(r,'ROOT',root),self.assertRaisesRegex(ValueError,'Historical'):r.production_packages({})

class PublicationTests(unittest.TestCase):
    def test_tessera_retirement_keeps_the_archives_and_hub_only_on_omega(self):
        inputs = json.loads((r.ROOT / 'config/production.json').read_text())['packages']
        ledger = json.loads((r.ROOT / 'releases/manifest.json').read_text())['packages']
        pins = {(row['id'], row['version']): row['sha256'] for row in ledger}
        for addon in ('skin.tessera', 'script.tessera.layout'):
            retired = [row for row in inputs if row['zip'].startswith(addon + '-')]
            self.assertTrue(retired, addon)
            self.assertTrue(all(row['lanes'] == [] for row in retired), addon)
            archive, = (row for row in retired if row['zip'] == f'{addon}-0.8.7.zip')
            self.assertEqual(archive['sha256'], pins[addon, '0.8.7'])
        active, = (row for row in inputs if row['zip'].startswith('script.tessera.home-') and row['lanes'])
        self.assertEqual(active['lanes'], ['omega'])

    def test_rebrand_preserves_kodi_id_and_uses_new_origin(self):
        config = r.load_config()
        self.assertEqual(config['github_repository'], 'kcook98765/kcook-lab-repo')
        self.assertEqual(config['base_url'], 'https://kcook98765.github.io/kcook-lab-repo/')
        manifest = r.parse_xml(r.installer(config, 'production')['addon.xml'])
        self.assertEqual(manifest.get('id'), 'repository.ai.kodi')
        self.assertEqual(manifest.get('name'), 'kcook-lab-repo')
        self.assertEqual(manifest.get('version'), '0.1.1')
        self.assertEqual(manifest.get('provider-name'), 'kcook-lab-repo maintainers')
        self.assertEqual(manifest.findtext("extension[@point='xbmc.addon.metadata']/source"),
                         'https://github.com/kcook98765/kcook-lab-repo')
        for directory, lane in zip(manifest.findall("extension[@point='xbmc.addon.repository']/dir"),
                                   ('matrix', 'nexus', 'omega', 'piers')):
            for tag, suffix in [('info', f'catalogs/{lane}/addons.xml'),
                                ('checksum', f'catalogs/{lane}/addons.xml.sha256'),
                                ('datadir', 'packages/'), ('artdir', f'artwork/{lane}/')]:
                self.assertEqual(directory.findtext(tag), config['base_url'] + suffix)

    def test_installer_source_matches_generated_runtime(self):
        files=r.installer(r.load_config(),'production')
        self.assertEqual({p.relative_to(r.ROOT/'packages/repository.ai.kodi').as_posix():p.read_bytes()
                          for p in (r.ROOT/'packages/repository.ai.kodi').rglob('*') if p.is_file()},files)

    def test_secret_and_private_path_controls(self):
        for value in [b'gh' + b'p_' + b'A'*36,b'sk-' + b'proj-' + b'A'*40,
                      b'OPENAI_' + b'API_KEY=' + b'A'*40,b'/' + b'home/user/private']:
            with self.subTest(value=value[:8]),self.assertRaises(ValueError):
                publication.scan_bytes('synthetic-control',value)
        publication.scan_bytes('documentation',b'Use environment variables without committing credentials.')

    def test_extra_fixture_site_path_is_rejected_even_with_matching_plan(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for name in ['config','packages','releases']:
                shutil.copytree(r.ROOT/name,root/name)
            shutil.copy(r.ROOT/'LICENSE',root/'LICENSE')
            (root/'config/production.json').write_bytes(r.json_bytes({'packages': [], 'external_dependencies': {}}))
            (root/'releases/manifest.json').write_bytes(r.json_bytes({'schema': 1, 'packages': []}))
            with patch.object(r,'ROOT',root),patch.object(publication,'ROOT',root), \
                    patch.object(publication.audit_candidate,'ROOT',root):
                r.build('production')
                path=root/'dist/production/release-plan.json'
                plan=json.loads(path.read_text())
                publication.site_audit(plan)
                name='qualification/catalogs/nexus/addons.xml'
                file=root/'dist/production/site'/name;file.parent.mkdir(parents=True);file.write_bytes(b'unreleased')
                plan['site_files'][name]=r.sha(file.read_bytes())
                plan['site_manifest_sha256']=r.sha(r.json_bytes(plan['site_files']))
                path.write_bytes(r.json_bytes(plan))
                with self.assertRaisesRegex(AssertionError,'public site files'):
                    publication.site_audit(plan)

class PublicLandingTests(unittest.TestCase):
    setUp = test_intake.IntakeTests.setUp
    files = test_intake.IntakeTests.files
    admit = test_intake.IntakeTests.admit

    def test_active_lane_metadata_and_links_are_bound_and_audited(self):
        files = self.files(floor='3.0.0')
        manifest = r.parse_xml(files['addon.xml'])
        name = 'Synthetic <Guide>'
        summary = 'Browse A & B'
        manifest.set('name', name)
        manifest.find("extension[@point='xbmc.addon.metadata']/summary").text = summary
        forum = ET.SubElement(manifest.find("extension[@point='xbmc.addon.metadata']"), 'forum')
        forum.text = 'https://forum.kodi.tv/showthread.php?tid=328558'
        files['addon.xml'] = r.xml_bytes(manifest)
        self.admit(files, lanes=['matrix'])
        active_forum = 'https://forum.kodi.tv/showthread.php?tid=123456'
        forum.text = active_forum
        files['addon.xml'] = r.xml_bytes(manifest)
        self.admit(files, lanes=['nexus', 'omega'], ver='1.1.0')
        forum.text = 'https://forum.kodi.tv/showthread.php?tid=234567'
        files['addon.xml'] = r.xml_bytes(manifest)
        self.admit(files, lanes=[], ver='1.2.0')
        r.build('production')
        output = self.root/'dist/production'
        path = output/'site/index.html'
        page = path.read_text()
        source = 'https://github.com/example/synthetic'
        self.assertEqual(page.count(f'<a href="{source}"><span>{escape(name)}</span></a>'), 1)
        self.assertIn(f'<a href="{source}/issues" aria-label="GitHub Issues for {escape(name)}">GitHub Issues</a>', page)
        self.assertEqual(page.count(f'href="{active_forum}"'), 1)
        self.assertNotIn('tid=328558', page)
        self.assertNotIn('tid=234567', page)
        catalog = r.parse_xml((output/'site/catalogs/omega/addons.xml').read_bytes())
        self.assertEqual(catalog.findtext("addon[@id='plugin.video.example']/extension[@point='xbmc.addon.metadata']/forum"),
                         active_forum)
        self.assertIn(f'<p>{escape(summary)}</p>', page)
        self.assertIn('Video add-ons', page)
        self.assertIn('Kodi 19 Matrix · 1.0.0', page)
        self.assertIn('Kodi 20 Nexus, 21 Omega · 1.1.0', page)
        self.assertIn('22 Piers (installer only)', page)
        self.assertNotIn('1.2.0', page)
        self.assertEqual(audit.audit('production')['status'], 'PASS')
        plan_path = output/'release-plan.json'
        plan = json.loads(plan_path.read_text())
        for reviewed, forged in [(escape(summary), 'Edited summary'),
                                 (source, 'https://github.com/other/source'),
                                 (active_forum, 'https://forum.kodi.tv/showthread.php?tid=345678')]:
            with self.subTest(forged=forged):
                changed = page.replace(reviewed, forged).encode()
                path.write_bytes(changed)
                plan['site_files']['index.html'] = r.sha(changed)
                plan['site_manifest_sha256'] = r.sha(r.json_bytes(plan['site_files']))
                plan_path.write_bytes(r.json_bytes(plan))
                with self.assertRaisesRegex(AssertionError, 'disclosure/index'):
                    audit.audit('production')

    def test_forum_links_require_a_current_project_thread(self):
        config = r.load_config()
        filename = 'repository.ai.kodi-0.1.1.zip'
        project = ('plugin.video.example', 'Example', '', [('xbmc.python.pluginsource', 'video')],
                   'https://github.com/example/synthetic')
        aid, name, summary, extensions, source = project
        older_forum = 'https://forum.kodi.tv/showthread.php?tid=123456'
        for forum in ('', 'https://forum.kodi.tv/showthread.php?tid=282157',
                      'https://forum.kodi.tv/showthread.php?tid=328558',
                      'https://forum.kodi.tv.example/showthread.php?tid=456789'):
            with self.subTest(forum=forum):
                entries = [
                    ('matrix', aid, '1.0.0', name, summary, extensions, source, older_forum),
                    ('omega', aid, '1.1.0', name, summary, extensions, source, forum),
                ]
                page = audit.render_public_index(config['base_url'], config['github_repository'],
                                                 filename, config['lanes'], entries, '')
                self.assertNotIn('aria-label="Kodi Forum for', page)

    def test_bootstrap_and_ordered_raw_notice_fragments(self):
        config = r.load_config()
        filename = 'repository.ai.kodi-0.1.1.zip'
        source = 'https://github.com/example/synthetic'
        entries = [('omega', 'plugin.video.example', '1.0.0', source, 'Summary',
                    [('xbmc.python.pluginsource', 'video')], source, '')]
        text = escape('Long token: ' + 'x'*70000 + '\n<example>&')
        notices = ('<section data-unofficial-package="plugin.video.example-0.9.0">'
                   f'<h2>plugin.video.example 0.9.0</h2><pre>{text}</pre></section>'
                   '<section data-incremental-alpha-package="plugin.video.example-1.0.0">'
                   '<h2>plugin.video.example 1.0.0 ALPHA coverage</h2><pre>{}</pre></section>')
        page = audit.render_public_index(config['base_url'], config['github_repository'], filename,
                                         config['lanes'], entries, notices)
        anchor = f'<a href="{filename}">{filename}</a>'
        self.assertEqual(page.count(anchor), 1)
        self.assertIn(anchor + '</p>', page)
        self.assertIn(f'<a href="{filename}.sha256">Installer SHA-256 checksum</a>', page)
        self.assertIn(f'id="source-url">{config["base_url"]}</code>', page)
        self.assertIn('type="button" hidden>Copy source URL</button>', page)
        self.assertIn('id="copy-status" role="status"', page)
        self.assertIn('/blob/main/README.md#repository-installation">Documentation</a>', page)
        readme = Path(__file__).resolve().parents[1] / 'README.md'
        self.assertIn('\n## Repository installation\n', readme.read_text())
        self.assertEqual(q.bootstrap_listing(page, 'production'),
                         {str(major): [filename] for major in (19, 20, 21, 22)})
        heading = '<h2 id="disclosure-title">Release disclosures</h2>\n'
        start = page.index(heading) + len(heading)
        end = page.index('\n</section>', start)
        self.assertGreater(start, page.index('Available add-ons'))
        self.assertIn('white-space: pre-wrap; overflow-wrap: anywhere', page)
        self.assertEqual(page[start:end].encode(), notices.encode())


if __name__=='__main__':unittest.main()
