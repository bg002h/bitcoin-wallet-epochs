| fault | what it does | tests that went red |
|---|---|---|
| F01-enroll-reactivates | a repeated enrollment replaces the entry: cursor back to 0, a retired key active again | test_discovered_alias_disables_stateful_use; test_exhaustion_survives_reenrollment; test_height_controls_credit_without_creating_a_new_key |
| F02-discovery-initializes | a key enrolled from a discovered prior branch is active with cursor 0 | test_history_discovery_does_not_prove_key_ownership; test_two_restores_same_height |
| F03-retirement-not-persisted | retired() returns the entry unchanged | test_cut_refusals_and_exhaustion; test_discovered_alias_disables_stateful_use; test_exhaustion_survives_reenrollment; test_missing_evidence_cannot_trigger_fallback; test_two_children_with_one_key_disable_stateful_use |
| F04-reservations-interleave | reserve() runs without the lock | test_overlapping_requests_wait_for_the_commit (red in 60 of 60 runs) |
| F05-discovery-cursor-only | a discovered key gets cursor 0 (its binding stays retired) | test_history_discovery_does_not_prove_key_ownership; test_two_restores_same_height |
| F06-discovery-binding-active | a discovered key gets an active binding (no cursor): a later cut can start it | test_cut_requires_same_signer_and_scheme_permission |
| F07-alias-not-retired | a second origin for a key is refused but the key stays active | test_discovered_alias_disables_stateful_use; test_two_children_with_one_key_disable_stateful_use |
| F08-alias-check-dropped | a second origin for a key is accepted silently | test_discovered_alias_disables_stateful_use; test_two_children_with_one_key_disable_stateful_use |
| F09-alias-check-branch-only | two children of one branch that resolve to one key are not seen as aliases | test_two_children_with_one_key_disable_stateful_use |
| F10-second-record-accepted | a key already bound to one record is enrolled under another | test_height_controls_credit_without_creating_a_new_key |
| F11-unknown-prior-accepted | any byte string a host proposes is accepted as a prior branch | test_history_discovery_does_not_prove_key_ownership |
| F12-mode1-without-permission | a mode 1 record is enrolled without the scheme permission | test_cut_requires_same_signer_and_scheme_permission |
| F13-child-not-validated | enroll() accepts any child value | test_malformed_setup_and_enrollment |
| F14-mode1-no-initial-bound | a fresh mode 1 key is enrolled without a protected bound | test_cut_refusals_and_exhaustion; test_cut_requires_same_signer_and_scheme_permission |
| F15-fresh-enrolled-retired | (over-closed) a fresh key is enrolled without a cursor | test_cut_refusals_and_exhaustion; test_cut_requires_same_signer_and_scheme_permission; test_exhaustion_survives_reenrollment; test_height_controls_credit_without_creating_a_new_key; test_interrupted_batch_and_stateless_exception; test_malformed_setup_and_enrollment; test_overlapping_requests_wait_for_the_commit; test_simultaneous_requests_see_distinct_reservations; test_two_children_with_one_key_disable_stateful_use; test_two_restores_same_height; test_unseen_repeated_draw_is_outside_the_guarantee |
| F16-known-collision-accepted | a drawn branch equal to a known prior branch is accepted | test_setup_refuses_known_collision_or_exposure |
| F17-exposure-truthy-only | setup refuses only possibly_exposed=True (None and 0 pass) | test_setup_refuses_known_collision_or_exposure |
| F18-branch-one-byte | the fresh branch is drawn with 8 bits | test_setup_draws_its_own_wide_label |
| F19-branch-constant | the fresh branch is a constant: every setup selects the same keys | test_setup_draws_its_own_wide_label; test_setup_refuses_known_collision_or_exposure; test_two_restores_same_height |
| F20-branch-from-count | the fresh branch is a counter (number of known prior branches), no randomness | test_setup_draws_its_own_wide_label; test_setup_refuses_known_collision_or_exposure; test_two_restores_same_height |
| F21-network-not-validated | setup accepts a missing network context | test_malformed_setup_and_enrollment |
| F22-prior-not-validated | setup accepts prior branches that are not byte strings | test_malformed_setup_and_enrollment |
| F23-scan-omits-prior | branches_to_scan returns only the new branch | test_two_restores_same_height |
| F24-retired-keeps-cursor | retired() clears the active flag but keeps the cursor | test_discovered_alias_disables_stateful_use; test_exhaustion_survives_reenrollment; test_missing_evidence_cannot_trigger_fallback; test_two_children_with_one_key_disable_stateful_use |
| F25-retired-keeps-active | retired() drops the cursor but keeps the binding active | test_cut_refusals_and_exhaustion; test_exhaustion_survives_reenrollment |
| F26-exhaustion-not-retired | the last slot does not retire the key | test_exhaustion_survives_reenrollment |
| F27-reserve-not-committed | reserve() returns a batch without storing the successor | test_cut_refusals_and_exhaustion; test_cut_requires_same_signer_and_scheme_permission; test_exhaustion_survives_reenrollment; test_height_controls_credit_without_creating_a_new_key; test_interrupted_batch_and_stateless_exception; test_overlapping_requests_wait_for_the_commit; test_simultaneous_requests_see_distinct_reservations; test_two_restores_same_height |
| F28-disabled-restarts-at-zero | a key without a cursor is reserved from 0 again | test_discovered_alias_disables_stateful_use; test_exhaustion_survives_reenrollment; test_history_discovery_does_not_prove_key_ownership; test_missing_evidence_cannot_trigger_fallback; test_two_children_with_one_key_disable_stateful_use; test_two_restores_same_height |
| F29-bound-not-stored | reserve() stores the successor but not the raised protected bound | test_cut_refusals_and_exhaustion; test_cut_requires_same_signer_and_scheme_permission |
| F30-returns-stale-binding | reserve() returns the binding from before a retirement | test_exhaustion_survives_reenrollment |
| F31-no-lock-anywhere | no method takes the lock | test_overlapping_requests_wait_for_the_commit (red in 60 of 60 runs) |
| F32-stateless-no-exception | a stateless request under a live cursor needs no separate owner approval | test_interrupted_batch_and_stateless_exception |
| F33-stateless-no-scheme | a stateless request passes without the scheme permission | test_missing_evidence_cannot_trigger_fallback |
| F34-stateless-always-exception | (over-closed, the strict reading of the proposed third paragraph) a stateless request needs the separate approval even after the cursor is lost or the key retired | test_cut_refusals_and_exhaustion; test_exhaustion_survives_reenrollment; test_missing_evidence_cannot_trigger_fallback; test_two_restores_same_height |
| F35-payment-not-required | reserve() and check_stateless() skip the payment check | test_malformed_setup_and_enrollment; test_missing_evidence_cannot_trigger_fallback |
| F36-payment-truthy | any truthy payment_checked passes | test_malformed_setup_and_enrollment |
| F37-height-not-validated | the stateless path accepts a missing height | test_missing_evidence_cannot_trigger_fallback |
| F38-lookup-ignores-record | a request under another record finds the key | test_missing_evidence_cannot_trigger_fallback |
| F39-loss-ignored | lose_cursor() changes nothing | test_cut_refusals_and_exhaustion; test_cut_requires_same_signer_and_scheme_permission; test_missing_evidence_cannot_trigger_fallback |
| F40-loss-mode0-only-disables | a lost cursor in mode 0 drops the cursor but leaves the binding active | **none (survivor)** |
| F41-loss-mode1-retires | (over-closed) a lost cursor in mode 1 retires the key | test_cut_refusals_and_exhaustion; test_cut_requires_same_signer_and_scheme_permission |
| F42-cut-with-live-cursor | cut() is allowed while the cursor is still held | test_cut_refusals_and_exhaustion |
| F43-cut-exhausted-not-retired | a cut that lands on N raises but does not retire the key | test_cut_refusals_and_exhaustion |
| F44-cut-ignores-device-lost | cut() does not pass device_lost on | test_cut_refusals_and_exhaustion |
| F45-cut-ignores-exclusive | cut() does not pass exclusive on | test_cut_requires_same_signer_and_scheme_permission |
| F46-cut-ignores-scheme | cut() does not ask the scheme permission again | test_cut_refusals_and_exhaustion |
| F47-cut-not-stored | cut() returns the new cursor without storing it | test_cut_requires_same_signer_and_scheme_permission |
| F48-cut-restarts-at-zero | cut() stores cursor 0 | test_cut_requires_same_signer_and_scheme_permission |
