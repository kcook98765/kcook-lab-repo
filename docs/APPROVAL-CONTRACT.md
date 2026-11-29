# Review record contract

The separately pinned [Aura 2.1.1 cast-fix successor](AURA-2.1.1-CAST-FIX.md)
uses schema 5 with `approval_policy=aura-cast-fix-2.1.1-v1`. It represents the actual
fresh owner update/skip-tests task, not a transfer or alteration of the initial
2.1.0 policy below. Only its exact frozen source/ZIP/inventory and Omega are
enrolled. Rights remain false/pending, native acceptance false/deferred, all old
material findings/scenarios remain, and independent review is mandatory. All
other policies below retain their existing meanings and artifact scope.

The repository retains **strict admission for legacy/v1 and v2**. Rights authorization, owner risk
acknowledgment, technical release approval, observed runtime acceptance, final
release approval and operator publication authority are separate assertions.
Schemas 3, 4 and 5 add only their separately bounded routes described below. An acknowledgment cannot provide missing
rights, resolve an adverse finding or complete a test. Deferred testing remains
ineligible under strict/v3 ordinary policies. Only the separate initial-release
coverage and skin-alpha policies below may admit explicitly accepted scope while preserving
their test status. These boundaries apply to every independently developed add-on.

The [JSON Schema](REVIEW-RECORD-SCHEMA.json) describes structural interchange;
`scripts/approval_contract.py` additionally validates decision consistency, dates,
intake scope and eligibility. The builder and independent auditor load the
hash-bound inputs separately, apply that shared contract and retain their own
production, archive, dependency, retention and inventory checks. Do not run the
auditor with Python optimization. No new Python package is required.

| Assertion | Unchanged legacy meaning | Version 2 clarification |
| --- | --- | --- |
| `rights_approved` | Affirmative reviewed redistribution/rights decision, mandatory for production | Must equal `rights_review.status == verified`; an attributable evidence-backed decision covering the package's relevant rights, licenses and attribution |
| Owner acknowledgment | No admission effect | `owner_acknowledgment` names the exact unresolved risk IDs, owner identity/role, time, rationale and evidence; never satisfies another gate |
| Technical release approval | Part of the old aggregate release judgment, no separate assertion | `technical_release.status == approved` is an explicit, attributable decision about frozen bytes and technical evidence; mandatory for v2 production |
| `runtime_accepted` | Affirmative per-lane acceptance with nonempty evidence | Must equal `runtime_test.status == passed`; observed platform, Kodi version and required feature scope, evidence and zero outstanding tests are required |
| Runtime deferral | False acceptance does not explain why | `runtime_test.status == deferred`, `runtime_accepted=false`, attributable deferral, exact scope and nonempty outstanding tests; always blocks production |
| `release_approved` | Final package release approval, mandatory for production | Must equal `release_decision.status == approved`, with explicit attribution and evidence; cannot be approved while any gate remains outstanding |
| Publication authority | Separate exact operator authorization | Unchanged; plans always retain `publication_authorized=false` and no executed remote actions |

`verified` is a reviewer's assertion of a supported rights basis, not automated
legal verification. Rights evidence must cover bundled code/art, licensing and
attribution and relevant external service/content/imagery/marks findings. A code
license alone cannot establish every relevant authorization. Provider permission
must have its own actual evidence if claimed; it is not inferred from a rights
status or an acknowledgment. This policy does not invent a universal provider
permission requirement or declare a particular legal basis sufficient.

Schema 5 is the separately owner-approved exact-package change described at the end of this contract. It changes only this repository admission rule for the pinned original-assets Aura candidate; rights remain unverified and all original restrictions remain findings. It grants no third-party permission. Schemas 1–4 retain their existing meanings.

## Version 2 records

Start from [the blocked template](REVIEW-RECORD-EXAMPLE.json). The zero hashes are
placeholders. Never turn a false approval into true during migration.

- `schema_version` is exactly integer `2`; `approval_policy` is `strict-v1`.
  Unknown versions/policies reject. `approval_lanes` must equal the selected
  intake lanes without duplicates, including an empty list for retained history.
- Existing package digest, source repository/commit, runtime-file allowlist,
  `fixture_only=false`, booleans and compatibility evidence remain mandatory.
  The intake hash of the complete review record binds all decisions, evidence,
  risks, source, exact package digest, policy and lane scope together. Each
  decision inherits that scope; do not reuse it for another package or lane.
- `rights_review` has `verified`, `pending`, `rejected` or `revoked` status.
  `technical_release` and `release_decision` have `approved`, `pending`,
  `rejected` or `revoked` status. `pending` is exactly `{"status":"pending"}`.
