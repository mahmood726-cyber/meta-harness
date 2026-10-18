"""Regression plants derived from the held tracker; no research values invented."""
import copy
import json
from pathlib import Path

import pytest
from scripts import g1_tracker as gt

SOURCE = Path(__file__).resolve().parents[1] / 'outputs/k_gap/g1/tocilizumab-covid19-mortality.json'


@pytest.fixture
def regen(tmp_path, monkeypatch):
    old = json.loads(SOURCE.read_text(encoding='utf-8'))
    out = tmp_path / 'outputs/k_gap'
    directory = out / 'g1'
    directory.mkdir(parents=True)
    path = directory / (old['slug'] + '.json')
    path.write_text(json.dumps(old), encoding='utf-8')
    (out / 'k_gap_table.json').write_text('{}', encoding='utf-8')
    monkeypatch.setattr(gt, 'ROOT', str(tmp_path))
    monkeypatch.setattr(gt, 'OUT', str(out))
    monkeypatch.setattr(gt, 'G1_DIR', str(directory))
    monkeypatch.setattr(gt, 'with_identity_chain', lambda x: x)
    def run(new):
        monkeypatch.setattr(gt, 'topic', lambda *args: new)
        gt.main([old['slug'], '--no-table'])
    return old, path, run, tmp_path


def reduced(old):
    new = copy.deepcopy(old)
    new['trials'] = new['trials'][:7]
    new['N_comparator_trials'] = len(new['trials'])
    return new


def test_tracker_19_to_7_refused_with_lost_ids(regen):
    old, path, run, _ = regen
    assert len(old['trials']) == 19
    before = path.read_bytes()
    with pytest.raises(SystemExit) as exc:
        run(reduced(old))
    assert exc.value.code != 0
    assert old['slug'] in str(exc.value)
    for trial in old['trials'][7:]:
        assert trial['label'] in str(exc.value)
    assert path.read_bytes() == before


def test_tracker_acknowledged_drop_passes(regen):
    old, path, run, root = regen
    ack = root / 'docs/ratchet_acknowledgements.json'
    ack.parent.mkdir()
    ack.write_text(json.dumps({'tracker_acknowledgements': [{
        'topic': old['slug'], 'lost_ids': sorted(t['label'] for t in old['trials'][7:]),
        'base_count': old['N_comparator_trials'], 'new_count': 7,
        'base_sha256': __import__('hashlib').sha256(path.read_bytes()).hexdigest(),
        'reason': 'Test-only acknowledgement plant', 'by': 'pytest',
        'when_utc': '2026-10-16T00:00:00Z'}]}), encoding='utf-8')
    run(reduced(old))
    assert json.loads(path.read_text(encoding='utf-8'))['N_comparator_trials'] == 7


def test_tracker_increase_passes(regen):
    old, path, run, _ = regen
    path.write_text(json.dumps(reduced(old)), encoding='utf-8')
    run(old)
    assert json.loads(path.read_text(encoding='utf-8')) == old


def test_tracker_unchanged_passes(regen):
    old, path, run, _ = regen
    run(old)
    assert json.loads(path.read_text(encoding='utf-8')) == old


def test_tracker_count_drop_without_id_loss_refused(regen):
    old, path, run, _ = regen
    new = copy.deepcopy(old)
    new['N_comparator_trials'] -= 1
    # Round 1: a count that disagrees with the trial rows is refused outright.
    with pytest.raises(SystemExit, match='trial rows'):
        run(new)
    assert not path.with_suffix('.json.lock').exists()
    run(old)


def test_tracker_same_count_lost_ids_refused(regen):
    old, _, run, _ = regen
    # Same count, one trial key swapped (N stays equal to the row count).
    new = copy.deepcopy(old)
    new['trials'][0]['label'] = new['trials'][0]['label'] + ' (swapped-key plant)'
    with pytest.raises(SystemExit, match='lost_ids=') as exc:
        run(new)
    assert old['trials'][0]['label'] in str(exc.value)


