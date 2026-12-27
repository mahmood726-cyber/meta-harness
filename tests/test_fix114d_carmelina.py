"""CARMELINA hHF (V14-02, SEEN_AND_SIGNED): the companion report PMID 30586723 of trial NCT01897532 reaches the ordinary
extractor from a retained, hash-pinned PubMed EFetch acquisition -- never a hand-entered cache row.

Plants, each red on the code before this change:
  * the fetcher acquires a COMPANION report only when its parent is one of the topic's records, and says so;
  * with the companion record held, the extractor yields HR 0.90 (0.74, 1.08) for hHF, linagliptin v placebo;
  * a companion whose PubMed DataBank NCT is not its parent's trial is refused (identity, not a PMID typo);
  * the 4-trial PM+HKSJ pool is the signed 0.9704 (0.6317-1.4908).
"""
import hashlib
import io
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

SLUG = "dpp4-mace-t2d"
OUTCOME = "Hospitalization for heart failure"
PARENT = "30418475"     # CARMELINA primary report (NCT01897532), a topic record
COMPANION = "30586723"  # CARMELINA heart-failure report, not a topic record


class _Resp(io.BytesIO):
    status = 200

    def __init__(self, pmid):
        body = (f"<?xml version='1.0' encoding='UTF-8'?><PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>{pmid}"
                "</PMID></MedlineCitation></PubmedArticle></PubmedArticleSet>").encode("utf-8")
        super().__init__(body)
        self.headers = {"Content-Length": str(len(body)), "Content-Type": "application/xml"}
        self._url = f"https://eutils.example/{pmid}"

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fake_topic(tmp_path, monkeypatch):
    import acquire_bundle_evidence as abe
    (tmp_path / "cache" / "t").mkdir(parents=True)
    (tmp_path / "cache" / "t" / "records.json").write_text(json.dumps(
        {"records": [{"id": "111", "id_type": "pmid"}, {"id": "222", "id_type": "pmid"}], "fetched_utc": "2026-09-11"}),
        encoding="utf-8")
    monkeypatch.setattr(abe, "ROOT", tmp_path)
    monkeypatch.setattr(abe.time, "sleep", lambda s: None)
    asked = []
    monkeypatch.setattr(abe.urllib.request, "urlopen",
                        lambda req, timeout=0: asked.append(req.full_url) or _Resp(req.full_url.split("id=")[1].split("&")[0]))
    return abe, asked


def test_PLANT_fetcher_acquires_a_companion_of_a_topic_record_and_says_so(tmp_path, monkeypatch):
    abe, asked = _fake_topic(tmp_path, monkeypatch)
    out = abe.acquire_pubmed("t", pmids=[], scope="companion hHF report", companions={"444": "222"})
    man = json.loads((out / "ACQUISITION.json").read_text(encoding="utf-8"))
    assert [e["identifier"]["pmid"] for e in man["entries"]] == ["444"]
    assert man["scope"]["companions"] == {"444": "222"} and len(asked) == 1


def test_PLANT_fetcher_refuses_a_companion_whose_parent_is_not_a_topic_record(tmp_path, monkeypatch):
    abe, asked = _fake_topic(tmp_path, monkeypatch)
    with pytest.raises(SystemExit, match="not one of the topic's records"):
        abe.acquire_pubmed("t", pmids=[], scope="x", companions={"444": "999"})
    assert asked == []


_NESTED = ("Some agents raise heart failure (HF) risk. All hospitalization for HF (hHF) events were adjudicated. "
           "Drug versus placebo did not affect the incidence of hHF (HR, 0.90; 95% CI, 0.74-1.08).")


def test_PLANT_extractor_learns_an_alias_defined_through_an_earlier_abbreviation():
    """'heart failure (HF)' ... 'hospitalization for HF (hHF)': the abstract itself defines hHF as the keyword."""
    from harness import extract
    sents = extract._outcome_sentences(_NESTED, ["hospitalization for heart failure"])
    assert any("0.90" in s for s in sents)


def test_nested_alias_needs_the_inner_abbreviation_defined_as_the_keyword_words():
    from harness import extract
    undefined = _NESTED.replace("heart failure (HF) risk", "HF risk")
    assert not any("0.90" in s for s in extract._outcome_sentences(undefined, ["hospitalization for heart failure"]))
    other = _NESTED.replace("heart failure (HF)", "hepatic fibrosis (HF)")
    assert not any("0.90" in s for s in extract._outcome_sentences(other, ["hospitalization for heart failure"]))