- Every recorded action has nonblank `actor`, `role`, UTC `recorded_at`
  (`YYYY-MM-DDTHH:MM:SSZ`), `rationale` and nonempty `evidence` references.
  Identities and references are operator-reviewed attestations, not authenticated
  signatures. Retain the cited evidence immutably and verify its scope/substance
  before approving. Tools do not dereference evidence or contact a provider.
- `owner_acknowledgment` is either `{"status":"not_recorded"}` or an
  attributed `acknowledged` action with `risk_ids` exactly matching the record's
  nonempty unresolved risks and `role=owner`. It records understanding, with no release effect.
- `unresolved_risks` is a list of unique `id`, `category` (`rights`, `runtime`,
  `technical`, `other`), nonblank `description` and nonempty `evidence` records.
  **Every unresolved risk blocks v2 production**, acknowledged or otherwise.
  Verified rights alongside an unresolved rights risk, or technical approval
  alongside an unresolved technical risk, is contradictory and rejects even a
  candidate record. No owner acceptance or alternate approval defeats this rule.
- Every v2 compatibility entry includes a `runtime_test` action: `passed`,
  `deferred`, `pending` or `failed`. A nonpending action also records `platform`,
  `kodi_version`, `scope` and `outstanding_tests`. Passed requires an empty list;
  deferred/failed require a nonempty list. A runtime-risk finding alongside all
  selected lanes passing is contradictory. Pending is an unrecorded test, not
  a completed or implicitly deferred test. Static evidence remains separate.

For example, a deferral is an action with this shape (synthetic illustration):

```json
{
  "status": "deferred",
  "actor": "repository-owner",
  "role": "owner",
  "recorded_at": "2026-10-22T23:00:00Z",
  "rationale": "Eligible-account playback remains unavailable for testing",
  "evidence": ["retained-deferral-decision-reference"],
  "platform": "Linux",
  "kodi_version": "21.3",
  "scope": "Authentication and entitled VOD",
  "outstanding_tests": ["Login and session reuse", "Video and audible audio"]
}
```

This requires `runtime_accepted=false` and a pending final release decision.
It can describe a private candidate; it cannot authorize production admission.

## Compatibility, reports and migration

Unversioned and explicit integer `schema_version=1` records retain the previous
boolean contract. Valid approved legacy releases still pass. Their reports say
`legacy_approved`, `legacy_accepted` and `legacy_unspecified` rather than claiming
new rights verification, separate technical approval, actor attribution or
deferral evidence. Legacy reports retain their original narrative limitations
and native-scope findings; the structured
unresolved-risk inventory is `null` (unspecified), never an assertion of no risk.
The new v2 fields and `runtime_test` are rejected in v1 to prevent silent interpretation loss.

Upgrade **all consumers first**: builder, auditor, qualifier and preflight. Older
tools ignore additive v2 keys and cannot enforce the new contract. Then create a
new hash-bound record, retaining the old record and a supersession reference in
its narrative/evidence. Supply actual rights, technical, runtime and final
release decisions; do not synthesize actors/times or retrospectively shrink
the scope of old acceptance. Update the intake's `review_record_sha256` after
review. Historic source and package bytes remain unchanged. Regenerate local
plans after upgrading; their approval-contract digest prevents stale preflight.

Each package's plan `approval` report includes its review-record digest, decision
statuses/attribution, exact runtime deferrals/outstanding tests, unresolved risks
and all admission blockers. The auditor rederives and compares that report from
the actual hashed inputs. Qualification and publication preflight include the
same audited reports. Candidate plans always add their private-profile blocker;
a successful structural audit never means approval or runtime execution.

The generated current repository installer retains its existing infrastructure
path; this clarification does not invent native acceptance for it or broaden
that path to ordinary add-ons. Catalog selection and loopback downloads cannot
prove a real Kodi GUI install/update or all-feature add-on behavior.

## Version 3: independently developed unofficial integrations

Opt in with exactly `schema_version=3` and
`approval_policy="unofficial-integration-v1"`. Fully supported releases, including
unofficial clients with supported service-use findings, continue to use strict
v2. This route requires a nonempty list of **provider-service terms**
findings: residual uncertainty, or a known provider-authorization concern accepted
under the explicit owner-risk decision below. It supplies neither provider endorsement nor authorization to operate
an integration. Approval records and publications still require separate review
and operator authority; no existing record is automatically migrated or approved.

Retain `rights_approved=false` and `rights_review={"status":"pending"}`. Broad
rights are unverified. Do not reinterpret the old boolean as package-only rights.
Retain the existing source/package/runtime hashes, `fixture_only=false`, selected
lane scope, technical approval and completed per-lane static/runtime acceptance.
The final boolean still equals `release_decision.status == approved` and cannot
coexist with a hard blocker. Pending, deferred and failed required tests block.
No required scope can be retrospectively removed to turn unknowns into passes.
Empty lane lists require exact historical ledger membership, with acceptance
still checked over the recorded compatibility scope; they admit no new release.

