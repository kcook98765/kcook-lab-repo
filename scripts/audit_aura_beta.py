"""Independent admission checks for the frozen Aura Beta production input."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = 'aura-beta-branding-2.2.0-v1'
PINNED = {
    'aura_beta_policy_sha256': ('policies/aura-beta-branding-2.2.0.json',
                               'cc75b6e95b59afa95f4ca7733b131793ae02564463f77f919910c3a56927168b'),
    'aura_beta_owner_sha256': ('policies/aura-beta-branding-owner-approval.json',
                              '65c814eb4fad9b004bad6fad34afffd9ccd14040854b126a952cd369df88b3e2'),
}


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                             ensure_ascii=True).encode()).hexdigest()


def pinned(key):
    filename, expected = PINNED[key]
    data = (ROOT/filename).read_bytes()
    assert sha256(data).hexdigest() == expected, 'Aura Beta independent policy pin mismatch'
    return expected, json.loads(data)


def utc(value):
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def audit(record, lanes, manifest, files, blob, config, *, production):
    policy_hash, policy = pinned('aura_beta_policy_sha256')
    owner_hash, owner = pinned('aura_beta_owner_sha256')
    artifact = policy['artifact']
    assert policy['id'] == POLICY and artifact['designation'] == 'BETA'
    assert record['schema_version'] == 5 and record['approval_policy'] == POLICY
    assert (manifest.attrib['id'], manifest.attrib['version']) == ('skin.aura', '2.2.0')
    assert sha256(blob).hexdigest() == artifact['sha256'] == record['package_sha256']
    assert len(blob) == artifact['bytes'] == 13_633_237
    assert record['source_repository'] == artifact['source_repository']
    assert record['source_commit'] == artifact['source'] and record['fixture_only'] is False
    assert [lanes, record['approval_lanes'], policy['lanes']] == [['omega']]*3
    assert all(config.get(key) == value for key, value in policy['destination'].items())
    inventory = {name: sha256(content).hexdigest() for name, content in files.items()}
    assert inventory == record['runtime_files'] and len(inventory) == artifact['runtime_files'] == 1309
    assert sha256(('\n'.join(sorted(files))+'\n').encode()).hexdigest() == artifact['manifest']
    assert digest(inventory) == artifact['runtime_inventory_sha256']
    assert {name: inventory[name] for name in ('fanart.jpg', 'icon.png')} == policy['retained_artwork_sha256']
    assert record['rights_approved'] is False and record['rights_review'] == {'status': 'pending'}
    assert policy['finding']['id'] == 'RIGHTS-BRANDING' and record['unresolved_risks'] == [policy['finding']]
    assert owner['actor'] == 'kcook98765' and owner['role'] == 'owner' and owner['status'] == 'approved'
    assert owner['production_package_admission_authorized'] is True
    assert owner['policy_sha256'] == policy_hash and owner['risk_id'] == 'RIGHTS-BRANDING'
    assert not any(owner[k] for k in ('third_party_rights_verified', 'publication_authorized', 'merge_authorized'))
    owner_ref = 'evidence/aura-beta-2.2.0/OWNER-APPROVAL.json sha256:' + owner_hash
    ack = record['owner_acknowledgment']
    assert (ack['status'], ack['actor'], ack['role'], ack['recorded_at']) == (
        'acknowledged', owner['actor'], 'owner', owner['recorded_at'])
    assert ack['risk_ids'] == ['RIGHTS-BRANDING'] and owner_ref in ack['evidence']
    value = record['aura_beta_admission']
    assert set(value) == {'policy_sha256', 'independent_review'} and value['policy_sha256'] == policy_hash
    review = value['independent_review']
    now = datetime.now(timezone.utc)
    active = review['status'] == 'verified'
    if active:
        assert review['role'] == 'independent_reviewer'
        assert review['actor'].strip().casefold() != owner['actor'].casefold()
        assert review['risk_ids'] == ['RIGHTS-BRANDING']
        assert all(review[k] is False for k in ('rights_verified', 'permissions_granted',
                                                 'established_prohibition_identified'))
        assert review['evidence']
        active = utc(owner['recorded_at']) <= utc(review['recorded_at']) <= now < utc(policy['expires_at'])
    if production:
        assert active, 'Aura Beta independent review or expiry blocks admission'
        assert set(record['compatibility']) == {'omega'}
        lane = record['compatibility']['omega']
        assert lane['static_accepted'] is True and lane['runtime_accepted'] is True and lane['evidence']
        assert lane['runtime_test']['status'] == 'passed' and lane['runtime_test']['outstanding_tests'] == []
        assert record['technical_release']['status'] == 'approved'
        approval = record['release_decision']
        assert record['release_approved'] is True and approval['status'] == 'approved'
        assert approval['role'] == 'owner' and approval['actor'] == owner['actor']
        assert approval['aura_beta_admission_sha256'] == digest(value)
        assert utc(review['recorded_at']) <= utc(approval['recorded_at']) <= now
        assert {owner_ref, *review['evidence']} <= set(approval['evidence'])
    return active


def toolchain():
    result = {key: pinned(key)[0] for key in PINNED}
    for name in ('aura_beta', 'audit_aura_beta'):
        result[name+'_module_sha256'] = sha256((ROOT/'scripts'/f'{name}.py').read_bytes()).hexdigest()
    return result
