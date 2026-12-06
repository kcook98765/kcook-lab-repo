"""Synthetic controls: no real approval records are replaced by these tests."""
import copy
import unittest
import xml.etree.ElementTree as ET

import independent_release as single
import repository as repo


class SingleTests(unittest.TestCase):
    def setUp(self):
        self.settings=repo.load_config()['lanes']
        self.source='https://github.com/example/addon'
        self.manifest=ET.fromstring('''<addon id="script.demo" name="Demo" provider-name="Synthetic" version="1.0.0">
<requires><import addon="xbmc.python" version="3.0.0"/></requires>
<extension point="xbmc.python.script" library="default.py" />
<extension point="xbmc.addon.metadata"><summary>Demo listing</summary><description>Demo</description><license>MIT</license><platform>all</platform></extension></addon>''')
        self.base={'index.html':single.CARDS+b'</ul><p>retained notice</p>',
                   'packages/skin.retained/skin.retained-1.0.0.zip':b'synthetic'}
        for lane in single.LANES:
            p=f'catalogs/{lane}/addons.xml'
            self.base[p]=repo.xml_bytes(ET.fromstring('<addons><addon id="skin.retained" version="1.0.0" /></addons>'))
            self.base[p+'.sha256']=(single.digest(self.base[p])+'\n').encode()
        self.lanes=['omega']
        self.args=[self.base,b'demo zip',self.manifest,{},self.lanes,self.source,self.settings,[]]

    def test_scope_and_repeat(self):
        site,add,edit=single.site_delta(*self.args)
        self.assertEqual(single.site_delta(*self.args),(site,add,edit))
        self.assertEqual(len(add),2)
        self.assertEqual(edit,{'index.html','catalogs/omega/addons.xml','catalogs/omega/addons.xml.sha256'})
        single.verify_delta(self.base,site,site,add,edit,'script.demo',self.lanes)

    def test_path_retirement(self):
        self.args[-1]=['packages/script.demo/script.demo-1.0.0.zip']
        with self.assertRaisesRegex(ValueError,'withdrawn'): single.site_delta(*self.args)

    def test_dependency_scope(self):
        self.manifest.find('requires/import').set('addon','plugin.video.someotheraddon')
        with self.assertRaisesRegex(ValueError,'core-only'): single.site_delta(*self.args)

    def test_old_row_changed_even_with_valid_checksum(self):
        site,add,edit=single.site_delta(*self.args)
        bad=dict(site)
        cat='catalogs/omega/addons.xml'
        bad[cat]=bad[cat].replace(b'skin.retained',b'skin.forged')
        bad[cat+'.sha256']=(single.digest(bad[cat])+'\n').encode()
        with self.assertRaisesRegex(ValueError,'Existing catalog'):
            single.verify_delta(self.base,bad,site,add,edit,'script.demo',self.lanes)

    def test_existing_zip_cannot_change(self):
        site,add,edit=single.site_delta(*self.args)
        bad=dict(site)
        bad['packages/skin.retained/skin.retained-1.0.0.zip']=b'new contents'
        with self.assertRaisesRegex(ValueError,'Unrelated'):
            single.verify_delta(self.base,bad,site,add,edit,'script.demo',self.lanes)

    def test_existing_notice_cannot_disappear(self):
        site,add,edit=single.site_delta(*self.args)
        bad=dict(site);bad['index.html']=bad['index.html'].replace(b'retained notice',b'')
        with self.assertRaisesRegex(ValueError,'reproducible'):
            single.verify_delta(self.base,bad,site,add,edit,'script.demo',self.lanes)

    def test_trusted_parent_and_no_withdrawn_baseline(self):
        freeze={'pages_parent':'a'*40,'site_files':single.site_manifest(self.base),'withdrawn_paths':[]}
        frozen=single.digest(single.json_bytes(freeze))
        single.verify_baseline(self.base,freeze,frozen,'a'*40,[])
        with self.assertRaisesRegex(ValueError,'stale'):
            single.verify_baseline(self.base,freeze,frozen,'b'*40,[])
        w=['packages/skin.retained/skin.retained-1.0.0.zip']
        freeze['withdrawn_paths']=w
        with self.assertRaisesRegex(ValueError,'Baseline still exposes'):
            single.verify_baseline(self.base,freeze,single.digest(single.json_bytes(freeze)),'a'*40,w)

    def test_existing_id_cannot_reenter(self):
        self.manifest.set('id','skin.retained')
        with self.assertRaisesRegex(ValueError,'already has'):
            single.site_delta(*self.args)

    def review_input(self):
        parts={'addon.xml':repo.xml_bytes(self.manifest),'default.py':b'print("fixture")\n','LICENSE':b'Synthetic fixture license\n'}
        z=repo.zip_bytes(parts)
        evidence=b'Example only'
        def action(status,role='independent_reviewer'):
            return {'status':status,'actor':'Fixture Owner' if role=='owner' else 'Fixture Reviewer',
                    'role':role,'recorded_at':'2026-10-22T23:00:00Z','rationale':'Synthetic only',
                    'evidence':['example.json sha256:'+single.digest(evidence)]}
        runtime=dict(action('passed'),platform='Linux fixture',kodi_version='21.3',
                     scope='Synthetic runtime evidence only',outstanding_tests=[])
        review={'schema_version':2,'approval_policy':'strict-v1','fixture_only':False,
                'approval_lanes':['omega'],'package_sha256':single.digest(z),
                'source_repository':self.source,'source_commit':'c'*40,
                'runtime_files':{n:single.digest(b) for n,b in parts.items()},
                'compatibility':{'omega': {'static_accepted':True,'runtime_accepted':True,
                                           'evidence':['synthetic'],'runtime_test':runtime}},
                'rights_review': action('verified'),'rights_approved':True,
                'technical_release': action('approved'),'release_decision':action('approved','owner'),
                'release_approved':True,'owner_acknowledgment':{'status':'not_recorded'},'unresolved_risks':[]}
        return z,review,evidence

    def evaluate_review(self,z,review,evidence):
        return single.assess_new(z,review,single.digest(single.json_bytes(review)),['omega'],[],
                                 lambda _:evidence)

    def test_approved_synthetic_evidence_still_required(self):
        z,review,evidence=self.review_input()
        m,files=self.evaluate_review(z,review,evidence)
        self.assertEqual(m.get('id'),'script.demo')
        self.assertIn('default.py',files)
        with self.assertRaisesRegex(ValueError,'unpinned or changed'):
            self.evaluate_review(z,review,evidence+b'edited')
        review['rights_review']={'status':'pending'}
        review['rights_approved']=False
        review['release_decision']={'status':'pending'}
        review['release_approved']=False
        with self.assertRaisesRegex(ValueError,'missing independent'):
            self.evaluate_review(z,review,evidence)

    def test_owner_can_supply_evidence_backed_review(self):
        z,review,evidence=self.review_input()
        for field in ('rights_review','technical_release'):
            review[field].update(role='owner',actor=review['release_decision']['actor'])
        self.assertEqual(self.evaluate_review(z,review,evidence)[0].get('id'),'script.demo')

    def test_owner_cannot_misattribute_independent_review(self):
        z,review,evidence=self.review_input()
        review['rights_review']['actor']=review['release_decision']['actor']
        with self.assertRaisesRegex(ValueError,'attributed'):
            self.evaluate_review(z,review,evidence)

    def test_unrelated_actor_cannot_claim_owner_review(self):
        z,review,evidence=self.review_input()
        review['rights_review']['role']='owner'
        with self.assertRaisesRegex(ValueError,'attributed'):
            self.evaluate_review(z,review,evidence)

    def test_owner_release_decision_is_mandatory(self):
        z,review,evidence=self.review_input()
        review['release_decision']['role']='independent_reviewer'
        with self.assertRaisesRegex(ValueError,'owner release decision'):
            self.evaluate_review(z,review,evidence)