Add one closed `unofficial_integration` object:

| Member | Required assertion |
| --- | --- |
| `package_distribution_review` | Attributed `verified` action with `scope=all_distributed_materials`; other statuses are `pending`, `rejected`, `revoked` and block |
| `service_use_review` | Attributed `terms_unresolved` action, or `authorization_unverified` with `upstream_provider` and the owner-risk exception below; both require `scope=runtime_service_content_and_marks`, exact provider-terms `risk_ids`, `provider_permission_obtained=false`, `provider_content_authorization=not_established`; `pending`, `blocked`, `revoked` block |
| `owner_distribution_decision` | Attributed `accepted` action with `role=owner`, exact provider-terms `risk_ids`, `authorization_claimed=false`; optionally includes the closed `provider_authorization_exception` below; `pending`, `declined`, `revoked` block |
| `disclosure` | Exactly `package_path`, `package_sha256`, `release_text`; canonical relative notice path in the hashed runtime inventory, actual nonempty UTF-8 ZIP member, and nonblank reviewed public text |

New actions use the existing `status`, `actor`, `role`, real UTC-second
`recorded_at`, `rationale`, `evidence` fields plus exactly their listed fields.
Pending is exactly `{"status":"pending"}`. New action and v3 risk evidence uses
`relative/path sha256:<64 lowercase hex>` references to immutable retained files.
The validator checks reference shape and record binding; **the operator verifies
retained file digests, provenance, scope and substance**. Tools do not fetch or
execute references. String attribution is not identity authentication.

Package and service reviewers must be independent of the accepting owner; both
reviewer actor names must differ from the accepting owner (ignoring surrounding
space and case). Owner acknowledgment remains a separate existing action with
`role=owner` naming **all** unresolved risks exactly. Acknowledgment alone has no
eligibility effect. Each service/owner action names the exact nonempty provider
terms set with no duplicates, omissions or additions. Decisions inherit the
record's exact package, source, runtime inventory, policy and lane scope.

### Explicit owner-risk provider-authorization decision

For schema 3 unofficial integrations only, the repository owner may elect to
publish independently developed software without verified provider authorization,
including when known provider terms restrict third-party integration. This is a
repository publication-policy decision; it grants no provider permission, content
rights or legal clearance. Seeking provider permission is not required for this
route. The concern remains unresolved and visible in plans and audits.

Record `service_use_review.status=authorization_unverified` and its nonblank
`upstream_provider`. Add `provider_authorization_exception` to the existing
attributed owner distribution action. It inherits that action's actor, owner
role, recording time, rationale, pinned evidence and exact risk IDs. A separate
acknowledgment by that same owner remains mandatory. Its exact required keys are:

```json
{
  "scope": "repository_provider_authorization_gate_only",
  "upstream_provider": "Synthetic provider",
  "addon_id": "plugin.video.example",
  "addon_version": "1.0.0",
  "package_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "provider_authorization_verified": false,
  "provider_terms_concern": "Known terms restrict third-party clients; owner accepts publication risk without verified permission or legal clearance.",
  "owner_accepts_risk": true,
  "expires_at": "2026-12-01T00:00:00Z"
}
```

This is a synthetic excerpt, not an approval or a complete review record. The
provider must equal the service review's provider. ID and version must equal
the independently inspected ZIP manifest; checksum must equal the frozen ZIP.
`expires_at` is a real UTC-second timestamp after the owner decision. The owner
decision must already be recorded, accepted and unexpired at every assessment,
including fresh publication preflight. Missing, malformed, future-dated, expired,
declined, revoked or mismatched decisions fail closed. Expiry does not trigger
automatic withdrawal of existing artifacts. A later promotion needs a renewed
reviewed decision. Actor identity and ownership of the repository remain facts
the operator must verify; these tools do not authenticate human signatures.

This replaces **only this repository's provider-authorization gate**. It does not
replace the independent all-materials package-rights audit, notices/attribution,
security, provenance, integrity, dependencies, runtime or final release approval.
It cannot clear a `rights`, `runtime`, `technical` or `other` finding. A package
rights defect must never be relabeled `provider_terms`. A service assessment must
record the known adverse terms and actual behavior; the owner accepts that risk
without treating the concern as resolved. A known unverified provider gate uses
`authorization_unverified`, not the prior residual-uncertainty disposition.

