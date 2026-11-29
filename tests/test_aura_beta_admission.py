"""Synthetic controls for both schema-5 Aura Beta admission consumers."""
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import approval_contract
import audit_aura_beta
import aura_beta


class AuraBetaAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = aura_beta.load_pinned(aura_beta.POLICY_FILE, aura_beta.POLICY_SHA256)
        cls.owner = aura_beta.load_pinned(aura_beta.OWNER_FILE, aura_beta.OWNER_SHA256)
        cls.blob = bytes(cls.policy['artifact']['bytes'])
        cls.files = {f'extras/{i}.png': str(i).encode() for i in range(1307)}
        cls.files.update({'fanart.jpg': b'synthetic fanart', 'icon.png': b'synthetic icon'})
        inventory = {name: hashlib.sha256(value).hexdigest() for name, value in cls.files.items()}
        cls.policy['artifact'].update(
            sha256=hashlib.sha256(cls.blob).hexdigest(),
            runtime_inventory_sha256=approval_contract.exception_digest(inventory),
            manifest=hashlib.sha256(('\n'.join(sorted(cls.files))+'\n').encode()).hexdigest())
        cls.policy['retained_artwork_sha256'] = {name: inventory[name] for name in ('fanart.jpg', 'icon.png')}
        cls.manifest = ET.fromstring('<addon id="skin.aura" version="2.2.0"/>')
        cls.source = cls.policy['artifact']['source']
        cls.config = cls.policy['destination']
        cls.started = cls.owner['recorded_at']
        cls.current = aura_beta.timestamp(cls.started)
        cls.record = {
            'schema_version': 5, 'approval_policy': cls.policy['id'],
            'approval_lanes': ['omega'], 'package_sha256': cls.policy['artifact']['sha256'],
            'source_repository': cls.policy['artifact']['source_repository'], 'source_commit': cls.source,
            'fixture_only': False, 'runtime_files': inventory,
            'rights_approved': False, 'rights_review': {'status': 'pending'},
            'release_approved': True, 'unresolved_risks': [cls.policy['finding']],
        }
        template = {'actor': 'Independent test fixture', 'role': 'independent_reviewer',
                    'recorded_at': cls.started, 'rationale': 'Synthetic unit control',
                    'evidence': cls.policy['finding']['evidence']}
        cls.record['owner_acknowledgment'] = {
            **template, 'status': 'acknowledged', 'actor': cls.owner['actor'],
            'role': 'owner', 'risk_ids': ['RIGHTS-BRANDING'], 'evidence': [aura_beta.OWNER_REF],
        }
        cls.record['technical_release'] = {**template, 'status': 'approved'}
        cls.record['compatibility'] = {'omega': {
            'static_accepted': True, 'runtime_accepted': True, 'evidence': template['evidence'],
            'runtime_test': {**template, 'status': 'passed', 'platform': 'test', 'kodi_version': '21.3',
                             'scope': 'test', 'outstanding_tests': []},
        }}
        cls.record['aura_beta_admission'] = {
            'policy_sha256': aura_beta.POLICY_SHA256,
            'independent_review': {
                **template, 'status': 'verified', 'risk_ids': ['RIGHTS-BRANDING'],
                'rights_verified': False, 'permissions_granted': False, 'established_prohibition_identified': False,
            },
        }
        cls.record['release_decision'] = {
            **template, 'status': 'approved', 'actor': cls.owner['actor'], 'role': 'owner',
            'evidence': [aura_beta.OWNER_REF, *template['evidence']],
            'aura_beta_admission_sha256': approval_contract.exception_digest(cls.record['aura_beta_admission']),
        }

    def produce(self, record, lanes=None, identity=('skin.aura', '2.2.0'), now=None):
        with patch.object(aura_beta, 'load_pinned', side_effect=lambda name, _: (
                self.policy if name == aura_beta.POLICY_FILE else self.owner)), patch.object(
                approval_contract, 'utc_now', return_value=now or self.current):
            return approval_contract.assess(record, lanes if lanes is not None else ['omega'], identity)

    def audit(self, record, lanes=None, manifest=None, blob=None, config=None, now=None, files=None):
        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return now or self.current

        with patch.object(audit_aura_beta, 'pinned', side_effect=lambda key: (
                (aura_beta.POLICY_SHA256, self.policy) if key == 'aura_beta_policy_sha256'
                else (aura_beta.OWNER_SHA256, self.owner))), patch.object(audit_aura_beta, 'datetime', Clock):
            return audit_aura_beta.audit(record, lanes if lanes is not None else ['omega'],
                manifest if manifest is not None else self.manifest,
                self.files if files is None else files, self.blob if blob is None else blob,
                self.config if config is None else config, production=True)

    def test_exact_beta_retains_unverified_rights_and_separate_publication(self):
        report = self.produce(self.record)
        self.assertEqual(report['release_blockers'], [])
        self.assertTrue(report['aura_beta_policy_active'])
        self.assertFalse(report['rights_approved'])
        self.assertFalse(report['publication_authorized'])
        self.assertEqual(report['unresolved_risks'], [self.policy['finding']])
        self.assertTrue(self.audit(self.record))

    def test_reject_mismatched_version_addon_lanes_destination_and_bytes(self):
        for addon, version in [('skin.aura', '2.2.1'), ('skin.other', '2.2.0')]:
            with self.subTest(addon=addon, version=version):
                with self.assertRaises(ValueError):
                    self.produce(self.record, identity=(addon, version))
                with self.assertRaises(AssertionError):
                    self.audit(self.record, manifest=ET.Element('addon', id=addon, version=version))
        for lanes in ([], ['nexus'], ['omega', 'matrix'], ['omega', 'omega']):
            with self.subTest(lanes=lanes):
                with self.assertRaises((ValueError, KeyError)):
                    self.produce(self.record, lanes=lanes)
                with self.assertRaises(AssertionError):
                    self.audit(self.record, lanes=lanes)
        changed = {**self.config, 'github_repository_id': 77}
        with self.assertRaises(ValueError):
            aura_beta.destination(changed, len(self.blob))
        with self.assertRaises(AssertionError):
            self.audit(self.record, config=changed)
        with self.assertRaises(ValueError):
            aura_beta.destination(self.config, len(self.blob)-1)
        with self.assertRaises(AssertionError):
            self.audit(self.record, blob=b'wrong archive')
        with self.assertRaises(AssertionError):
            self.audit(self.record, files={**self.files, 'icon.png': b'wrong icon'})

    def test_reject_changed_record_and_prohibited_material(self):
        for fields, value in (
            (('source_commit',), '0'*40), (('package_sha256',), '0'*64),
            (('runtime_files', 'fanart.jpg'), '0'*64),
            (('unresolved_risks',), [self.policy['finding'], {
                **self.policy['finding'], 'id': 'RIGHTS-OTHER'}]),
            (('rights_approved',), True),
            (('owner_acknowledgment', 'actor'), 'Another owner'),
            (('owner_acknowledgment', 'risk_ids'), []),
            (('aura_beta_admission', 'policy_sha256'), '0'*64),
            (('aura_beta_admission', 'independent_review', 'actor'), 'KCOOK98765'),
            (('aura_beta_admission', 'independent_review', 'rights_verified'), True),
            (('aura_beta_admission', 'independent_review', 'permissions_granted'), True),
            (('aura_beta_admission', 'independent_review', 'established_prohibition_identified'), True),
            (('release_decision', 'aura_beta_admission_sha256'), '0'*64),
        ):
            with self.subTest(fields=fields):
                record = copy.deepcopy(self.record)
                node = record
                for key in fields[:-1]:
                    node = node[key]
                node[fields[-1]] = value
                with self.assertRaises(ValueError):
                    self.produce(record)
                with self.assertRaises(AssertionError):
                    self.audit(record)

    def test_expiry_and_revoked_or_pending_review_block(self):
        for now in (datetime(2026, 11, 1, tzinfo=timezone.utc), aura_beta.timestamp(self.policy['expires_at'])):
            with self.subTest(now=now):
                with self.assertRaises(ValueError):
                    self.produce(self.record, now=now)
                with self.assertRaises(AssertionError):
                    self.audit(self.record, now=now)
        for status in ('pending', 'rejected', 'revoked'):
            with self.subTest(status=status):
                record = copy.deepcopy(self.record)
                review = record['aura_beta_admission']['independent_review']
                if status == 'pending':
                    review.clear()
                review['status'] = status
                with self.assertRaises(ValueError):
                    self.produce(record)
                with self.assertRaises(AssertionError):
                    self.audit(record)

    def test_runtime_and_package_admission_are_required(self):
        record = copy.deepcopy(self.record)
        record['release_approved'] = False
        record['release_decision'] = {'status': 'pending'}
        self.assertEqual(self.produce(record)['release_blockers'], ['release_approved'])
        with self.assertRaises(AssertionError):
            self.audit(record)
        record = copy.deepcopy(self.record)
        record['compatibility']['omega']['runtime_accepted'] = False
        record['compatibility']['omega']['runtime_test'] = {'status': 'pending'}
        with self.assertRaises(ValueError):
            self.produce(record)
        with self.assertRaises(AssertionError):
            self.audit(record)

    def test_strict_cannot_use_beta_evidence_or_bypass_rights(self):
        record = copy.deepcopy(self.record)
        record.update(schema_version=2, approval_policy='strict-v1', release_approved=False,
                      release_decision={'status': 'pending'})
        with self.assertRaises(ValueError):
            self.produce(record)
        del record['aura_beta_admission']
        self.assertIn('Unresolved risk: RIGHTS-BRANDING', self.produce(record)['release_blockers'])

    def test_pinned_policy_and_owner_receipt_cannot_be_substituted(self):
        for name in (aura_beta.POLICY_FILE, aura_beta.OWNER_FILE):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    aura_beta.load_pinned(name, '0'*64)
        for name in audit_aura_beta.PINNED:
            filename, _ = audit_aura_beta.PINNED[name]
            with self.subTest(name=name), patch.dict(audit_aura_beta.PINNED, {name: (filename, '0'*64)}):
                with self.assertRaises(AssertionError):
                    audit_aura_beta.pinned(name)
