# Round 1 fixes -- red/green evidence (tracker-shrink guard)

Command: python -m pytest tests/test_g1_tracker_guard.py -q -p no:cacheprovider --basetemp=.codex_logs/r1_tmp/<run>

RED (pre-fix guard, new plants appended): 12 failed, 10 passed (.codex_logs/round1_red.txt)
GREEN (after fixes): 22 passed (.codex_logs/round1_green.txt)

| Fix | Plant(s) | Red reason |
| --- | --- | --- |
| 1 ack bound to base_sha256 | test_r1_ack_bound_to_base_sha256_mismatch_refused, test_r1_ack_without_base_sha256_refused, test_r1_ack_not_replayable_after_base_changes | DID NOT RAISE SystemExit |
| 3 N == len(trials) | test_r1_count_must_equal_trial_rows | DID NOT RAISE SystemExit |
| 5 non-dict row | test_r1_non_dict_row_clean_refusal | raw AttributeError 'str' object has no attribute 'get' |
| 6 stale lock message | test_r1_stale_lock_names_path_and_is_kept | message was only "[Errno 17] File exists" |
| 9a newline convention | test_r1_unchanged_regeneration_byte_identical, test_r1_new_file_has_no_trailing_newline (test_r1_previous_trailing_newline_preserved = characterisation, green before and after) | extra trailing b"\n" |
| 9b comment_on *.json | test_r1_comment_on_ignores_lock_files | JSONDecodeError on .json.lock |
| 9c default=str | test_r1_writer_default_param, test_r1_sglt2_keeps_default_str | TypeError unexpected kwarg 'default'; sglt2 passed no default |
| 10 single prefix | test_r1_refusal_prefix_emitted_once | count 2 == 1 |

Existing tests changed (requirement changed, not weakened):
- test_tracker_acknowledged_drop_passes: ack now carries base_sha256 of the file on disk.
- test_tracker_count_drop_without_id_loss_refused: a count != rows is now refused as "trial rows" (still refused, lock still cleaned).
- test_tracker_same_count_lost_ids_refused: old plant (N=19 with 7 rows) is now refused by fix 3 first; replaced with a same-count one-key swap (label relabelled), still asserting lost_ids and the lost label.
- test_tracker_check_committed_drop_even_when_worktree_restored: git mock accepts raw=True (check now hashes raw main blob bytes).

docs/ratchet_acknowledgements.json: tracker_acknowledgements is [] -- no existing ack to rebind; left unchanged.
Live check: tracker_ratchet.check('.') -> True against origin/main=85be8d4 (no local main).