Absent this nested exception, the prior schema 3 route remains unchanged.
`authorization_unverified` without an active matching exception blocks release;
an exception attached to any other service status is contradictory. Broad rights
remain false/pending, provider permission remains false, and content authorization
remains `not_established`. The derived `provider_authorization_exception_active`
flag and full attributed decision appear in each plan and independent audit.

### Nonwaivable review requirements for schemas 1–4

Before recording `package_distribution_review=verified`, independently inspect
**every** source file, third-party code, artwork, media, font, binary, notice and
other ZIP member, plus exported repository artwork, metadata and promotional
assets. Establish independent development, the licensing/ownership chain,
redistribution conditions, attribution and an affirmative basis to distribute
all those materials. An MIT label, public source, generic art or absence of video
cannot replace that review. Missing attribution, unknown ownership, unauthorized
redistributed assets, copied provider applications, leaked credentials and
access-control circumvention block. Independently licensed third-party code
retains its own applicable license/notice requirements.

Assess actual accounts/entitlements, remote images/text, streaming, caching,
downloads, SDKs, application-bundle parsing, identifiers, reverse engineering and
sharing behavior. Review actual provider terms, including adverse clauses, and
retain their precise evidence. A package-distribution assessment must address
any restriction requiring authorization to **distribute the package or operate
the integration**. Missing rights to bundled or exported material always block.
The repository's separate provider-authorization gate may be replaced only by
the explicit owner-risk decision above; this changes no actual restriction or
legal obligation. Separately
licensed provider-material distribution uses the strict route with affirmative
rights evidence. No DRM, region, payment or authentication bypass exception is
created.

Only provider-service terms/applicability, runtime-use restrictions or the
explicit unverified provider-authorization concern may be `provider_terms`.
Unauthorized package content, licensing/ownership or attribution findings may
never receive that category. Every
unresolved `rights`, `runtime`, `technical` or `other` risk remains a hard blocker.
Machine validation cannot determine ownership, contractual applicability, legal
substance or authenticate reviewers. A dishonest terms label supplies no rights
and is an invalid review, even if its JSON shape passes. Retain adverse findings;
never delete, mark resolved or hide them because the owner accepts distribution.

### Disclosure, audit and compatibility

The bundled notice must explain independent/unofficial status, no provider
affiliation/endorsement and the actual project support route. Reviewed
`release_text` must also identify unresolved terms and their official URL, lack
of provider/content authorization, account/entitlement obligations and the
limited effect of the owner decision. Human review verifies meaning, including
non-affiliation and attribution; code verifies member/path/hash, nonempty text
and faithful rendering. No keyword heuristic claims to make legal judgments.
The builder escapes public notice text as text. The auditor independently
reconstructs each complete public notice from hashed records, even when a forged
plan updates site hashes. Private review evidence is never exported as a notice.

Reports separately derive `package_distribution_eligible` (all gates other than
the final release decision), `accepted_terms_risks` (full findings, still in
`unresolved_risks`) and `release_blockers`. They preserve broad rights pending,
provider/content authorization not established, the exact owner actions and
runtime scope. The auditor repeats the v3 production conjunction independently
and compares the complete report. Qualification/preflight propagate those same
reports; private candidate profiles always remain publication-ineligible.
Plans keep `publication_authorized=false`. Toolchain pins now include builder,
contract, auditor, qualifier, preflight and interchange schema. Regenerate plans
when any changes; old plans are deliberately stale.

V1/v2 semantics and installer bytes are unchanged. New fields/categories reject
in old record versions; removing/downgrading the version cannot silently admit a
v3 record. Old consumers reject v3 (and its false broad-rights boolean). Upgrade
all consumers together before considering any successor review record. Retain
historical records immutably and cite supersession evidence; never change an old
false field merely to pass. New terms, behavior/assets, complaints, revoked
evidence or adverse distribution findings require renewed review. Withdrawal
and publication remain separately authorized existing processes.

The regression fixtures in `tests/test_unofficial_integration.py` illustrate a
complete synthetic record and blocked alternatives. They are never live approval
records, provider permission or native-runtime proof. Tastemade receives no
special case and remains subject to its existing attribution, distribution,
runtime-scope and final-approval gates.

## Scoped initial-release runtime coverage exception

Opt in with schema 3 and `approval_policy="unofficial-integration-initial-release-v1"`.
This changes no v1/v2 or `unofficial-integration-v1` decisions. The provider-only
exception retains its scope, expiry and safeguards; neither exception supplies
package rights, provider permission or operator publication authority.

Add a closed `runtime_acceptance_exception` object with exactly these fields:

- `scope="initial_release_runtime_coverage_only"`, `addon_id`, `addon_version`,
  `package_sha256`, `source_commit`, nonempty unique `lanes`, UTC-second
  `expires_at`, `scenarios`, `owner_decision`, `independent_verification`.