def test_tracker_stale_ack_refused(regen):
    old, _, run, root = regen
    ack = root / 'docs/ratchet_acknowledgements.json'
    ack.parent.mkdir()
    ack.write_text(json.dumps({'tracker_acknowledgements': [{
        'topic': old['slug'], 'lost_ids': [], 'base_count': 19, 'new_count': 7,
        'reason': 'wrong loss set test', 'by': 'pytest', 'when_utc': '2026-10-16T00:00:00Z'
    }]}), encoding='utf-8')
    with pytest.raises(SystemExit):
        run(reduced(old))


def test_tracker_check_committed_drop_even_when_worktree_restored(regen, monkeypatch):
    from harness import tracker_ratchet as ratchet
    from scripts import verify_all
    old, path, _, root = regen
    relative = path.relative_to(root).as_posix()
    def git(_root, *args, raw=False):
        if args[0] == 'show':
            text = json.dumps(old if args[1].startswith('base:') else reduced(old))
            return text.encode('utf-8') if raw else text
        if args[0] == 'rev-parse':
            return 'base' if args[-1].startswith('main') else 'head'
        if args[0] == 'ls-tree':
            return relative if args[-1].endswith('/g1/') else ''
        if args[0] == 'show':
            return json.dumps(old if args[1].startswith('base:') else reduced(old))
        raise AssertionError(args)
    monkeypatch.setattr(ratchet, '_git', git)
    monkeypatch.setattr(verify_all, 'ROOT', root)
    ok, reasons = ratchet.check(root)
    assert not ok
    assert any('HEAD: REFUSED' in r for r in reasons)
    assert not any('worktree: REFUSED' in r for r in reasons)
    verdict, detail = verify_all.limb_tracker_ratchet()
    assert verdict == verify_all.REFUSED
    assert old['slug'] in detail


def test_tracker_missing_main_fails_closed(tmp_path, monkeypatch):
    from harness import tracker_ratchet as ratchet
    def fail(*args):
        raise ValueError('missing main')
    monkeypatch.setattr(ratchet, '_git', fail)
    ok, reasons = ratchet.check(tmp_path)
    assert not ok
    assert reasons[0].startswith('COULD-NOT-EXECUTE')


# ---- round-1 review plants (each written red against the pre-fix guard) ----
import datetime
import hashlib


def _ack(root, old, path, **extra):
    entry = {
        'topic': old['slug'], 'lost_ids': sorted(t['label'] for t in old['trials'][7:]),
        'base_count': old['N_comparator_trials'], 'new_count': 7,
        'base_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'reason': 'Test-only acknowledgement plant', 'by': 'pytest',
        'when_utc': '2026-10-16T00:00:00Z'}
    entry.update(extra)
    ack = root / 'docs/ratchet_acknowledgements.json'
    ack.parent.mkdir(exist_ok=True)
    ack.write_text(json.dumps({'tracker_acknowledgements': [entry]}), encoding='utf-8')


def test_r1_ack_bound_to_base_sha256_mismatch_refused(regen):
    old, path, run, root = regen
    _ack(root, old, path, base_sha256='0' * 64)
    before = path.read_bytes()
    with pytest.raises(SystemExit, match='lost_ids='):
        run(reduced(old))
    assert path.read_bytes() == before


def test_r1_ack_without_base_sha256_refused(regen):
    old, path, run, root = regen
    _ack(root, old, path)
    registry = json.loads((root / 'docs/ratchet_acknowledgements.json').read_text(encoding='utf-8'))
    del registry['tracker_acknowledgements'][0]['base_sha256']
    (root / 'docs/ratchet_acknowledgements.json').write_text(json.dumps(registry), encoding='utf-8')
    with pytest.raises(SystemExit, match='lost_ids='):
        run(reduced(old))