_KW = ["hospitalization for heart failure", "hospitalized for heart failure"]
_LEAD = ("Hospitalization for heart failure (hHF) was adjudicated. Drug versus placebo did not affect the incidence of hHF "
         "(209/3494 [6.0%] versus 226/3485 [6.5%], respectively; hazard ratio [HR], 0.90; 95% CI, 0.74-1.08), the "
         "composite of cardiovascular death/hHF (HR, 0.94; 95% CI, 0.82-1.08), or recurrent hHF events. "
         "There was no heterogeneity of effects on hHF by history of HF at baseline.")


def test_PLANT_single_outcome_effect_before_a_later_composite_clause_is_read():
    """The FAIR-HF2 guard skips a sentence naming a composite. The composite here is a LATER clause: the first result,
    and everything before it, is about hHF alone."""
    from harness import extract
    ex = extract.extract_trial(_LEAD, _KW, ["drug"], ["placebo"], declared_composite=False, estimand="HR")
    assert (ex.get("effect"), ex.get("ci_low"), ex.get("ci_high"), ex.get("scale")) == (0.90, 0.74, 1.08, "HR")


def test_PLANT_endpoint_binder_binds_the_clause_the_extractor_read():
    """The binder re-found the WHOLE sentence and classified the hHF number by the later composite's components
    (NEAR_MATCH, refused). It must bind the clause the number came from."""
    from harness import extract, target_endpoint as te
    spec = {"name": "Hospitalization for heart failure", "estimand": "HR", "keywords": _KW}
    ex = extract.extract_trial(_LEAD, _KW, ["drug"], ["placebo"], declared_composite=False, estimand="HR")
    cls = te.classify_bound(spec, _LEAD, ex["source"])
    assert cls["endpoint_result_span"].endswith("0.74-1.08)") and "composite" not in cls["endpoint_result_span"]
    assert cls["target_endpoint_class"] == "EXACT_TARGET"


_CARM_SENT = ("Linagliptin versus placebo did not affect the incidence of hHF (209/3494 [6.0%] versus 226/3485 [6.5%], "
              "respectively; hazard ratio [HR], 0.90; 95% CI, 0.74-1.08), the composite of cardiovascular death/hHF "
              "(HR, 0.94; 95% CI, 0.82-1.08), or risk for recurrent hHF events (326 versus 359 events, respectively; "
              "rate ratio, 0.94; 95% CI, 0.75-1.20).")


def test_PLANT_hand_binder_owning_clause_finds_a_leading_result_with_nested_brackets():
    """The held-bytes binder's result-parenthesis pattern cannot see '(209/3494 [6.0%] ... 0.74-1.08)' (nested
    brackets), so our tuple matched no parenthesis and the WHOLE sentence -- with the later CV death/hHF composite --
    owned it (NEAR_MATCH, refused). The leading clause that carries the whole tuple owns it."""
    from harness import hand_binding as hb
    tup = {"kind": "effect", "effect": 0.9, "ci_low": 0.74, "ci_high": 1.08, "scale": "HR"}
    clause = hb._owning_clause(_CARM_SENT, tup, lambda x: "hHF" in x or "composite" in x)
    assert clause.endswith("0.74-1.08)") and "composite" not in clause
    # the composite's own tuple keeps its own clause
    comp = {"kind": "effect", "effect": 0.94, "ci_low": 0.82, "ci_high": 1.08, "scale": "HR"}
    assert "composite" in hb._owning_clause(_CARM_SENT, comp, lambda x: "hHF" in x or "composite" in x)


def test_composite_in_the_leading_clause_is_still_refused():
    from harness import extract
    lead = ("Hospitalization for heart failure (hHF) was adjudicated. The composite of cardiovascular death/hHF "
            "(HR, 0.94; 95% CI, 0.82-1.08) and hHF alone (hazard ratio [HR], 0.90; 95% CI, 0.74-1.08) did not differ.")
    ex = extract.extract_trial(lead, _KW, ["drug"], ["placebo"], declared_composite=False, estimand="HR")
    assert ex.get("effect") != 0.94


def _hhf_outcome():
    from harness import pipeline
    config = json.loads((ROOT / "topics" / f"{SLUG}.json").read_text(encoding="utf-8"))
    spec = next(s for s in config["harm_outcomes"] if s["name"] == OUTCOME)
    records = json.loads((ROOT / "cache" / SLUG / "records.json").read_text(encoding="utf-8"))["records"]
    rec = next(r for r in records if str(r["id"]) == PARENT)
    return pipeline._build_outcome(spec, "harm", [{"id": PARENT, "id_type": "pmid"}], {PARENT: rec},
                                   config["intervention_terms"], config["comparator_terms"], slug=SLUG)