- Each scenario has exactly `id`, `lane`, `risk_id`, `kind`, `observation`,
  `description`, `supporting_evidence`. IDs are unique. The only allowed pairs
  are `unobserved_functionality/not_observed` and
  `environment_limitation/unavailable`. Descriptions explain the missing
  observation or environmental cause. Environmental cases require unavailable
  environment evidence. None of these observations is PASS.
- Each evidence item has exactly `method` (`native`, `offline`, `environment`),
  `status` (`passed`, `not_observed`, `unavailable`), nonblank `scope`, and pinned
  `evidence` references. Supplemental passes retain their actual scope and never
  upgrade an unobserved scenario. Failed/error results cannot enter this route.
- `owner_decision` is an attributed `accepted` owner action with exact
  `scenario_ids` and runtime `risk_ids`. Other statuses are `pending`, `declined`,
  `revoked`. Its actor equals the existing distribution owner and separate
  all-risk acknowledgment owner, ignoring case/outer whitespace.
- `independent_verification` is an attributed `verified` action naming the same
  scenario/runtime-risk sets, with `no_known_security_defects=true` and nonempty
  `core_evidence`. Its actor differs from the accepting owner. Core evidence uses
  the evidence-item shape above and includes scoped native **and** offline passed
  results. Other statuses are `pending`, `rejected`, `revoked`.

Actions use existing attribution, UTC recording time, rationale and immutable
hash-pinned references. Pending is exactly `{"status":"pending"}`. Expiry follows
both decisions; neither may be future-dated. Acceptance, independent verification,
matching acknowledgment and current expiry are required at every assessment,
including preflight. Reviewers must verify retained evidence substance; tools
cannot authenticate actors or detect dishonest classifications merely from JSON.

The inspected ZIP identity, source/hash and lane scope must match. Affected lanes
retain `runtime_accepted=false`, attributed `runtime_test.status=deferred` and
nonempty `outstanding_tests` containing exactly their scenario IDs. Unaffected
lanes require actual passed acceptance. All lanes retain static acceptance and
scoped runtime evidence. Scenario risk IDs equal the complete unresolved runtime
set. Keep every runtime finding; no pending/failed lane, unlisted test or unrelated
risk becomes eligible through this exception.

Both consumers independently load the retention ledger as release history.
Per-add-on entries retain immutable append chronology: the first identifies its
initial released version/hash. With no entries the candidate may be initial;
otherwise only that exact first artifact can use this route, including retained
history after later versions. A later version cannot borrow the exception.
Operators verify history completeness and chronology; never reorder/drop entries
to manufacture eligibility. Direct assessment without history cannot activate
the exception. Existing retention/hash and empty-lane guards remain unchanged.

Plans/audits retain false runtime acceptance, deferred tests, exact observations,
supplemental outcomes and all unresolved findings. They separately derive
`runtime_exception_active` and `runtime_admission=owner_accepted_runtime_limitations`.
Generated public notices list every scenario and scoped evidence outcome without
private evidence paths. The auditor independently reconstructs the complete page;
free-form disclosure or a forged plan cannot hide a limitation.

Final approval is separate. `release_approved=true` requires an attributed
`release_decision.status=approved`, `role=owner`, the same accepting owner, pinned
evidence and `runtime_exception_sha256`. This is SHA-256 of the complete exception
as UTF-8 JSON with sorted keys, compact separators (`,`, `:`) and
`ensure_ascii=true`. Final time cannot precede either decision or be future-dated.
Any exception edit invalidates this binding. Missing final approval still blocks
production even when package-distribution eligibility is true. Offline plans
always keep operator publication authority false.

Content licensing/attribution, notices, archive safety, integrity, provenance,
dependencies, independent audit and security/access controls remain nonwaivable.
Known security or failed-functionality defects cannot be disguised as unobserved
tests; independent verification and retained adverse findings are mandatory.
Substantive rights defects cannot become provider terms or runtime limitations.
This route grants no general waiver or Tastemade approval. Existing audio
acceptance supplies no other-scenario acceptance or final authorization. Use a
reviewed hash-bound successor, never an automatic/live approval migration. Upgrade
all consumers together and regenerate complete toolchain/schema pins.

## Schema 4: opt-in initial-release skin alpha

`schema_version=4`, `approval_policy="initial-release-skin-alpha-v1"` is a separate
skin-only route. It does not use or relax the provider-specific v3 policies,
and requires no invented provider-service finding. Legacy, strict-v2 and v3
semantics remain unchanged. New skin fields and final-decision digests reject
in earlier versions. Builders and auditors must pass the actual inspected
manifest as `package_manifest` when calling `assess`; an ID prefix alone is not
skin compatibility evidence.

