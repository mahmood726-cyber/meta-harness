"""Topic/outcome-local routing of retained PubMed bytes to the normal extractor.

The coverage registry (or, for a companion report that is not a topic record, the hash pinned below) pins the
acquisition; no effect values are stored here.

Two routes, both for the hHF outcome only:
  * 28893244 (omarigliptin): the cached abstract is abridged; the complete retained abstract is read instead.
  * 30418475 (CARMELINA primary report): its abstract does not report hHF. The trial's heart-failure companion report,
    PubMed 30586723, was acquired with scripts/acquire_bundle_evidence.py --companion 30586723:30418475 (V14-02,
    SEEN_AND_SIGNED). Its abstract is handed to the same extractor under the TRIAL's record, after the bytes' SHA-256,
    returned PMID and PubMed DataBank NCT (must equal the parent record's NCT) are checked. The row names the companion
    as source_report_pmid and binds document_ref/document_sha256 to the companion's bytes.
"""
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET

from .source_coverage import coverage_for

ROOT = Path(__file__).resolve().parents[1]
SLUG = "dpp4-mace-t2d"
PMID = "28893244"
OUTCOME = "Hospitalization for heart failure"

# parent topic record -> its companion report's retained acquisition (identity + bytes pin; never a value)
COMPANIONS = {
    "30418475": {
        "pmid": "30586723",
        "nct": "NCT01897532",
        "path": "registry/source_acquisitions/dpp4-mace-t2d/pubmed_efetch_2026-10-19/30586723.xml",
        "sha256": "ab58e1842e15210ad455e1fabb15a17241865f7ff2e7b381f556b9e561328485",
    },
}


def _abstract_text(article):
    units = article.findall(".//Abstract/AbstractText")
    return " ".join((u.get("Label", "") + ": " if u.get("Label") else "")
                    + "".join(u.itertext()).strip() for u in units).strip()


def _route_complete_abstract(records, root):
    coverage = coverage_for(SLUG, PMID)
    ref = coverage.get("complete_abstract_ref")
    if not ref:
        raise ValueError("dpp4 retained abstract unavailable or SHA-256 mismatch")
    raw = (Path(root) / ref["path"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ref["sha256"]:
        raise ValueError("dpp4 retained abstract SHA-256 mismatch")
    article = ET.fromstring(raw)
    if article.findtext(".//MedlineCitation/PMID") != PMID:
        raise ValueError("dpp4 retained abstract PMID mismatch")
    text = _abstract_text(article)
    if not text:
        raise ValueError("dpp4 retained abstract empty")
    return {**records, PMID: {**records[PMID], "abstract": text, "retained_abstract_ref": ref}}


def _route_companion(records, parent, root):
    route = COMPANIONS[parent]
    raw = (Path(root) / route["path"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != route["sha256"]:
        raise ValueError(f"dpp4 companion {route['pmid']} SHA-256 mismatch")
    article = ET.fromstring(raw)
    if article.findtext(".//MedlineCitation/PMID") != route["pmid"]:
        raise ValueError(f"dpp4 companion {route['pmid']} PMID mismatch")
    ncts = sorted({(a.text or "").strip() for a in article.findall(".//DataBank/AccessionNumberList/AccessionNumber")
                   if (a.text or "").strip().upper().startswith("NCT")})
    parent_nct = str(records[parent].get("nct") or "").strip()
    if ncts != [route["nct"]] or parent_nct != route["nct"]:
        raise ValueError(f"dpp4 companion {route['pmid']} DataBank NCT {ncts} is not parent {parent}'s trial "
                         f"{parent_nct or '(none)'} / pinned {route['nct']}")
    text = _abstract_text(article)
    if not text:
        raise ValueError(f"dpp4 companion {route['pmid']} abstract empty")
    ref = {"path": route["path"], "sha256": route["sha256"]}
    return {**records, parent: {**records[parent], "abstract": text, "retained_abstract_ref": ref,
                                "source_report_pmid": route["pmid"]}}


def route_records(slug, outcome, records, root=ROOT):
    if slug != SLUG or outcome != OUTCOME:
        return records
    out = records
    if PMID in out:
        out = _route_complete_abstract(out, root)
    for parent in sorted(COMPANIONS):
        if parent in out:
            out = _route_companion(out, parent, root)
    return out
