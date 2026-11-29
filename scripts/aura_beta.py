"""Exact Aura 2.2.0 branding-provenance admission under schema 5."""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

from approval_contract import decision, exception_digest, require

ROOT = Path(__file__).resolve().parents[1]
POLICY_FILE = 'policies/aura-beta-branding-2.2.0.json'
OWNER_FILE = 'policies/aura-beta-branding-owner-approval.json'
POLICY_SHA256 = 'cc75b6e95b59afa95f4ca7733b131793ae02564463f77f919910c3a56927168b'
OWNER_SHA256 = '65c814eb4fad9b004bad6fad34afffd9ccd14040854b126a952cd369df88b3e2'
OWNER_REF = 'evidence/aura-beta-2.2.0/OWNER-APPROVAL.json sha256:' + OWNER_SHA256


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_pinned(name, expected):
    data = (ROOT/name).read_bytes()
    require(sha(data) == expected, 'Aura Beta policy input changed: ' + name)
    return json.loads(data)


def timestamp(value):
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def destination(config, package_size):
    policy = load_pinned(POLICY_FILE, POLICY_SHA256)
    require(all(config.get(k) == v for k, v in policy['destination'].items()) and
            package_size == policy['artifact']['bytes'], 'Aura Beta destination or package size differs')


def evaluate(record, identity, lanes, now):
    policy = load_pinned(POLICY_FILE, POLICY_SHA256)
    owner = load_pinned(OWNER_FILE, OWNER_SHA256)
    artifact = policy['artifact']
    inventory = record['runtime_files']
    require(identity == (artifact['id'], artifact['version']) and lanes == policy['lanes'] and
            record['approval_lanes'] == policy['lanes'] and set(record['compatibility']) == {'omega'} and
            record['source_repository'] == artifact['source_repository'] and record['source_commit'] == artifact['source'] and
            record['package_sha256'] == artifact['sha256'] and record['fixture_only'] is False and
            len(inventory) == artifact['runtime_files'] and
            sha(''.join(name+'\n' for name in sorted(inventory)).encode()) == artifact['manifest'] and
            exception_digest(inventory) == artifact['runtime_inventory_sha256'] and
            all(inventory.get(name) == digest for name, digest in policy['retained_artwork_sha256'].items()),
            'Aura Beta exact artifact, inventory and Omega scope required')
    require(record['rights_approved'] is False and record['rights_review'] == {'status': 'pending'} and
            record['unresolved_risks'] == [policy['finding']], 'Aura Beta sole branding finding must remain pending')
    require(owner['status'] == 'approved' and owner['actor'] == 'kcook98765' and owner['role'] == 'owner' and
            owner['policy_sha256'] == POLICY_SHA256 and owner['risk_id'] == policy['finding']['id'] and
            owner['production_package_admission_authorized'] is True and all(owner[key] is False for key in
            ('publication_authorized', 'merge_authorized', 'third_party_rights_verified')),
            'Aura Beta exact owner policy authority required')
    ack = record['owner_acknowledgment']
    require(ack.get('status') == 'acknowledged' and ack.get('actor') == owner['actor'] and
            ack.get('role') == owner['role'] and ack.get('recorded_at') == owner['recorded_at'] and
            ack.get('risk_ids') == [owner['risk_id']] and OWNER_REF in ack['evidence'],
            'Aura Beta exact owner acknowledgment required')
    value = record.get('aura_beta_admission')
    require(isinstance(value, dict) and set(value) == {'policy_sha256', 'independent_review'} and
            value['policy_sha256'] == POLICY_SHA256, 'Aura Beta record must bind frozen policy')
    review = value['independent_review']
    fields = ('rights_verified', 'permissions_granted', 'established_prohibition_identified', 'risk_ids')
    decision(review, ('verified', 'pending', 'rejected', 'revoked'), extra=fields)
    start = timestamp(owner['recorded_at'])
    expires = timestamp(policy['expires_at'])
    active = start <= now < expires and review['status'] == 'verified'
    if review['status'] != 'pending':
        require(review['role'] == 'independent_reviewer' and
                review['actor'].strip().casefold() != owner['actor'].casefold() and
                review.get('risk_ids') == [owner['risk_id']] and
                all(review.get(key) is False for key in fields[:3]),
                'Aura Beta independent review must retain unverified rights and identify no prohibition')
        reviewed = timestamp(review['recorded_at'])
        active = active and start <= reviewed <= now
    if record['release_approved']:
        release = record['release_decision']
        require(active and release['role'] == owner['role'] and release['actor'] == owner['actor'] and
                release.get('aura_beta_admission_sha256') == exception_digest(value) and
                OWNER_REF in release['evidence'] and set(review['evidence']) <= set(release['evidence']) and
                reviewed <= timestamp(release['recorded_at']) <= now,
                'Aura Beta production approval must bind reviewed evidence and owner authority')
    return {
        'aura_beta_admission': value,
        'aura_beta_admission_sha256': exception_digest(value),
        'aura_beta_policy_active': active,
        'aura_beta_expires_at': policy['expires_at'],
        'aura_beta_public_disclosure': policy['public_disclosure'],
        'material_rights_admission': 'owner_directed_exact_package_exception' if active else 'blocked',
        'third_party_permission_established': False,
        'publication_authorized': False,
    }


def toolchain():
    load_pinned(POLICY_FILE, POLICY_SHA256)
    load_pinned(OWNER_FILE, OWNER_SHA256)
    return {'aura_beta_module_sha256': sha(Path(__file__).read_bytes()),
            'audit_aura_beta_module_sha256': sha((ROOT/'scripts/audit_aura_beta.py').read_bytes()),
            'aura_beta_policy_sha256': POLICY_SHA256,
            'aura_beta_owner_sha256': OWNER_SHA256}