This route is deliberately limited to an inspected `xbmc.gui.skin` add-on with
no other runtime extension, `xbmc.gui` 5.17.0 and **Omega only**. First-release
eligibility is checked against retained history: either no prior skin artifact,
or the exact immutable version/hash of its first release. An empty intake lane
list is retained history only, using the recorded Omega compatibility scope;
it cannot admit a new artifact. Source, archive, material rights, dependency,
retention and publication controls remain in force.

The closed `skin_alpha_evidence` object has exactly:

- `scope="initial_release_skin_alpha_coverage_only"`, `addon_id`, `addon_version`,
  `package_sha256`, `source_commit`, `lanes=["omega"]`, `expires_at`;
- `owner_native_use`, `reviewed_package_delta`, `scenarios`,
  `owner_coverage_decision`, `independent_verification`.

`owner_native_use` is an attributed `status="owner_reported"`, `role="owner"`
action. In addition to the existing action fields it records `addon_id`,
`reported_version`, `kodi_major=21`, `platform`, `duration`,
`result="stable_regular_use"`, a `known_limitations` array,
`formal_scripted_acceptance=false`, `cleaned_package_native_accepted=false`,
`identity_disposition` (`verified` or `unverified`), `installed_package_sha256`
and `identity_limitation`. Unverified installed bytes require a null installed
package digest and an explicit limitation; a verified claim requires the exact
candidate digest and corresponding pinned inspection evidence. Nonempty scope
and source references remain required. General owner use is genuine scoped
native-use evidence; it never supplies a PASS for formal scenarios or establishes
that cleaned distribution assets were installed. Production OS/patch/identity
may remain unknown and must be described accurately. No fresh native campaign
is a prerequisite of this policy, and this policy authorizes no Kodi action.

`reviewed_package_delta` is pending or an attributed independent `verified`,
`rejected`, `revoked` action with `scope`, `source_provenance_verified=true`,
`no_known_security_defects=true`, `no_known_functionality_failures=true`, and
nonempty pinned `static_package_evidence`. Its scope must cover the frozen source,
cleaned archive, removed/replaced file references and provenance limitations.
A successful static comparison supplies no missing native rendering observation.
The material `rights_review` remains a genuine independent v2-style decision;
rights stay pending until reviewed and cannot be replaced by acknowledgment.
Technical source/release review remains separately attributable and independent.

Each named scenario uses the existing `id`, `lane`, `risk_id`, `kind`,
`observation`, `description`, `supporting_evidence` structure. Permitted pairs:
`unobserved_functionality/not_observed`, `environment_limitation/unavailable`,
`cosmetic_layout_limitation/owner_reported_minor_layout`. The cosmetic class
retains the owner's actual minor-layout report rather than mislabeling it as
unobserved. It cannot excuse a known broken function. Supporting evidence has
`method`, `status`, `scope`, `evidence`; only offline `passed/not_observed`,
environment `unavailable`, and owner-reported `not_observed/reported_minor_layout`
are accepted. No native scenario PASS is manufactured. Unavailable environment
and cosmetic scenarios need matching scoped support. Every runtime risk and
outstanding scenario remains listed; reported minor-layout limitations require
a cosmetic scenario. Known failed functionality/security and rights defects are
not admissible through this route.

Both the attributed `owner_coverage_decision` (`accepted`, `declined`, `revoked`,
or pending) and `independent_verification` (`verified`, `rejected`, `revoked`, or
pending) name exact `scenario_ids` and runtime `risk_ids`. The coverage owner
matches the native-use reporter and all-risk acknowledgment owner, explicitly
sets `acknowledges_package_delta=true`, and records
`accepts_unverified_installed_identity` exactly when identity is unverified.
Independent verification records `no_known_security_defects=true`,
`no_known_functionality_failures=true`, `owner_report_scope_verified=true`.
Reviewers must substantively inspect those statements and evidence; JSON
validation cannot authenticate an actor or establish legal rights. Reviewers of
rights, technical evidence, package delta and coverage differ from the owner.
All nested evidence lists are hash-pinned; consumers additionally read and hash
retained evidence bytes. No role can self-issue an owner acceptance.

The expiry must be a real UTC-second timestamp, later than evidence/decisions,
and within **90 days** of the owner-use report. Decisions cannot be future-dated;
coverage acceptance and independent verification cannot predate the use report.
Current expiry, initial history, genuine rights/technical approval, verified
delta, independent verification, accepted owner coverage and exact all-risk
acknowledgment are all necessary for policy activation. Otherwise the candidate
remains blocked. Pending means exactly `{"status":"pending"}` and invents no
action. Explicit rejection/revocation never becomes approval.