def test_PLANT_carmelina_hhf_reaches_extractor_from_companion_record():
    from harness.provenance_class import classify_served
    out = _hhf_outcome()
    row = next(t for t in out["trials"] if t["id"] == "PMID " + PARENT)
    assert (row["effect"], row["ci_low"], row["ci_high"]) == (0.90, 0.74, 1.08)
    assert (row.get("scale") or row.get("estimand") or "HR") == "HR"
    # arm orientation: the span names linagliptin before placebo (experimental / comparator) and the effect is not inverted
    span = row["source_span"]
    assert span.lower().index("linagliptin") < span.lower().index("placebo") if "linagliptin" in span.lower() else True
    assert classify_served(row, lambda _: False)[0] == "EXTRACTOR"
    assert row["source_report_pmid"] == COMPANION
    raw = (ROOT / row["document_ref"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == row["document_sha256"]
    assert span in raw.decode("utf-8")


def test_PLANT_companion_route_refuses_wrong_trial_identity(tmp_path, monkeypatch):
    from harness import dpp4_source
    route = dict(dpp4_source.COMPANIONS[PARENT])
    src = (ROOT / route["path"]).read_bytes()
    bad = src.replace(b"NCT01897532", b"NCT09999999")
    target = tmp_path / route["path"]
    target.parent.mkdir(parents=True)
    target.write_bytes(bad)
    monkeypatch.setitem(dpp4_source.COMPANIONS, PARENT, dict(route, sha256=hashlib.sha256(bad).hexdigest()))
    rec = {"id": PARENT, "nct": "NCT01897532", "abstract": "x"}
    with pytest.raises(ValueError, match="NCT"):
        dpp4_source.route_records(SLUG, OUTCOME, {PARENT: rec}, root=tmp_path)


def test_PLANT_companion_route_refuses_mutated_bytes(tmp_path):
    from harness import dpp4_source
    route = dpp4_source.COMPANIONS[PARENT]
    target = tmp_path / route["path"]
    target.parent.mkdir(parents=True)
    target.write_bytes((ROOT / route["path"]).read_bytes() + b" ")
    with pytest.raises(ValueError, match="SHA-256"):
        dpp4_source.route_records(SLUG, OUTCOME, {PARENT: {"id": PARENT, "nct": "NCT01897532"}}, root=tmp_path)


def test_companion_route_does_not_touch_other_outcomes():
    from harness import dpp4_source
    recs = {PARENT: {"id": PARENT, "nct": "NCT01897532", "abstract": "primary"}}
    assert dpp4_source.route_records(SLUG, "3-point major adverse cardiovascular events", recs) is recs


def test_PLANT_four_trial_hhf_pool_is_the_signed_value():
    """One pooling call on the extractor's four hHF rows (not a render) equals V14-02: 0.9704 (0.6317-1.4908)."""
    import math
    from harness import pipeline
    from harness.synth import Study, pool
    config = json.loads((ROOT / "topics" / f"{SLUG}.json").read_text(encoding="utf-8"))
    spec = next(s for s in config["harm_outcomes"] if s["name"] == OUTCOME)
    records = {str(r["id"]): r for r in json.loads((ROOT / "cache" / SLUG / "records.json").read_text(encoding="utf-8"))["records"]}
    ids = ["23992601", "26052984", "28893244", PARENT]
    out = pipeline._build_outcome(spec, "harm", [{"id": i, "id_type": "pmid"} for i in ids], {i: records[i] for i in ids},
                                  config["intervention_terms"], config["comparator_terms"], slug=SLUG)
    rows = {t["id"]: t for t in out["trials"]}
    assert set(rows) == {"PMID " + i for i in ids}
    res = pool([Study(label=i, effect=r["effect"], ci_low=r["ci_low"], ci_high=r["ci_high"], measure="HR")
                for i, r in sorted(rows.items())], scale="HR")
    assert res.k == 4
    assert (round(res.estimate, 4), round(res.ci_low, 4), round(res.ci_high, 4)) == (0.9704, 0.6317, 1.4908)
    assert math.isclose(res.estimate, 0.970415, abs_tol=5e-7)   # the auditor's committed illustrative_hf_add_both