def test_r1_ack_not_replayable_after_base_changes(regen):
    old, path, run, root = regen
    _ack(root, old, path)
    # The base the ack was granted for is replaced by different bytes with the same membership.
    path.write_text(json.dumps(old, indent=2), encoding='utf-8')
    with pytest.raises(SystemExit, match='lost_ids='):
        run(reduced(old))


def test_r1_count_must_equal_trial_rows(regen):
    old, path, run, _ = regen
    new = copy.deepcopy(old)
    new['N_comparator_trials'] = len(new['trials']) + 1
    before = path.read_bytes()
    with pytest.raises(SystemExit, match='REFUSED tracker'):
        run(new)
    assert path.read_bytes() == before


def test_r1_non_dict_row_clean_refusal(regen):
    old, path, run, _ = regen
    new = copy.deepcopy(old)
    new['trials'].append('not-a-row')
    new['N_comparator_trials'] = len(new['trials'])
    with pytest.raises(SystemExit, match=r'^REFUSED tracker ' + old['slug']):
        run(new)
    assert not path.with_suffix('.json.lock').exists()


def test_r1_stale_lock_names_path_and_is_kept(regen):
    old, path, run, _ = regen
    lock = path.with_suffix('.json.lock')
    lock.write_text('', encoding='utf-8')
    with pytest.raises(SystemExit) as exc:
        run(old)
    msg = str(exc.value)
    assert str(lock) in msg
    assert 'stale' in msg and 'by hand' in msg
    assert lock.exists()


def test_r1_unchanged_regeneration_byte_identical(regen):
    old, path, run, _ = regen
    path.write_bytes(SOURCE.read_bytes())
    run(old)
    assert path.read_bytes() == SOURCE.read_bytes()


def test_r1_new_file_has_no_trailing_newline(regen):
    old, path, run, _ = regen
    path.unlink()
    run(old)
    assert path.read_bytes() == SOURCE.read_bytes()


def test_r1_previous_trailing_newline_preserved(regen):
    old, path, run, _ = regen
    path.write_bytes(SOURCE.read_bytes() + b'\n')
    run(old)
    assert path.read_bytes() == SOURCE.read_bytes() + b'\n'


def test_r1_refusal_prefix_emitted_once(regen):
    old, _, run, _ = regen
    with pytest.raises(SystemExit) as exc:
        run(reduced(old))
    assert str(exc.value).count('REFUSED tracker') == 1


def test_r1_writer_default_param(regen):
    old, path, run, root = regen
    from harness import tracker_ratchet as ratchet
    new = copy.deepcopy(old)
    new['retrieved'] = datetime.date(2026, 10, 16)
    ratchet.write_tracker(path, new, root, default=str)
    assert json.loads(path.read_text(encoding='utf-8'))['retrieved'] == '2026-10-16'


def test_r1_sglt2_keeps_default_str(monkeypatch):
    from scripts import g1_sglt2_tracker as s
    seen = {}
    monkeypatch.setattr(s, 'build', lambda: {'k_matched': 0, 'N_eligible': 0, 'N_comparator_trials': 0,
                                             'named_differences': [], 'open_gaps': [], 'per_trial_agreement': {}})
    monkeypatch.setattr(s.gt, 'write_tracker', lambda p, o, **kw: seen.update(kw))
    try:
        s.main()
    except Exception:
        pass
    assert seen.get('default') is str


def test_r1_comment_on_ignores_lock_files(tmp_path, monkeypatch):
    from scripts import g1_comment_on as co
    g1 = tmp_path / 'outputs/k_gap/g1'
    g1.mkdir(parents=True)
    (tmp_path / 'outputs/k_gap/member_records.json').write_text('{}', encoding='utf-8')
    (g1 / 'a.json').write_text(json.dumps({'trials': []}), encoding='utf-8')
    (g1 / 'a.json.lock').write_text('', encoding='utf-8')
    monkeypatch.setattr(co, 'ROOT', str(tmp_path))
    assert co.cited_comment_pmids() == []