Omega retains `static_accepted=true`, `runtime_accepted=false`, an attributable
`runtime_test.status="deferred"` and the exact scenario IDs in
`outstanding_tests`. The assessment reports `skin_alpha_policy_active`,
`skin_alpha_admission="owner_reported_use_with_reviewed_distribution_delta"`
when active, `native_evidence_grade="owner_reported_general_use"`, false cleaned
package native acceptance, complete evidence, its SHA-256 and all findings.
Only the specified runtime coverage blockers are conditionally admitted. The
report's `package_distribution_eligible` can become true while the separate
package `release_approved` remains false; this never grants publication authority.

Final package admission requires a separate attributable owner
`release_decision.status="approved"` with `skin_alpha_evidence_sha256` equal to
SHA-256 of the complete evidence object (UTF-8 sorted-key compact JSON,
`ensure_ascii=true`). It cannot predate any evidence/decision or be future-dated.
An evidence, source, ZIP, scenario, identity or owner-decision change invalidates
that binding. Policy implementation approval is not package acceptance.
Public notices disclose the owner-reported scope, unknown installed identity,
reviewed cleanup delta and every outstanding scenario without exporting private
evidence paths. The independent auditor reconstructs these notices and admission
from original pinned inputs. Final publication approval remains a later decision
binding the complete production-site digest and destination.


## Schema 5: exact original-assets Aura owner policy

The owner explicitly approved policy decision
`fa0a5e73758fff3cc3d092683a34a82f103a2f66465b6f59afa58da8a27ac40f`.
Its [frozen request](../policies/aura-original-assets-2.1.0.json) and
[recorded owner approval](../policies/aura-original-assets-owner-approval.json)
are pinned by the producer and independent auditor. That approval covers
implementation and independent qualification only, not package admission or
publication. See [the complete bounded procedure](AURA-ORIGINAL-ASSETS-POLICY.md).

Opt in with `schema_version=5`, `approval_policy=aura-original-assets-alpha-v1`
and the closed `original_assets_admission` object. The only allowed artifact is
`skin.aura` 2.1.0, source `88564fd2883d2d286bdf0e887dc0bee634fd8c4e`,
ZIP `7309fc3f60429e4ba638d36046565ae48fa2b75f56f653df5200a960aa3ce9c0`,
1,806 runtime files, Omega only. Actual distribution configuration must match
`kcook98765/kcook-lab-repo`, immutable ID `1428864210`, its existing Pages URL
and `repository.ai.kodi`. The policy expires at `2026-12-15T02:11:01Z`; it
cannot extend official dependency metadata or coverage evidence expiry.
Initial-release and exact retained-artifact history checks remain mandatory.

This is an explicit exception to this repository's affirmative material-rights
admission requirement for that artifact. `rights_approved=false` and
`rights_review={"status":"pending"}` are mandatory. All five complete original
rights-risk objects remain unresolved and unchanged, including known adverse
font terms. No rights are verified by this route. The independent material
review verifies the retained findings and policy implementation only;
`rights_verified=false`, `permissions_granted=false`, independent attribution,
pinned evidence and current dates are required. Other unresolved risks remain
blockers. The provider exception is not involved.

The existing skin-alpha coverage structure and safeguards are reused, preserving
owner-reported general use, unknown installed identity, false native acceptance,
deferred formal tests and every scenario. Only schema 5 substitutes validated
policy/findings actions for the rights prerequisite and rights-action chronology.
Schema 4 still requires verified rights. Security, provenance, integrity,
archive safety, dependencies, attribution/notices, retention, actual static
evidence, independent review and final authorization are unchanged.

Five original 1366x768 screenshots remain a disclosed, independently accepted
unofficial technical limitation. Official checker FAIL (five errors and three
warnings) and Toolkit overall FAIL remain explicit. Their fixed evidence hashes
and separate independent technical disposition are retained. No test becomes
PASS and no asset is changed.

Public notices expose the unresolved rights findings, actual technical failures
and alpha coverage limits without private evidence paths. They state that this
policy changes admission only, grants no third-party rights and overrides no
license. The auditor independently reconstructs those notices.

Separate owner package admission must bind both complete objects using
`skin_alpha_evidence_sha256` and `original_assets_admission_sha256`, with all
owner coverage/risk acknowledgments and independent decisions actually recorded.
Policy approval cannot supply those actions. The request/receipt and all
consumer/schema/policy files are included in toolchain pins for actual selected
schema-5 inputs. Legacy fixed-tool candidates do not load this policy module or
require its files; their permissions and copier stay unchanged. Final publication
remains a later authorization against the complete qualified production-site
digest and exact source/Release/Pages actions.

## Incremental ALPHA successor admission

