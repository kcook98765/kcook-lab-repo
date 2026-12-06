# Independent add-on releases (local verifier)

This is a local, additive first-release path for one ordinary add-on with only
Kodi core dependencies. An already published package is carried forward as
unchanged site bytes and manifest entries, not newly admitted, reapproved or
given a new exception. This path does not change the ordinary full production
gate. Updating an already listed add-on, changing existing notices, breaking
cross-add-on dependencies, modifying the installer, or retiring a listing
still needs the corresponding release process.

## Required independent inputs

- Verify the GitHub repository identity and the currently deployed Pages
  parent. Export its full file inventory and bytes. Freeze canonical JSON
  (`sort_keys=True`, ASCII escapes, compact separators) with `pages_parent`,
  `site_files` (relative path → SHA-256), and `withdrawn_paths` (sorted).
  Pin that receipt hash externally. A local draft does not establish live state.
- Reconcile all active withdrawal or takedown decisions into the authoritative
  list of affected paths, including public ZIPs/sidecars and artwork where
  applicable. If the baseline still serves a withdrawn path, stop and run the
  dedicated correction. This verifier cannot decide whether continued serving
  remains permitted. Explicit revocation or takedown overrides carry-forward.
- Verify the canonical retention ledger and bind its hash, the new ZIP,
  source commit, ordinary strict-v2 review record and its canonical JSON hash.
  The owner is the only required release approver and may record the rights
  and technical findings in the owner role. A separate reviewer is optional;
  do not label an owner’s own review as independent. Rights, technical, native,
  and owner decision evidence must reference in-scope immutable files as
  `path sha256:<digest>`. Authenticate the owner’s decision and verify the
  underlying evidence independently; filenames and hashes alone are not
  authority. Owner approval does not override unresolved rights or failed tests.
- Build and inspect the candidate with only the new files, selected catalog and
  checksum, and one new index card. Verify the full prepared tree:

```sh
python3 -B scripts/independent_release.py \
  --baseline deployed-site --freeze baseline.json --freeze-sha256 "$BASELINE_SHA256" \
  --pages-parent "$OBSERVED_DEPLOYED_PARENT" --withdrawals withdrawals.json \
  --ledger releases/manifest.json --ledger-sha256 "$LEDGER_SHA256" \
  --package new-addon.zip --review review.json --review-sha256 "$REVIEW_SHA256" \
  --evidence evidence-directory --candidate candidate-site --lane omega
```

Publishing is separate. The output always has `publication_authorized:false`.
Before activation, independently review the tool change and exact candidate,
reconfirm the current parent and withdrawals, require exact owner transport
approval, and advance Pages only from that exact parent. Verify all public
bytes and the native install before recording ledger completion. Do not use
this tool to revive old art, approve an unrelated add-on, or treat a test as a
publication grant.