Select `approval_policy="incremental-alpha-successor-v1"` explicitly in a
new schema-2 or schema-3 record. Use the schema-2 verified package-rights
path when applicable or the existing schema-3 unofficial integration gates
for provider terms and unverified provider authorization. The runtime
coverage policy changes neither of those rights paths. Existing policy
selectors and historical records retain their meaning.

- Admit a numerically newer ALPHA from the same add-on and source repository,
  with the original lane scope or a subset. Both manifests identify the
  add-on as ALPHA in human-facing metadata. The previous release must be the
  immediate predecessor in the immutable per-add-on ledger. The private
  intake holds its exact ZIP and original review record. If the predecessor
  leaves the catalog, use a separate record with only the selected lanes
  changed and retain the original review unchanged.
- Set `incremental_alpha.predecessor` to the old version, ZIP digest, source
  commit and hash-pinned original review. Sort `changed_files` by relative
  member path and include every added, removed or modified ZIP member.
  Independently review the source delta, the actual before/after packages,
  the effect of shared code/dependency changes, and continued distribution
  and service-use eligibility. The `independent_review` verifies those
  findings and the extent of the retained evidence. The operator verifies the
  substance of the evidence, release history and the identities of actors.
- Record fresh native coverage of changed functionality and affected
  regressions in `qualification`, for every selected lane. Previously
  reviewed evidence can supplement the exact-successor evidence with
  `kind="reused"`, named unchanged ZIP members and the same lane's evidence
  references. Independent review confirms that the described environment,
  dependencies and behavior still make the earlier evidence applicable.
  A matching file hash by itself establishes no runtime outcome.
- Keep outstanding scenario IDs, original descriptions and unresolved risks.
  Each `deferred` entry identifies a lane, scenario, runtime risk and
  whether the scenario was unobserved or unavailable. Update
  the original ID's disposition through `resolved` only with exact successor
  native evidence for that scenario and independent confirmation of its full
  scope. Retain predecessor receipts and pending subcases. Runtime acceptance
  stays false in any lane with outstanding tests.
- Put observed compatibility limitations and failed behavior under
  `observed`. A recorded `failed` result blocks admission. An independently
  confirmed optional compatibility limitation can remain visible with its
  evidence and release-impact rationale. Required broken behavior, material
  rights, security and other blocking findings cannot enter a coverage
  exception. Always preserve the rationale and precedent for classification.
- Obtain a separate, finite owner coverage decision and any applicable
  all-risk acknowledgment. The schema-3 owner service decision must be fresh
  and the provider-authorization exception, when required, must bind the new
  ZIP, provider, ID and version. Technical, distribution and coverage
  reviewers must be independent of the accepting owner. The final owner
  package decision binds `successor_sha256`, the canonical complete review
  record except `release_approved`, `release_decision` and catalog
  `approval_lanes`. The original scope is pinned separately by
  `incremental_alpha.lanes`. Only a ledger member can be retained with no
  catalog lanes. Evidence, findings and decisions remain pinned.
- Require unexpired evidence and approvals at production preflight under the
  current production intake rules, including retained inputs. Renew by
  reviewed successor records and preserve original receipts. The plan and
  site disclose scoped outcomes, observations and deferred tests, without
  evidence paths. Final site publication remains separately authorized.

## Schema 5: Aura 2.2.0 Beta branding provenance

The selector `aura-beta-branding-2.2.0-v1` admits one exact Omega package
under the [pinned policy](../policies/aura-beta-branding-2.2.0.json) and the
[record of the owner's authorization](../policies/aura-beta-branding-owner-approval.json).
The policy binds the repository and Pages destination, add-on and numeric
version, exact source and ZIP, package size, runtime path manifest, complete
runtime member hashes and both retained branding images. The owner statement
accepts the sole `RIGHTS-BRANDING` finding about the blue vertical-light
backdrop introduced in the 2022 Matrix branding. The strict and Alpha
selectors retain their existing behavior.

The review record carries the pinned policy hash and an attributable
independent assessment under `aura_beta_admission`. The evidence verifies this
implementation and distribution scope, preserves unresolved provenance, and
records that no established prohibition was identified for the scoped layer.
Rights remain pending. The admission policy grants no third-party rights and
overrides no license terms. Additional findings, different destinations,
other packages, other lanes, expired decisions and revoked or missing review
block admission. The production index discloses the exact unresolved finding.

Technical and observed Omega acceptance are required. The package admission
decision binds the complete exception object digest in
`release_decision.aura_beta_admission_sha256`. The independent production
auditor reconstructs the decision and verifies the existing archive,
retention and dependency requirements. The plan carries false publication
authority. Source merge and release, Pages promotion and any other remote
publication still require the exact separate owner authorization.
