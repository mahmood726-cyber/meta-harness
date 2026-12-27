"""Conservative, deterministic outcome extractor over committed abstract text.

Fails CLOSED: if a number is not corroborated it is declared absent, never guessed.
  * arm-level counts: "N (P%) of M ... <intervention> ... N2 (P2%) of M2 ... <comparator>"
    accepted only when P ~= N/M (within 1.5 percentage points) for BOTH arms, and the
    number is not immediately negated ("not"/"non"/"never").
  * effect+CI fallback: "RR/OR/HR [reduction] X (95% CI L-U)"; a stated relative-risk
    *reduction* is converted RRR -> RR = 1-X, CI flipped.
No hand-typed numbers: everything comes from the cached source text.
"""
from __future__ import annotations
import itertools
import re

from harness.extract_values import (ArmCounts, ArmHit, ArmPercentHit, ContinuousArms, Effect,  # noqa: E402  R1 typed values
                                     MeanSDHit, RateArms, RateHit)
from harness.whole_numbers import whole_numbers  # noqa: E402  R4 refuse number fragments

from . import lexicon

NEG = ("not ", "non-", "non ", "never ", "no ")
_ARM = re.compile(r"(\d+)\s*\(\s*(\d+(?:\.\d+)?)\s*%\s*\)\s*(?:of|/)\s*(\d+)")
_ARM2 = re.compile(r"(\d+)\s*/\s*(\d+)\s*\(\s*(\d+(?:\.\d+)?)\s*%\s*[);,]")
# "N of M [patients] (P%)" — NEJM/Lancet order: count, denominator, then percentage.
# The trailing [);,] (not just ")") lets a percentage be followed by an in-paren CI or clause —
# "25 of 400 patients (6.2%; 95% CI, 3.9 to 8.6)" (NEJM style) — without breaking corroboration.
_ARM3 = re.compile(r"(\d+)\s+of\s+(\d+)\s+(?:patients?|participants?|women|men|subjects?|people)?\s*\(\s*(\d+(?:\.\d+)?)\s*%\s*[);,]")
# "N [patients] (P%)" with the denominator stated elsewhere in the sentence/abstract.
# "N [patients] (P%)" or "N [patients] [P%]" — parentheses OR square brackets.
_ARMP = re.compile(r"(\d+)\s+(?:patients?|participants?|cases?|subjects?)?\s*[\(\[]\s*(\d+(?:\.\d+)?)\s*%\s*[\)\]]")
# "P% (N/M)" — percentage FIRST, then the explicit fraction, e.g. "9% (7/78)". Unambiguous
# (explicit numerator/denominator; the % corroborates), so safe to accept like _ARM2/_ARM3.
_ARM4 = re.compile(r"(\d+(?:\.\d+)?)\s*%\s*[\(\[]\s*(\d+)\s*/\s*(\d+)\s*[\)\]]")
# RX-D1 fixed: 'patients' and 'were' may BOTH precede 'assigned' ('100 patients were randomly assigned to each');
# measured radius over every cached record x declared outcome: 0 of 10,098 extractions change (regex_layer/radius.py)
_DENOM_EACH = re.compile(r"(\d+)\s+(?:patients?\s+)?(?:were\s+)?(?:randomly\s+)?(?:assigned|allocated|randomi[sz]ed)\s+to\s+each", re.I)
# 'n' must be the word n, not the last letter of one ('P for interactio[n = 0].92' is not n = 0); radius 0 of 10,098
_NEQ = re.compile(r"(?<![A-Za-z])n\s*=\s*(\d+)", re.I)
_WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
            "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
            "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
            "nineteen": 19, "twenty": 20}


def _pairs_disagree(hits) -> bool:
    """R4 ambiguity: >2 per-arm hits where choosing a different two (the extractor takes the first two in reading
    order) would give a different value."""
    return len(hits) > 2 and len({(tuple(a[1:]), tuple(b[1:])) for a, b in itertools.combinations(hits, 2)}) > 1


def _norm(text: str) -> str:
    # Lancet et al. use a middle dot as the decimal separator (21·6%). Normalise.
    return (text or "").replace("·", ".").replace("‧", ".").replace("∙", ".")
_EFFECT = re.compile(
    # The abbreviations RR/OR/HR are matched CASE-SENSITIVELY via (?-i:...): papers always
    # capitalise them, and matching them case-insensitively let the CONJUNCTION "or" in
    # "CV death or HF hospitalisation (RR 0.83...)" be read as an odds-ratio scale label,
    # mislabelling a comparator RR as OR. The full words stay case-insensitive.
    r"(relative risk reduction|relative risk|risk ratio|incidence rate ratio|rate ratio|(?-i:\bRR\b)|odds ratio|(?-i:\bOR\b)|hazard ratio|(?-i:\bHR\b))"
    # gap label -> point: the historical <=25 non-digit chars, OR (A7 part 2, PICU 39935568) the outcome named between
    # them and closed by 'was/were/is': 'The RR ratio for AAD when using LGG was 0.59 (95% CI, 0.21-1.6)', 'the relative
    # risk of antibiotic-associated diarrhea was 0.59 (...)'. Still no digit, ';' or bracket in the gap, and the CI below
    # is still required.
    r"(?:[^0-9]{0,25}?|(?:\s+ratio)?\s+(?:for|of)\s+[^0-9;()]{1,60}?\s(?:was|were|is)\s+)"
    r"(\d+(?:\.\d+)?)[^0-9]{0,28}?(?:\d{2}\s*(?:%|percent|per cent)\s*)?(?:confidence intervals?|\bCI\b)"
    r"[^0-9]{0,10}?(\d+(?:\.\d+)?)\s*(?:to|[-–—,])\s*(\d+(?:\.\d+)?)", re.I)
_K = re.compile(r"(\d+|[A-Za-z]+)\s+(?:randomi[sz]ed\s+(?:controlled\s+)?trials|controlled\s+(?:clinical\s+)?trials|RCTs)", re.I)


def _sentences(text: str):
    # Split on sentence-ending period only. NOT on ';' — a ';' separates sub-clauses
    # (e.g. "recurrence rate ...; relative risk reduction, 0.56 [CI 0.27 to 0.73]") and
    # splitting there orphans the effect from its outcome keyword, letting a later
    # sentence's number be mis-attributed (right number, wrong endpoint).
    return re.split(r"(?<=\.)\s+(?=[A-Z(])", text or "")


# Purely GENERIC harm phrases: they name "an adverse event happened" without saying WHICH, so a
# sentence matching only these does not evidence a SPECIFIC harm outcome. A specific harm outcome
# ("gastrointestinal adverse effects", keywords [gastrointestinal, diarrh, adverse effect, adverse
# event]) must be selected on its DISCRIMINATING keyword (gastrointestinal/diarrh), never on the bare
# "adverse events occurred in N ..." sentence (that count is ANY-AE, not GI — colchicine-postop-af
# 25172965). "serious"/"severe"/"major" adverse ARE discriminating (they scope severity) so are NOT
# generic. Primary/efficacy outcomes carry no generic-harm keyword, so their selection is unchanged
# (this never touches the generic "primary outcome" anchor).
GENERIC_HARM = {"adverse event", "adverse events", "adverse effect", "adverse effects",
                "side effect", "side effects", "tolerability", "safety", "well tolerated",
                "treatment-emergent adverse event", "treatment emergent adverse event"}


_MORT_Y = re.compile(r"\bmortalit(?:y|ies)\b", re.I)
_MORT_D = re.compile(r"\bdeaths?\b", re.I)


def _mort_variants(kl):
    """Delegates to the shared lexicon (kept as a thin alias so callers/tests keep one entry point)."""
    return lexicon.mort_variants(kl)


def _kw_in_sentence(k, sl):
    # SHARED FOLD (lexicon): normalise mid-dot, case, and British<->American spelling on BOTH sides
    # before matching, so the same word is normalised identically in every consumer. This is what lets
    # a British 'hospitalisation' sentence match an American 'hospitalization' keyword (the AFFIRM-AHF
    # class). Abbreviations are NOT expanded here (that lands separately, per the ELIXA risk).
    kl = lexicon.fold(k)
    slf = lexicon.fold(sl)
    # NESTING GUARD (match time): a bare head term (mortality/death/stroke) must not bind a sentence
    # where it appears ONLY as a qualified subtype ('cardiovascular mortality', 'ischaemic stroke',
    # 'death due to bleeding') -- that is the right-number-wrong-endpoint defect. A multi-word keyword
    # carries its own scope and is unaffected.
    if lexicon.matches_only_as_subtype(kl, slf):
        return False
    if kl in slf:
        return True
    # HYPHEN/SPACE-INSENSITIVE (vocabulary blind-spot, the Fish-Oil/PISCES class): a multi-word
    # DISEASE keyword must match its hyphenated surface form ("fish oil" vs "fish-oil"). Deliberately
    # NOT applied to the GENERIC "primary outcome/endpoint" anchors: hyphen-broadening the anchor
    # pooled ELIXA's FOUR-point primary composite into a three-point MACE topic (its HR sentence names
    # no components, so the composite guard cannot catch it) -- the anchor must stay exact.
    if (" " in kl or "-" in kl) and kl not in GENERIC_ANCHORS:
        kh = kl.replace("-", " ")
        if " " in kh and kh in slf.replace("-", " "):
            return True
    if " " in kl:
        return any(v in slf for v in lexicon.mort_variants(kl))
    # ABBREVIATION expansion (curated) is HELD OUT of the extraction matcher: its own corpus-wide
    # before/after moved colchicine-postop-af 0.67->0.77 because 'af' whole-token re-selected a
    # different sentence and END-AF (27502857) mis-bound its 63-patient TOTAL as an arm count -- the
    # ELIXA over-broadening class. lexicon.abbrev_variants stays available for query-building (where a
    # broader recall net is wanted and no number is bound), but extraction must not silently rebind a
    # pooled number on an abbreviation. Re-enable here only behind a per-abbreviation before/after.
    return False


def _outcome_sentences(abstract, kws):
    # If the outcome has any keyword MORE specific than a bare generic-harm phrase, require a
    # match on one of those specific keywords; else (a genuinely generic "any adverse events"
    # outcome) fall back to matching any keyword.
    specific = [k for k in kws if k.lower() not in GENERIC_HARM]
    sel = specific if specific else kws
    # Learn only explicit definitions in THIS abstract, never curated/global aliases.
    # Check case in the original text; require exactly the keyword's content initials.
    stopwords = {"of", "for", "the", "and", "to", "in", "with", "on", "a", "an", "or", "by"}
    aliases = set()
    defs = list(re.finditer(r"\(([A-Za-z0-9-]{2,8})\)", abstract))
    # NESTED DEFINITION (CARMELINA 30586723, V14-02): 'heart failure (HF)' ... 'hospitalization for HF (hHF)'. The
    # abstract defines hHF through an abbreviation IT defined earlier. An inner abbreviation is expanded only where
    # this abstract defines it, once, as exactly the words whose initials it spells ('heart failure (HF)'); an
    # undefined or differently-defined inner abbreviation expands nothing, so the alias is not learned.
    inner = {}
    for m in defs:
        ab = m.group(1)
        lets = "".join(re.findall(r"[A-Za-z]", ab)).lower()
        if sum(c.isupper() for c in ab) < 2 or not lets or len(lets) > 6:
            continue
        words = re.findall(r"[A-Za-z]+", abstract[:m.start()])[-len(lets):]
        phrase = " ".join(words) if len(words) == len(lets) and "".join(w[0] for w in words).lower() == lets else None
        inner.setdefault(ab, set()).add(phrase and phrase.lower())
    inner = {ab: next(iter(p)) for ab, p in inner.items() if len(p) == 1 and None not in p}

    def _prefix(pos, nested):
        pre = abstract[:pos]
        if nested:
            for ab in sorted(inner, key=len, reverse=True):
                pre = re.sub(r"(?<![A-Za-z0-9])" + re.escape(ab) + r"(?![A-Za-z0-9])", inner[ab], pre)
        return lexicon.fold(pre)

    def _defines(pos, definition):
        return bool(re.search(definition, _prefix(pos, False))
                    or (inner and re.search(definition, _prefix(pos, True))))
    for k in sel:
        initials = "".join(w[0] for w in re.findall(r"[a-z]+", k.lower())
                           if w not in stopwords)
        definition = r"(?<!\w)" + re.escape(lexicon.fold(k)) + r"\s*$"
        for match in defs:
            alias = match.group(1)
            letters = "".join(re.findall(r"[A-Za-z]", alias)).lower()
            if not (sum(c.isupper() for c in alias) >= 2 and letters == initials
                    and _defines(match.start(), definition)):
                continue
            # review r2 P1-d: the same abbreviation defined for a DIFFERENT expansion makes it ambiguous
            if any(o.group(1).casefold() == alias.casefold()
                   and not _defines(o.start(), definition) for o in defs):
                continue
            aliases.add(alias)  # review r2 P1-c: kept in its defined case ('AS' is not 'as')
    return [s for s in _sentences(abstract)
            if any(_kw_in_sentence(k, s.lower()) for k in sel)
            or any(re.search(r"(?<!\w)" + re.escape(a) + r"(?!\w)", s) for a in aliases)]


def _negated(s, pos):
    pre = s[max(0, pos - 18):pos].lower()
    return any(n in pre for n in NEG)


def extract_arm_counts(sentence, interv_terms, comp_terms, denom_each=None, arm_ns=None):
    """Return (ai,n1i,ci,n2i) if two corroborated arm groups are found, else None.

    arm_ns: optional {"i": n_intervention, "c": n_comparator} per-arm sizes with ARM IDENTITY. When
    present, an inferred-denominator count is paired ONLY with its OWN arm's size (decided by whether
    the count sits nearer the intervention or the comparator term), never with the other arm's size.
    This is what makes near-equal arms safe: LoDoCo2 (2762 vs 2760) or SELECT (8803 vs 8801) can no
    longer cross, because the placebo count is only ever tested against the placebo size. A wrong
    per-arm size still just fails corroboration and the count is declared absent — never mispooled."""
    groups = []
    for m in _ARM.finditer(sentence):
        ev, pct, n = int(m.group(1)), float(m.group(2)), int(m.group(3))
        if n > 0 and abs(ev / n * 100 - pct) <= 1.5 and not _negated(sentence, m.start()):
            groups.append(ArmHit(m.start(), ev, n))
    for m in _ARM2.finditer(sentence):
        ev, n, pct = int(m.group(1)), int(m.group(2)), float(m.group(3))
        if n > 0 and abs(ev / n * 100 - pct) <= 1.5 and not _negated(sentence, m.start()):
            groups.append(ArmHit(m.start(), ev, n))
    for m in _ARM3.finditer(sentence):
        ev, n, pct = int(m.group(1)), int(m.group(2)), float(m.group(3))
        if n > 0 and ev <= n and abs(ev / n * 100 - pct) <= 1.5 and not _negated(sentence, m.start()):
            groups.append(ArmHit(m.start(), ev, n))
    for m in _ARM4.finditer(sentence):  # "P% (N/M)" percentage-first
        pct, ev, n = float(m.group(1)), int(m.group(2)), int(m.group(3))
        if n > 0 and ev <= n and abs(ev / n * 100 - pct) <= 1.5 and not _negated(sentence, m.start()):
            groups.append(ArmHit(m.start(), ev, n))
    if len(groups) < 2 and (denom_each or arm_ns):
        # "N [patients] (P%)"/"[P%]" with the denominator inferred from the abstract; accept only if a
        # candidate denominator corroborates the stated percentage for that arm. With per-arm arm_ns
        # the count is paired ONLY with its OWN arm's size (by proximity to the arm term) so near-equal
        # arms cannot cross; the flat denom_each remains a fallback ONLY when arm_ns lacks that arm.
        low_s = sentence.lower()
        cands = denom_each if isinstance(denom_each, (list, tuple, set)) else [denom_each]
        cands = [int(c) for c in cands if c]
        arm_ns = arm_ns or {}
        armp = [ArmPercentHit(m.start(), int(m.group(1)), float(m.group(2)))
                for m in _ARMP.finditer(sentence) if not _negated(sentence, m.start())]
        ipos = min((low_s.find(t.lower()) for t in interv_terms if t.lower() in low_s), default=-1)
        cpos = min((low_s.find(t.lower()) for t in comp_terms if t.lower() in low_s), default=-1)
        used_reading_order = False
        # PREFERRED: identity-safe reading-order pairing. When we have per-arm sizes for BOTH arms and
        # exactly two inferred-denominator counts, pair the first-mentioned arm's count with its OWN
        # size and the second with the other's — robust to whether the arm label precedes or follows
        # its count (Hernández: "high-flow group (13 ... vs 32 ... conventional group)"; LoDoCo2:
        # "187 ... colchicine group and 264 ... placebo group"). Each still must corroborate its %, so
        # near-equal arms (2762 vs 2760) cannot cross and a wrong size just fails (declared absent).
        if len(armp) == 2 and arm_ns.get("i") and arm_ns.get("c") and ipos >= 0 and cpos >= 0:
            first_arm = "i" if ipos <= cpos else "c"
            order = [first_arm, "c" if first_arm == "i" else "i"]
            paired = []
            for (pos, ev, pct), arm in zip(armp, order):
                d = int(arm_ns[arm])
                if d > 0 and ev <= d and abs(ev / d * 100 - pct) <= 1.0:
                    paired.append(ArmHit(pos, ev, d))
            if len(paired) == 2:
                groups.extend(paired)
                used_reading_order = True
        # FALLBACK (backward compatible): flat best-corroborating candidate per count.
        if not used_reading_order:
            for pos, ev, pct in armp:
                best = None
                for den in cands:
                    if den > 0 and ev <= den and abs(ev / den * 100 - pct) <= 1.0:
                        if best is None or abs(ev / den * 100 - pct) < abs(ev / best * 100 - pct):
                            best = den
                if len({den for den in cands if den > 0 and ev <= den and abs(ev / den * 100 - pct) <= 1.0}) > 1:
                    return None  # R4 ambiguity: several stated denominators corroborate this count; refused
                if best:
                    groups.append(ArmHit(pos, ev, best))
    # R4 ambiguity: two readings at the SAME position that disagree on (count, denominator) -> refused
    _bypos = {}
    for g in groups:
        _bypos.setdefault(g[0], set()).add((g[1], g[2]))
    if any(len(v) > 1 for v in _bypos.values()):
        return None
    # de-duplicate overlapping matches at the same position
    seen, uniq = set(), []
    for g in sorted(groups):
        if g[0] not in seen:
            seen.add(g[0]); uniq.append(g)
    groups = uniq
    if len(groups) < 2:
        return None
    groups.sort()
    low = sentence.lower()
    i_pos = min((low.find(t.lower()) for t in interv_terms if t.lower() in low), default=-1)
    c_pos = min((low.find(t.lower()) for t in comp_terms if t.lower() in low), default=-1)
    if i_pos < 0 or c_pos < 0:
        return None
    # assign the two arm-groups to intervention/comparator by reading order
    (p1, e1, n1), (p2, e2, n2) = groups[0], groups[1]
    if i_pos <= c_pos:
        return ArmCounts(e1, n1, e2, n2)
    return ArmCounts(e2, n2, e1, n1)


# A genuine person-time / recurrent INCIDENCE-rate ratio leaves a footprint in the source: an event
# COUNT that exceeds persons ("occurred 264 times"), an explicit person-time denominator ("per 100
# person-years"), a TOTAL/recurrent-events phrasing. A bare "rate ratio" WITHOUT any of these, reported
# for a FIRST event or mortality (one per person), is a first-event relative ratio, not a person-time IRR
# (audit 22 IRR-mistyping: RECOVERY "died within 28 days, age-adjusted rate ratio"; ASCEND "first serious
# vascular event, log-rank rate ratio" -- both first-event, both wrongly typed IRR, which manufactured
# omega3's estimand-incompatibility). Tight, bounded patterns only -- prose inference here previously
# over-fired, so we require an explicit recurrence/person-time token, never a bare "recurrent"/"total".
# R4 (RX-X31..X36): 'N times' as a multiplier ('1.38 times higher') or a dosing frequency ('3 times a week') is not a
# recurrence count; recurrent hospitalisations/exacerbations, 'number of recurrences', per 1000 / 10 000 person-time and
# patient-cycles are. Measured radius in extract_trial: 0 of 10,098 (outputs/regex_layer/RADIUS_fix_recurrent_persontime).
_RECURRENT_PERSONTIME = re.compile(
    r"(?<![\d.,])\d[\d,]*\s+times\b(?!\s+(?:more|less|higher|lower|greater|smaller|larger|as|stronger|weaker|a|an|per|daily|weekly|monthly|each|every)\b)"
    r"|per\s+(?:1[,\s]?000\s+|100\s+|10[,\s]?000\s+)?(?:patient|person)[-\s]?(?:years?|months?|cycles?|days?)"
    r"|\btotal\s+(?:number\s+of\s+)?[\w\s]{0,30}?(?:hospitali[sz]ation|event)s\b"
    r"|recurrent[-\s](?:events?|hospitali[sz]ations?|admissions?|exacerbations?|episodes?)\b"
    r"|\bnumber\s+of\s+(?:recurrences|exacerbations|episodes|relapses)\b",
    re.I)


def _effect_from_match(m, context=""):
    kind, pt, lo, hi = m.group(1).lower(), float(m.group(2)), float(m.group(3)), float(m.group(4))
    if not (lo < hi and lo > 0 and pt > 0):
        return None
    if "reduction" in kind:  # RRR -> RR
        if not (0 < pt < 1 and 0 < lo < 1 and 0 < hi < 1):
            return None
        return Effect("RR", round(1 - pt, 4), round(1 - hi, 4), round(1 - lo, 4))
    if "incidence rate" in kind:
        scale = "IRR"   # explicit person-time incidence-rate ratio
    elif "rate ratio" in kind:
        # person-time/recurrent IRR only with an explicit recurrence/person-time footprint; else first-event
        scale = "IRR" if _RECURRENT_PERSONTIME.search(context or "") else "RR"
    elif "odds" in kind or kind == "or":
        scale = "OR"
    elif "hazard" in kind or kind == "hr":
        scale = "HR"
    else:
        scale = "RR"
    if not (lo <= pt <= hi):
        return None
    return Effect(scale, pt, lo, hi)


# A REPORTED between-group MEAN DIFFERENCE with its CI ("difference, -10.3 percentage points [95% CI, -12.0 to -8.6]";
# "estimated treatment difference of -12.4 percentage points (95% CI, -13.4 to -11.5)"). extract_effect reads ratios only,
# so for an MD outcome the ladder fell through to reconstructing a difference from arm means -- for STEP 1 / STEP 3 that
# was CT.gov's OBSERVED means, a different quantity from the trial's primary estimated treatment difference, which is
# exactly what the comparator meta pools (found by the acq/k-gap G1 result-agreement check, 2026-09-29).
_MD_EFFECT = re.compile(
    r"\b(?:(?:mean|estimated|adjusted|treatment|between[- ]group|placebo[- ]adjusted)\s+)*difference"
    r"[^0-9+\-]{0,45}?([-+]?\d+(?:\.\d+)?)"
    r"[^0-9+\-]{0,45}?(?:95\s*%\s*)?(?:confidence intervals?|\bCI\b)[^0-9+\-]{0,15}?"
    r"([-+]?\d+(?:\.\d+)?)\s*(?:to|,|;|\s-\s)\s*([-+]?\d+(?:\.\d+)?)", re.I)


def extract_md_effect(sentence, require_unit=None):
    """(\"MD\", point, lo, hi) from a reported between-group difference with its CI, else None. Signed; U+2212 folded."""
    t = (sentence or "").replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-")
    m = _MD_EFFECT.search(t)
    if not m:
        return None
    if require_unit:
        # the UNIT is what follows the point estimate, up to the CI marker -- not the whole match, whose "95% CI"
        # contains a "%" (STEP 1's '-12.7 kg; 95% CI' passed a percent test on the whole match)
        after = t[m.end(1):m.start(2)]
        cut = re.search(r"95|\bCI\b|confidence", after, re.I)
        unit_text = after[:cut.start()] if cut else after
        if not re.search(require_unit, unit_text, re.I):
            return None                  # e.g. '-12.7 kg' when the outcome is PERCENT change (STEP 1 states both)
    pt, lo, hi = float(m.group(1)), float(m.group(2)), float(m.group(3))
    if lo > hi:
        lo, hi = hi, lo
    if not (lo <= pt <= hi) or lo == hi:
        return None
    return Effect("MD", pt, lo, hi)


def extract_effect(sentence):
    """Return (scale, point, lo, hi) from the FIRST effect+CI phrase, else None."""
    m = _EFFECT.search(sentence)
    return _effect_from_match(m, sentence) if m else None


GENERIC_ANCHORS = {"primary outcome", "primary end point", "primary endpoint",
                   "primary study outcome", "primary study end point"}

# Recognises a primary/secondary OUTCOME-DEFINITION phrase even when an adjective is inserted
# between "primary" and the outcome noun. NEJM/Lancet routinely write "the primary COMPOSITE
# outcome" / "the primary composite end point", where the literal substring "primary outcome"
# is absent (the word "composite" splits it) — so a purely literal anchor check fails to
# recognise the definition sentence and the generic anchor is never enabled (FIDELIO-DKD:
# "The primary composite outcome ... was kidney failure, ... eGFR ..., or death from renal
# causes" was declared-absent for exactly this reason). This ONLY controls whether a sentence
# is treated as an outcome-DEFINITION sentence in _effective_kws; the disease-specificity gate
# there still decides whether the primary IS ours, so a CV primary (FIGARO-DKD) is unaffected.
# PRIMARY family ONLY: the generic anchors in GENERIC_ANCHORS are all "primary" anchors, so
# only a PRIMARY-definition sentence may enable them. Matching a "secondary ... outcome"
# definition sentence here would wrongly turn on the "primary outcome" anchor and let a
# trial whose SECONDARY is ours (but whose PRIMARY is a different composite) have its primary
# grabbed — FIGARO-DKD's CV primary (458/3686) being read as the kidney topic's outcome.
_ANCHOR_RX = re.compile(  # R4 (RX-X30): the plural 'primary endpoints / outcomes' names them too
    r"\b(?:co-?primary|primary)\s+"
    r"(?:composite\s+|study\s+|efficacy\s+|main\s+|clinical\s+)*"
    r"(?:outcome|end[\s-]?point)s?\b", re.I)
# A relaxed-anchor match counts as an outcome-DEFINITION sentence only when it also carries a
# definition cue ("the primary composite outcome ... WAS ...", "... DEFINED AS ...", "a
# COMPOSITE OF ..."). This distinguishes a genuine definition from a narrative RESULT mention
# ("ticagrelor reduced the primary composite endpoint of ...") that appears in a PLATO diabetes
# SUBSTUDY (PMID 20802246), where enabling the generic anchor would let a median-split subgroup
# HR (0.80, "patients with HbA1c above the median") be selected. A literal anchor keeps its
# original behaviour (unchanged); this cue is required ONLY for the relaxed path.
_DEF_CUE = re.compile(
    r"\b(?:was|were|is|are|defined|assessed|comprised|consisted|included)\b|"
    r"\bcomposite of\b|\ba composite\b", re.I)


# Words excluded from the outcome-overlap test. Two groups:
#  - syntactic glue ("or", "for", "composite", "endpoint"...)
#  - GENERIC MEDICAL NOUNS that appear in many unrelated outcomes and therefore do NOT
#    discriminate one outcome from another: death, failure, causes, disease, mortality,
#    hospitalization... These are why plain bag-of-words is unsafe here: "death from
#    CARDIOVASCULAR causes / heart FAILURE" and "death from RENAL causes / kidney FAILURE"
#    share death/causes/failure while meaning opposite things. Only a DISCRIMINATING word
#    (cardiovascular vs renal/kidney) should count, so a trial's primary is treated as ours
#    only when a topic-specific term actually overlaps -- verified on FIGARO-DKD, whose CV
#    primary must NOT be read as the kidney-composite topic's outcome.
_KW_STOP = {"or", "and", "of", "for", "the", "to", "in", "with", "at", "a", "an", "due",
            "rate", "outcome", "endpoint", "end", "point", "composite", "least", "one",
            "study", "than", "from", "per", "first", "time", "event", "events",
            "death", "deaths", "cause", "causes", "disease", "failure", "mortality",
            "hospitalization", "hospitalisation", "hospitalized", "hospitalised",
            "patients", "risk", "treatment", "therapy", "clinical", "trial", "group",
            "groups", "placebo", "nonfatal", "fatal", "adverse", "serious", "major"}


def _content_words(phrases):
    return {w for p in phrases for w in p.lower().replace(",", " ").replace("-", " ").split()
            if len(w) > 4 and w not in _KW_STOP}


def _effective_kws(abstract, outcome_kws):
    """Generic 'primary outcome/endpoint' anchors are used ONLY when the trial's primary
    outcome IS our outcome. Linked either by (a) a full disease-keyword substring in a
    primary-definition sentence, or (b) that sentence sharing >=2 DISCRIMINATING content
    words with our outcome keywords (generic medical nouns like death/failure/causes are
    excluded via _KW_STOP). So a trial that phrases our outcome differently ('worsening
    heart failure ... or cardiovascular death' vs our 'cardiovascular death or
    hospitalisation for heart failure') still links on {worsening, heart, cardiovascular},
    while a genuinely different primary does NOT: COPPS-2's postpericardiotomy syndrome vs
    AF, and -- the case that broke plain bag-of-words -- FIGARO-DKD's CV primary (death
    from cardiovascular causes, MI, stroke, HF hosp) vs a kidney-composite topic, which
    now shares no renal/kidney term and is correctly rejected so its number is taken from
    the SECONDARY (kidney) sentence, not the CV primary. The anchor is enabled only when
    the primary IS ours; the number then comes from the 'primary outcome occurred in N of
    M' sentence, so there is no wrong-outcome selection."""
    disease = [k for k in outcome_kws if k.lower() not in GENERIC_ANCHORS]
    generic = [k for k in outcome_kws if k.lower() in GENERIC_ANCHORS]
    if not generic:
        return disease
    dwords = _content_words(disease)
    for s in _sentences(abstract):
        sl = s.lower()
        # A sentence is an outcome-DEFINITION sentence if it names a generic anchor literally
        # (original behaviour) OR matches the relaxed anchor pattern AND carries a definition
        # cue (so a narrative "reduced the primary endpoint of ..." result mention in a
        # substudy does not enable the anchor). Enabling still requires disease-keyword overlap.
        if not (any(g in sl for g in generic) or (_ANCHOR_RX.search(sl) and _DEF_CUE.search(sl))):
            continue
        if any(dk.lower() in sl for dk in disease):
            return disease + generic
        if sum(1 for w in dwords if w in sl) >= 2:
            return disease + generic
    return disease


def _rr_from_counts(ai, n1i, ci, n2i):
    if 0 in (n1i, n2i) or ci == 0:
        return None
    return (ai / n1i) / (ci / n2i)


def _or_from_counts(ai, n1i, ci, n2i):
    a, b, c, d = ai, n1i - ai, ci, n2i - ci
    if 0 in (a, b, c, d):  # Haldane-Anscombe 0.5 correction on any zero cell
        a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
    if c == 0 or b == 0:
        return None
    return (a * d) / (b * c)


def _roundtrip_ok(ai, n1i, ci, n2i, scale, point):
    """Recompute the effect from the extracted 2x2 and check it against the effect the paper
    itself reports. Refuses the class that has nearly beaten us: counts that belong to a
    DIFFERENT outcome than the reported effect (EMPEROR 361 vs a 15-event OM), a wrong-outcome
    count table, or a mis-scaled number. Same-scale (RR/OR): the crude count-derived value must
    be within a factor of 2 of the reported point (generous enough for adjusted-vs-crude, tight
    enough to catch a gross mismatch). Reported HR: crude RR is a different estimand, so only the
    DIRECTION is checked (both must sit on the same side of 1 when both are clearly off 1)."""
    if point is None or point <= 0:
        return True  # nothing to check against
    comp = _or_from_counts(ai, n1i, ci, n2i) if scale == "OR" else _rr_from_counts(ai, n1i, ci, n2i)
    if not comp or comp <= 0:
        return True
    if scale in ("RR", "OR"):
        ratio = comp / point
        return 0.5 <= ratio <= 2.0
    # HR (or other): direction-only. Both clearly protective or both clearly harmful.
    if (comp - 1) * (point - 1) < 0 and abs(comp - 1) > 0.11 and abs(point - 1) > 0.11:
        return False
    return True


SOURCE_REPORTED_AND_COUNT_DERIVED_DISAGREE = "SOURCE_REPORTED_AND_COUNT_DERIVED_DISAGREE"
# an ADJUSTED / model-based reported effect is a different estimand from the crude count-derived one (named limit:
# not compared, the historical behaviour stands). Its own name: the module-level _ADJUSTED_EFFECT below is a
# narrower, differently-used pattern (it does not match "adjusted relative risk") and would shadow this one.
# Also a model-based estimate described without the word 'adjusted' ('Logistic regression to control for other factors
# gave an odds ratio 0.25', probiotics 17604300) and a RATE ratio, which is not a risk ratio (RECOVERY's 'rate ratio
# 0.85' is an age-adjusted Cox estimate; 33933206) -- both false positives found by the sweep over the served 32.
_RT_ADJUSTED = re.compile(r"(?<!un)\badjusted\b|\ba(?:OR|RR|HR)\b|\bmultivariab|\bmultivariate\b|\bcovariate|"
                          r"\bregression\b|\bcontroll?(?:ing|ed)?\s+for\b|\brate\s+ratio\b|\bIRR\b", re.I)
# a number as printed, including one with no leading zero ('RR .50', codex a7-r3 #2)
# A number ends where no digit follows and no '.<digit>' follows: a sentence's full stop right after the value ('the RR
# was 0.84.') is not part of it -- '(?![\d.])' refused that value, so the labelled occurrence was missed and the whole
# span was read (found by the independent oracle, codex lane L2, 15 Oct).
_NUM_TOKEN = re.compile(r"(?<![\d.])(?:\d+(?:\.\d+)?|\.\d+)(?!\d|\.\d)")
# the reported value AS PRINTED after its ratio label: 'RR 0.50', 'relative risk 0.49;', 'odds ratio 0.25 (95% ...'
_RATIO_LABEL = r"\b((?-i:RR|OR|HR|IRR)|relative\s+risk|risk\s+ratio|odds\s+ratio|hazard\s+ratio|rate\s+ratio)\b"
_RATIO_VALUE = re.compile(_RATIO_LABEL + r"[^\d;().]{0,30}?(?<![\d.])(\d+(?:\.\d+)?|\.\d+)(?!\d|\.\d)", re.I)
# where the NEXT estimate begins: its label and any qualifier word before it ('..., adjusted RR 0.60', a7-r3 #1)
_NEXT_ESTIMATE = re.compile(r"(?:\b(?:un)?adjusted\s+|\bcrude\s+)?" + _RATIO_LABEL, re.I)
# a label is the reported value's own only when it names the reported SCALE (codex a7-r2 #2: 'The HR was 0.5 and the
# RR was 0.50' -- the HR's 0.5 must not set the RR's precision). A rate ratio is read as an RR by extract_effect, so
# it is that RR's label (and then a different estimand, exempt).
_LABEL_SCALE = {"rr": "RR", "relative risk": "RR", "risk ratio": "RR", "rate ratio": "RR", "irr": "RR",
                "or": "OR", "odds ratio": "OR", "hr": "HR", "hazard ratio": "HR"}


def _reported_occurrence(point, span, scale=None):
    """(printed token, its own clause) of the reported point: the occurrence printed after a label OF ITS SCALE, never
    an equal number elsewhere ('At 0.5 years ... RR 0.50': precision is the RR's two decimals; codex a7-r1 #1;
    'The HR was 0.5 and the RR was 0.50': the RR's, a7-r2 #2). The clause runs back to the previous ';' (capped at
    160 chars) and forward to the next ';' or sentence end (capped at 120): an ADJUSTED estimate printed beside an
    unadjusted one does not exempt the unadjusted one (a7-r1 #2), and a qualifier after the value ('RR 0.50 (95% CI
    0.30-0.80), adjusted for age') does exempt it (a7-r2 #1). Falls back to the first equal token and the whole span
    when no labelled occurrence is found (the conservative reading)."""
    span = span or ""
    for m in _RATIO_VALUE.finditer(span):
        lab = re.sub(r"\s+", " ", m.group(1).lower())
        if scale and _LABEL_SCALE.get(lab) not in (None, scale):
            continue
        if abs(float(m.group(2)) - point) < 1e-12:
            head = span[max(0, m.start() - 160):m.start(2)]
            tail = span[m.end(2):m.end(2) + 120]
            # forward: up to the next ';', the sentence end, or where the NEXT estimate begins (a7-r3 #1)
            ends = [c.start() for c in (re.search(r";|\.(?:\s|$)", tail), _NEXT_ESTIMATE.search(tail)) if c]
            tail = tail[:min(ends)] if ends else tail
            # back: ';' separates two estimates; '(' does not -- 'the adjusted relative risk was ... (RR = 0.29' keeps
            # its label (probiotics 7872284, the sweep after the r1 fix)
            return m.group(2), head[head.rfind(";") + 1:] + m.group(2) + tail
    for tok in _NUM_TOKEN.findall(span):
        if abs(float(tok) - point) < 1e-12:
            return tok, span
    return None, span


def _printed_decimals(point, span, scale=None):
    """Decimals of the reported point AS PRINTED ('1.00' -> 2), else of its float repr."""
    tok, _ = _reported_occurrence(point, span, scale)
    if tok is not None:
        return len(tok.split(".")[1]) if "." in tok else 0
    s = repr(float(point))
    return len(s.split(".")[1].rstrip("0")) if "." in s else 0


def reported_vs_count_derived(arms, rep, rep_span, count_span):
    """None when the source-reported effect and the effect derived from the source's own arm counts agree; else the
    typed refusal SOURCE_REPORTED_AND_COUNT_DERIVED_DISAGREE carrying BOTH values with their spans, so neither is
    pooled until a person adjudicates (A7, external audit r30-C). Agreement = the derived value rounds to the reported
    one at the reported precision (half a unit in the last printed decimal). Compared only on the same scale (RR v
    RR from counts, OR v OR); a reported HR keeps the direction-only check, and an adjusted reported effect is not
    compared (a different estimand).

    `terminal`: a ROUNDING disagreement (one outcome, two values) is terminal -- no lower rung may supply a third value
    in their place. A GROSS mismatch (factor > 2 / opposite direction: the historical round-trip refusal, unchanged
    in when it fires) means the counts likely belong to a different outcome, so a lower rung may still supply this
    outcome's own value (spironolactone 28824029: a composite's HR 0.85 bound to the death counts; the full text's
    1.77 agrees with the counts)."""
    ai, n1i, ci, n2i = arms[:4]
    scale, point = rep[0], rep[1]
    if point is None or point <= 0:
        return None
    derived = _or_from_counts(ai, n1i, ci, n2i) if scale == "OR" else _rr_from_counts(ai, n1i, ci, n2i)
    if not derived or derived <= 0:
        return None
    gross = not _roundtrip_ok(ai, n1i, ci, n2i, scale, point)
    if not gross:
        if scale not in ("RR", "OR") or _RT_ADJUSTED.search(_reported_occurrence(point, rep_span, scale)[1]):
            return None
        tol = 0.5 * 10 ** (-_printed_decimals(point, rep_span, scale)) + 1e-9
        if abs(derived - point) <= tol:
            return None
    dscale = scale if scale in ("RR", "OR") else "RR"
    why = ("counts likely belong to a different outcome (factor > 2 or opposite direction)" if gross else
           "beyond the reported value's rounding")
    return {"absent": True, "state": SOURCE_REPORTED_AND_COUNT_DERIVED_DISAGREE, "gross": gross, "terminal": not gross,
            "reported": {"scale": scale, "effect": point, "ci_low": rep[2], "ci_high": rep[3],
                         "span": (rep_span or "")[:300]},
            "count_derived": {"ai": ai, "n1i": n1i, "ci": ci, "n2i": n2i, "scale": dscale,
                              "effect": derived, "span": (count_span or "")[:300]},
            "reason": (f"{SOURCE_REPORTED_AND_COUNT_DERIVED_DISAGREE}: the source reports {scale} {point} but its own "
                       f"arm counts {ai}/{n1i} v {ci}/{n2i} give {dscale} {round(derived, 4)} -- {why}; neither value "
                       f"is pooled until adjudicated")}


_FACTORIAL = re.compile(r"\bfactorial\b|\b2\s*[x×]\s*2\b|\btwo[- ]by[- ]two\b|\bpartial factorial\b", re.I)
_DOSE_ARM = re.compile(r"(\d+(?:\.\d+)?)\s*-?\s*mg\b(?:[^.]{0,20}?(?:group|arm|dose|daily|twice|once))?", re.I)

# Recurrent-event / incidence-rate extraction. A rate's UNIT is parsed EXPLICITLY: a number's
# scale does not tell you its unit (3.9 was once a rate per 100 person-years). We only accept a
# rate whose per-person-time unit is unambiguous, and only pool when per-arm events + person-time
# can be derived without guessing. Explicit events+person-time is unambiguous; an annualised rate
# needs per-arm N and follow-up, which we require to be explicit or we REFUSE.
_RATE_EVPT = re.compile(  # "N events ... M patient-years/person-years" (both explicit)
    r"(\d[\d,]*)\s+(?:events?|exacerbations?|episodes?|hospitali[sz]ations?)[^.]{0,40}?"
    r"(\d[\d,]*(?:\.\d+)?)\s+(?:patient|person)[-\s]?years?", re.I)
# rate + explicit per-person-time unit; group2 tells us the unit so we can normalise to /py.
_RATE_UNIT = re.compile(
    r"(\d+(?:\.\d+)?)\s*(%\s*(?:per|/)\s*(?:year|yr|patient[-\s]?year|person[-\s]?year)|"
    r"per\s+100\s+(?:patient|person)[-\s]?years?|per\s+(?:patient|person)[-\s]?years?|"
    r"per\s+patient\s+per\s+year)", re.I)


def _is_factorial(abstract):
    return bool(_FACTORIAL.search(abstract or ""))


# R4 (RX-X27..X29): 'among patients with/who' names the trial's OWN population (it refused whole-trial results);
# plural 'subgroups' / 'sensitivity analyses' / 'exploratory analyses' are subgroup language.
_SUBGROUP = re.compile(
    r"\bper[-\s]?protocol\b|\bpost[-\s]?hoc\b|\bsubgroups?\b|\bsensitivity analys[ie]s\b|\bas[-\s]?treated\b|\blowest in\b|"
    r"\bhighest in\b|\bamong those (?:with|who)\b|\brestricted to\b|\bexploratory analys[ie]s\b"
    # 'in the group of patients who were on regular PPI' (PMID 34541475): a subgroup named by a baseline
    # attribute. Narrow on purpose: 'who received X' describes an ARM and must not be refused.
    r"|\bin the (?:group|subset|subpopulation) of (?:patients|participants|subjects) (?:who were|with|on)\b", re.I)


def _is_subgroup_sentence(sentence):
    """An effect from a subgroup / per-protocol / post-hoc / sensitivity sentence is NOT the main
    ITT comparison and must not be pooled as it (a trial full text is full of these — the azithromycin
    28558695 HR was 'lowest in the HP+/AZ group', a subgroup). Refuse extraction from such a sentence."""
    return bool(_SUBGROUP.search(sentence or ""))


# A NULL-RESULT clause states an outcome was "similar / comparable / did not differ" WITHOUT a count.
# When the outcome keyword appears ONLY inside such a clause, any number elsewhere in the same sentence
# belongs to a DIFFERENT clause/outcome and must not be attributed here. This is the COPPS-2 class
# (PMID 25172965): "Adverse events occurred in 21 ... vs 36 ... but discontinuation rates were similar" —
# the 21/36 are ADVERSE-EVENT counts, and "discontinuation" carries no count, yet a naive extractor
# pooled the AE counts as treatment discontinuation (a right-number/wrong-endpoint defect).
_NULL_RESULT = re.compile(
    r"\b(?:rates?\s+were|were|was|remained|are|is)\s+(?:similar|comparable|not\s+significantly\s+different)\b"
    r"|\bdid\s+not\s+differ\b|\bno\s+(?:significant\s+|statistically\s+significant\s+)?difference\b"
    r"|\bcomparable\s+between\b|\bsimilar\s+(?:between|in\s+both)\b", re.I)


def _kw_only_in_null_result(sentence, kws):
    """True iff EVERY occurrence of an outcome keyword in the sentence sits in a null-result clause
    ('... were similar', 'did not differ') with NO digit adjacent to the keyword — so the sentence
    provides no count FOR THIS OUTCOME and any co-located number belongs to a different clause.
    Conservative: a single keyword occurrence with a nearby digit disables the guard for the sentence."""
    low = (sentence or "").lower()
    positions = [m.start() for kw in kws for m in re.finditer(re.escape(kw.lower()), low)]
    if not positions:
        return False
    for p in positions:
        # Look FORWARD from the keyword: the count that belongs to an outcome follows it
        # ("discontinuation occurred in 12 ..."), and a null-result clause also follows it
        # ("discontinuation rates were similar"). A number BEFORE the keyword (e.g. an NNH from a
        # preceding adverse-event clause) is not this outcome's, so the back-window is excluded.
        window = low[p:p + 45]
        if re.search(r"\d", window):
            return False  # a number follows this keyword -> may be a real count for the outcome
        if not _NULL_RESULT.search(window):
            return False  # this keyword occurrence is not a bare null-result clause
    return True  # every keyword occurrence is a null-result clause with no count following it


# A COMPOSITE endpoint names two or more components joined ("CV death OR HF hospitalization",
# "composite of ...", a MACE). When the review's declared outcome is a SINGLE component, a number
# pulled from a composite sentence is the WRONG endpoint (FAIR-HF2's 0.79 is "cardiovascular death
# or first heart failure hospitalization", not "heart-failure hospitalization" alone). We skip such
# sentences for single-outcome topics; a later single-endpoint sentence may still match, else the
# trial is declared absent. NOT applied to composite-declared topics (there the composite IS ours).
_COMPOSITE_ENDPOINT = re.compile(
    r"\bcomposite\b|\bmajor adverse cardiovascular\b|\bMACE\b|"
    r"\bdeath or\b|\bor death\b|\bor first (?:heart failure |hf )?hospitali|"
    r"\bor (?:heart failure|hf) hospitali|\bor worsening (?:heart failure|hf)\b|"
    r"\bor hospitali[sz]ation for (?:heart failure|hf)\b|"
    # VERB FORM of a death composite: 'had been intubated or had died' (BACC Bay), 'died or required mechanical
    # ventilation'. 'died or were lost to follow-up' is a disposition, not an endpoint, and stays unmatched.
    r"\bor (?:who )?(?:had )?died\b|\bdied or (?:required|needed|received|were intubated|was intubated)\b", re.I)


def _names_composite(sentence):
    return bool(_COMPOSITE_ENDPOINT.search(sentence or ""))


def _leading_single_clause(abstract, sentence, outcome_kws):
    """A sentence that names a composite ONLY AFTER its first reported effect (CARMELINA 30586723: 'did not affect the
    incidence of hHF (... HR, 0.90; 95% CI, 0.74-1.08), the composite of cardiovascular death/hHF (HR, 0.94 ...)') is
    returned as its leading clause -- the text up to the end of that first effect -- when that clause names no
    composite and is itself an outcome sentence (keyword or this abstract's defined alias). Otherwise the sentence is
    returned unchanged and the single-outcome composite guard skips it exactly as before. A composite named BEFORE the
    first effect is never split off: which number it binds to is then not settled by order."""
    if not _names_composite(sentence):
        return sentence
    m = _EFFECT.search(sentence)
    if not m:
        return sentence
    clause = sentence[:m.end()]
    if _names_composite(clause):
        return sentence
    tail = sentence[m.end():]
    # the first effect's own closing bracket(s) belong to it, not to the next clause
    close = re.match(r"[\s)\]]*", tail).group(0)
    clause = clause + close
    # The clause must name the OUTCOME itself: an effect label ('hazard ratio', 'HR') or a generic anchor ('primary
    # outcome') listed among the keywords is in every result clause and would split off any first result -- '180-day
    # mortality (HR: 1.42 ...)' under an hHF topic whose keywords include 'HR' (sglt2-primary-prevention-hf).
    specific = [k for k in outcome_kws or [] if k.strip().lower() not in _EFFECT_LABEL_KWS
                and k.strip().lower() not in GENERIC_ANCHORS]
    if not specific:
        return sentence
    # closed with a full stop so the sentence splitter cannot run it into the next sentence
    if clause + "." not in _outcome_sentences(abstract.replace(sentence, clause + "."), specific):
        return sentence
    return clause


_EFFECT_LABEL_KWS = {"hazard ratio", "hazard ratios", "hr", "rr", "or", "irr", "risk ratio", "relative risk",
                     "odds ratio", "rate ratio", "incidence rate ratio"}


def declared_is_composite(name: str) -> bool:
    """Is the review's declared primary-outcome NAME itself a composite? (Then the composite guard
    is OFF — the composite is exactly what we want.)"""
    n = (name or "").lower()
    return any(w in n for w in (" or ", "composite", "mace", "major adverse"))


def composite_component_mismatch(outcome_name: str, source_span: str) -> str:
    """Estimand-homogeneity guard: an N-point composite outcome must not pool a trial whose OWN composite
    has a different component set. Specifically, a '3-point MACE' outcome (CV death / MI / stroke) must not
    pool a source whose composite adds a 4th hard component (hospitalization for unstable angina,
    revascularization, or HF hospitalization) -- that is a 4-point estimate under a 3-point label.

    Returns a reason string if a mismatch is detected, else ''. Conservative: fires ONLY for an explicit
    'N-point' / 'N point' MACE outcome whose source composite clause names an extra-component keyword.
    (Caught first by cross-family QA on TECOS in dpp4-mace-t2d, which every internal gate had passed.)"""
    name = (outcome_name or "").lower()
    m = re.search(r"(\d+)[\s-]?point", name) or (("three" in name) and type("x", (), {"group": lambda s, i: "3"})())
    if not m:
        return ""
    try:
        n_declared = int(m.group(1))
    except (ValueError, AttributeError):
        return ""
    if n_declared != 3 or "mace" not in name and "adverse cardiovascular" not in name:
        return ""
    span = (source_span or "").lower()
    # only look at a composite-definition clause, not incidental mentions
    if "composite" not in span and "primary" not in span:
        return ""
    extra = [kw for kw in ("unstable angina", "revascular", "hospitalization for heart failure",
                           "hospitalisation for heart failure", "hospitalization for unstable",
                           "coronary revascular") if kw in span]
    if extra:
        return (f"3-point MACE outcome but the source composite adds a 4th component ({extra[0]}) -- a "
                f"4-point estimate; refuse rather than pool a different composite under a 3-point label")
    return ""


def timepoint_mismatch(declared_timepoint: str, source_span: str) -> str:
    """Timepoint guard: when the outcome declares an IN-HOSPITAL / index-admission timepoint, a source that
    measures the outcome over a multi-day/week/month follow-up window is a timepoint mismatch. Conservative:
    fires only for an explicit in-hospital/index-admission declared timepoint against a 'during N days/weeks/
    months of follow-up' source. Returns a reason or ''."""
    dt = (declared_timepoint or "").lower()
    if not any(w in dt for w in ("index admission", "in-hospital", "in hospital", "index-admission")):
        return ""
    # a COMPOUND timepoint that also permits a day/week/month window (e.g. '28-90 day or in-hospital')
    # is not purely in-hospital -- the source window may be allowed, so do not fire.
    if re.search(r"\d+\s*(?:-|to|–)?\s*\d*\s*(day|week|month)", dt):
        return ""
    s = (source_span or "").lower()
    m = re.search(r"(?:during|within|over|at)\s+(\d+)\s*(day|days|week|weeks|month|months)\s+(?:of\s+)?(?:follow"
                  r"|post|after)", s)
    if m and not any(w in s for w in ("in-hospital", "in hospital", "index admission", "during admission")):
        return (f"declared timepoint is index-admission/in-hospital but the source measures the outcome "
                f"'during {m.group(1)} {m.group(2)} of follow-up' -- a timepoint mismatch")
    return ""


def composite_heterogeneity(outcome_name: str, trial_sources) -> str:
    """Disclosure (not refusal) for a COMPOSITE/MACE outcome pooled from trials whose primary composites use
    DIFFERENT component sets (e.g. COLCOT 5-point vs LoDoCo2 4-point under one 'MACE' label). Pooling each
    trial's own primary composite is standard practice but introduces estimand heterogeneity that must be
    SHOWN. Returns a note if >1 distinct extra-component signature is present across the pooled trials, else ''.
    Extra components beyond the 3-point core (CV death / MI / stroke): unstable angina, revascularization,
    HF hospitalization, TIA. Object-derived from the committed source spans."""
    name = (outcome_name or "").lower()
    if not any(w in name for w in ("mace", "major adverse cardiovascular", "major vascular",
                                   "cardiovascular events", "composite")):
        return ""
    # DERIVED, not authored (audit 24): the component vocabulary must match the ACTUAL pooled endpoint. A
    # KIDNEY/renal composite's heterogeneity is in its eGFR-decline threshold and kidney-failure definition,
    # NOT the CV-MACE components — applying the CV vocabulary (which catches "heart failure" from a secondary
    # CV outcome mentioned in the same abstract) invented an "HF hospitalization" narrative on the sglt2-ckd
    # and finerenone kidney pools. Pick the vocabulary from the outcome type.
    _is_kidney = any(w in name for w in ("kidney", "renal", "ckd", "egfr", "nephro"))
    explicit_defs = []
    for src in trial_sources:
        if isinstance(src, dict) and src.get("endpoint_definition"):
            explicit_defs.append(str(src.get("endpoint_definition")))
    if explicit_defs and len(explicit_defs) == len(trial_sources):
        vals = sorted(set(explicit_defs))
        if len(vals) > 1:
            return ("pooled trials use each trial's OWN primary composite; component sets differ across trials"
                    + " (endpoint definitions: " + "; ".join(vals) + ")"
                    + " -- the pooled estimate mixes composite definitions (disclosed, not adjusted)")
        return ""
    if _is_kidney:
        comp_kws = [("50%", "50% eGFR-decline threshold"), ("40%", "40% eGFR-decline threshold"),
                    ("57%", "57% eGFR-decline threshold"), ("doubling", "creatinine-doubling"),
                    ("end-stage", "ESKD"), ("dialysis", "ESKD")]
    else:
        comp_kws = [("unstable angina", "unstable angina"), ("revascular", "revascularization"),
                    ("heart failure", "HF hospitalization"), ("transient ischemic", "TIA"),
                    ("hospital for cardiovascular", "CV hospitalization")]
    # scan ONLY the composite-DEFINITION clause (around 'composite of ...' / 'primary ... was ...'),
    # not the whole abstract -- a trial mentioning HF/revascularization as a SECONDARY outcome must not
    # count (that over-fired on the clean 3-point GLP-1 pool).
    def _defn_window(s):
        for m in re.finditer(r"(composite (?:of|end ?point|outcome)|primary (?:composite )?(?:end ?point|outcome)"
                             r"[^.]{0,20}(?:was|comprised|consist|defined))", s):
            # the composite clause ends at the first sentence/clause terminator (. ; :) -- do not spill
            # into a following clause that names a SECONDARY outcome (that over-fired).
            tail = s[m.end():m.end() + 220]
            seg = m.group(0) + re.split(r"[.;:]", tail)[0]
            if "death" in seg or "myocardial" in seg or "stroke" in seg:
                return seg
        return ""
    sigs = set()
    for src in trial_sources:
        if isinstance(src, dict):
            src = src.get("source", "")
        win = _defn_window((src or "").lower())
        if not win:
            continue
        sig = tuple(sorted(label for kw, label in comp_kws if kw in win))
        sigs.add(sig)
    if len(sigs) > 1:
        allc = sorted({label for sig in sigs for label in sig})
        extra = f" (varying extra components across trials: {', '.join(allc)})" if allc else ""
        return ("pooled trials use each trial's OWN primary composite; component sets differ across trials"
                + extra + " — the pooled estimate mixes composite definitions (disclosed, not adjusted)")
    return ""


def population_mismatch(source_span: str) -> str:
    """Population/analysis-set guard (extends the composite guard to the population axis): a per-protocol
    or completers-only effect must not be pooled where the outcome expects the randomized (ITT) set.
    Conservative: fires only on an explicit per-protocol / completers phrase AND the ABSENCE of an
    intention-to-treat marker, so genuine ITT / modified-ITT rows are unaffected. Caught by the cross-family
    definition audit (probiotics per-protocol trials pooled alongside ITT trials)."""
    s = (source_span or "").lower()
    if not s:
        return ""
    itt = any(m in s for m in ("intention-to-treat", "intention to treat", "intҽntion", "itt analysis",
                               "modified intention", "all randomi", "as randomi"))
    if itt:
        return ""
    pp = [m for m in ("completed the study according to the protocol", "per-protocol", "per protocol",
                      "completed the follow-up", "completers", "who completed the study",
                      "completed the trial") if m in s]
    if pp:
        return (f"per-protocol / completers analysis ('{pp[0]}') with no intention-to-treat denominator -- "
                f"refuse rather than pool a per-protocol effect where the outcome expects the randomized set")
    return ""


def _multi_dose_arms(abstract):
    """Distinct intervention DOSE values reported (e.g. CANTOS '50-mg group ... 150-mg group ...
    300-mg group'). A trial with >1 dose arm vs one comparator is multi-arm: picking one dose's
    effect without a pre-specified rule is ambiguous, so we refuse unless the intervention is
    dose-specified. Returns the set of distinct doses seen with an arm/group/dose context."""
    doses = set()
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*-?\s*mg\b[^.]{0,20}?(?:group|arm)\b", abstract or "", re.I):
        doses.add(m.group(1))
    return doses


def _intervention_dose_specified(interv_terms):
    return any(re.search(r"\d", t) for t in interv_terms)


def _interv_in(sentence, interv_terms):
    sl = (sentence or "").lower()
    return any(t.lower() in sl for t in interv_terms)


_MEAN_SD = re.compile(  # "mean X (SD Y)" / "X (SD Y)" / "X +/- Y" / "X days (SD Y)"
    r"(\d+(?:\.\d+)?)\s*(?:days?|hours?|minutes?|min|points?)?\s*"
    r"(?:\(\s*(?:SD|standard deviation)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*\)|(?:±|\+/-|\+-)\s*(\d+(?:\.\d+)?))", re.I)
_MED_IQR = re.compile(  # "median X (IQR a-b)" / "median X (IQR a to b)"
    r"median\s*(?:of\s*)?(\d+(?:\.\d+)?)\s*(?:days?|hours?|minutes?|min|points?)?\s*"
    r"[\(\[]\s*(?:IQR|interquartile range)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:-|–|to)\s*(\d+(?:\.\d+)?)", re.I)

# R4: a match whose number is a FRAGMENT of a longer one ('2' of 'n = 2,523', '3' of '7.3', '488' of '48 488') is refused
# (harness/whole_numbers.py), so the extractor sees no match there and takes its existing refuse / declare-absent path.
# Only patterns read solely inside this module are wrapped; _EFFECT is also read by absence.py and reason_audit.py and
# is left as it is (0 fragment matches in every held sentence; regex_layer/partial.py).
(_ARM, _ARM2, _ARM3, _ARMP, _ARM4, _DENOM_EACH, _NEQ, _K, _RATE_EVPT, _MEAN_SD, _MED_IQR) = (
    whole_numbers(_rx) for _rx in (_ARM, _ARM2, _ARM3, _ARMP, _ARM4, _DENOM_EACH, _NEQ, _K, _RATE_EVPT, _MEAN_SD,
                                   _MED_IQR))


def _arm_ns(abstract, interv_terms, comp_terms, analysed_group_form=False):
    """Per-arm randomised n, {i: n_intervention, c: n_comparator}, only when unambiguously stated
    for BOTH arms ('zinc (n=50)', 'N patients received zinc', 'assigned N to placebo'); else the
    missing arm is omitted so the continuous extractor refuses rather than guess a denominator."""
    out = {}
    for key, terms in (("i", interv_terms), ("c", comp_terms)):
        best = None
        for t in terms:
            tl = re.escape(t)
            for pat in (rf"{tl}[^.]{{0,12}}?\(\s*n\s*=\s*(\d+)\)",
                        rf"(\d+)\s+(?:patients?|participants?|adults?|subjects?)[^.]{{0,25}}?(?:received|randomi[sz]ed to|assigned to|in the)[^.]{{0,15}}?{tl}",
                        # prose arm size with the NOUN OPTIONAL and 'were' allowed: "264 received
                        # high-flow", "2762 were assigned to the colchicine group".
                        rf"(\d+)\s+(?:patients?\s+|participants?\s+|adults?\s+|subjects?\s+)?(?:were\s+|had\s+been\s+)?(?:received|assigned|allocated|randomi[sz]ed)(?:\s+to)?\s+(?:the\s+)?{tl}",
                        # ELLIPSIS: a second arm sharing the verb — "... and 2760 to the placebo group", or with the
                        # infinitive kept — RECOVERY: "2104 patients were assigned to receive dexamethasone and 4321 to
                        # receive usual care" (V12-11Q: its comparator N was missed, so its verbatim counts never reached
                        # the OR the protocol registers).
                        rf"(\d+)\s+to\s+(?:receive\s+)?(?:the\s+)?{tl}",
                        rf"(?:received|assigned to|randomi[sz]ed to)[^.]{{0,15}}?{tl}[^.]{{0,15}}?\(\s*(\d+)\)",
                        # A7's analysed-group form serves only the consistency check; enabling it by default
                        # would admit new count rows into extraction (e.g. the COCS-shaped scope plant).
                        *((rf"(\d+)\s+in\s+the\s+{tl}\s+(?:group|arm)\b",) if analysed_group_form else ()),
                        # BARE ADJACENCY (last resort): "... and 263 conventional oxygen therapy" — an
                        # arm size given as "N <arm label>" with the shared verb elided. Safe because
                        # the count path only accepts this size if it corroborates the arm's stated %.
                        rf"(\d+)\s+{tl}\b"):
                m = re.search(pat, abstract, re.I)
                if m:
                    best = int(m.group(1)); break
            if best:
                break
        if best:
            out[key] = best
    return out


# 'in 30% vs 55.5% of patients' -- a bare percentage pair (no event counts printed)
_PCT_PAIR = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d+)?)\s*%\s*(?:vs\.?|versus|and|compared with|compared to)\s*"
                       r"(\d{1,3}(?:\.\d+)?)\s*%", re.I)
# a percentage that is an ESTIMATE or a rate, not an observed event proportion (codex a7p2-r1 #1)
# ... or model-based / adjusted / weighted / imputed (codex a7p2-r3 #1)
_PCT_NOT_A_PROPORTION = re.compile(r"kaplan|estimat|cumulative|probabilit|per\s+\d|person|annuali[sz]ed|incidence\s+rate|"
                                   r"\bmodel|predicted|adjusted|weighted|standardi[sz]ed|imputed", re.I)


def percentage_implied_counts(abstract, sentences, interv_terms, comp_terms):
    """(ai, n1i, ci, n2i, sentence) implied by a bare percentage pair and the abstract's own per-arm sizes, ONLY as a
    CONSISTENCY CHECK on a reported effect (A7 part 2, PICU 39935568): '30% vs 55.5% of patients in the LGG groups vs
    placebo' with '10 in the LGG group and 9 in the placebo group' -> 3/10 v 5/9. Never a pooled value: the extractor's
    count path is unchanged (it needs printed counts). Each implied count must reproduce its printed percentage to
    the printed precision (rounded or truncated: |count/n - p| < one unit in the last printed decimal), arms are
    ordered by where the arm terms appear AFTER the pair, and a pair with both or neither arm order is ambiguous -> None."""
    # Opt in only for this consistency check: implied counts never admit a pooled value.
    ns = _arm_ns(abstract or "", interv_terms, comp_terms, analysed_group_form=True)
    if not (ns.get("i") and ns.get("c")):
        return None
    # an abstract that says its percentages are estimates anywhere implies nothing (codex a7p2-r2 #4); conservative:
    # declining only returns the classification to what it was without this check
    if _PCT_NOT_A_PROPORTION.search(abstract or ""):
        return None

    def first(terms, text):
        # whole words only: 'control' is not in 'controlled' (codex a7p2-r1 #3)
        hits = [m.start() for t in terms for m in [re.search(r"(?<![A-Za-z])" + re.escape(t) + r"(?![A-Za-z])", text,
                                                              re.I)] if m]
        return min(hits) if hits else -1

    def prints_as(k, n, p):
        # the count prints as p by genuine ROUNDING or TRUNCATION at p's printed decimals -- not by a symmetric
        # one-unit window (5/17 = 29.4% is not '30%'; codex a7p2-r2 #3); 5/9 = 55.56% truncates to '55.5%' (PICU)
        dec = len(p.split(".")[1]) if "." in p else 0
        v, q, unit = k / n * 100, float(p), 10 ** (-dec)
        return abs(v - q) <= unit / 2 + 1e-9 or q - 1e-9 <= v < q + unit - 1e-9

    for s in sentences or []:
        m = _PCT_PAIR.search(s)
        if not m or _PCT_NOT_A_PROPORTION.search(s):
            continue
        # a sentence that carries its OWN numbers (a subset's size, another denominator) or names a subset population
        # implies nothing from the abstract's arm sizes (codex a7p2-r2 #1); a p value is not such a number
        other = re.sub(r"\bp\s*[=<>≤≥]\s*\.?\d+(?:\.\d+)?", " ", s[:m.start()] + " " + s[m.end():], flags=re.I)
        # ... or that names its population at all ('In the analysed population', codex a7p2-r3 #2): the abstract's arm
        # sizes may be another population's
        if re.search(r"\d", other) or re.search(r"\bamong\b|\bsafety\b|\bevaluable\b|\bsubgroup\b|\bper[- ]protocol\b|"
                                               r"\bcompleters?\b|\bpopulation\b|\banaly[sz]ed\b|\bintention\b|"
                                               r"\bm?ITT\b", s, re.I):
            continue
        # the arm order comes from the pair's OWN clause: the arms named before it ('In the placebo and LGG groups, ...
        # 20% vs 40%, respectively') or after it ('30% vs 55.5% of patients in the LGG groups vs placebo'), each cut at
        # ';' -- never from a later clause (codex a7p2-r2 #2). Both sides naming both arms is ambiguous.
        before = s[:m.start()].rsplit(";", 1)[-1]
        after = s[m.end():].split(";", 1)[0]
        # arms named BEFORE the pair set its order only with an explicit 'respectively' ('Compared with placebo,
        # mortality in the LGG group was 30% vs 50%' is not ordered placebo-first; codex a7p2-r3 #3)
        if not re.search(r"\brespectively\b", s, re.I):
            before = ""
        sides = [(first(interv_terms, t), first(comp_terms, t)) for t in (before, after)]
        named = [(i, c) for i, c in sides if i >= 0 and c >= 0 and i != c]
        if len(named) != 1:
            continue
        ipos, cpos = named[0]
        pi, pc = (m.group(1), m.group(2)) if ipos < cpos else (m.group(2), m.group(1))
        out = []
        for p, n in ((pi, ns["i"]), (pc, ns["c"])):
            # the count must be the ONLY integer that prints as p -- 1% of 1000 fits several, so it implies nothing
            # (codex a7p2-r1 #2)
            fits = [k for k in range(0, n + 1) if prints_as(k, n, p)]
            if len(fits) != 1:
                return None
            out += [fits[0], n]
        return (out[0], out[1], out[2], out[3], s.strip())
    return None


def extract_continuous(sentence, interv_terms, comp_terms, n_by_arm=None):
    """Return (mean1,sd1,n1,mean2,sd2,n2) for a mean-difference outcome, or None. Accepts explicit
    'mean (SD)' / 'X +/- SD' per arm, or 'median (IQR a-b)' converted via Wan-2014
    (mean~=median, SD~=IQR/1.35). Refuses on ambiguity (needs two arms + per-arm n). SE (standard
    ERROR) is NOT treated as SD. n_by_arm: optional {intervention_n, comparator_n}."""
    vals = []
    for m in _MEAN_SD.finditer(sentence):
        mean = float(m.group(1))
        sd = float(m.group(2) or m.group(3))
        vals.append(MeanSDHit(m.start(), mean, sd))
    for m in _MED_IQR.finditer(sentence):
        mean = float(m.group(1))
        sd = (float(m.group(3)) - float(m.group(2))) / 1.35  # Wan 2014 IQR->SD
        if sd > 0:
            vals.append(MeanSDHit(m.start(), mean, sd))
    if len(vals) < 2 or not n_by_arm:
        return None
    n1, n2 = n_by_arm.get("i"), n_by_arm.get("c")
    if not (n1 and n2):
        return None
    low = sentence.lower()
    i_pos = min((low.find(t.lower()) for t in interv_terms if t.lower() in low), default=-1)
    c_pos = min((low.find(t.lower()) for t in comp_terms if t.lower() in low), default=-1)
    if i_pos < 0 or c_pos < 0:
        return None
    vals.sort()
    if _pairs_disagree(vals):
        return None  # R4 ambiguity: which two mean/SD statements are the arms is not determined; refused
    (_, m1, s1), (_, m2, s2) = vals[0], vals[1]
    return ContinuousArms(m1, s1, n1, m2, s2, n2) if i_pos <= c_pos else ContinuousArms(m2, s2, n2, m1, s1, n1)


def extract_rate(sentence, interv_terms, comp_terms):
    """Return (e1i,t1i,e2i,t2i) for an incidence-rate pooling ONLY when per-arm events AND
    person-time are BOTH explicitly stated (no inference). Annualised-rate cases that would need
    per-arm N x follow-up inference are intentionally NOT handled here — they are ambiguous and
    we refuse rather than guess a unit or a denominator. Returns None if not unambiguously present."""
    pairs = []
    for m in _RATE_EVPT.finditer(sentence):
        ev = int(m.group(1).replace(",", ""))
        pt = float(m.group(2).replace(",", ""))
        if pt > 0 and ev >= 0:
            pairs.append(RateHit(m.start(), ev, pt))
    if len(pairs) < 2:
        return None
    low = sentence.lower()
    i_pos = min((low.find(t.lower()) for t in interv_terms if t.lower() in low), default=-1)
    c_pos = min((low.find(t.lower()) for t in comp_terms if t.lower() in low), default=-1)
    if i_pos < 0 or c_pos < 0:
        return None
    pairs.sort()
    if _pairs_disagree(pairs):
        return None  # R4 ambiguity: which two events/person-time statements are the arms is not determined
    (_, e1, t1), (_, e2, t2) = pairs[0], pairs[1]
    return RateArms(e1, t1, e2, t2) if i_pos <= c_pos else RateArms(e2, t2, e1, t1)


def _covariate_model_sentence(s):
    """An effect from a risk-factor / multivariable MODEL is not the randomised contrast: McFarland 1995's only abstract
    effect was 'Using a multivariate model to adjust for two independent risk factors ... adjusted relative risk
    (RR = 0.29...)' where the randomised comparison is the crude one. One definition, shared with the full-text rung
    (fulltext.COVARIATE_ANALYSIS), which already dropped such sentences; a plain 'adjusted hazard ratio' is NOT
    matched there, so a trial's own stratified result still stands."""
    from .fulltext import COVARIATE_ANALYSIS
    return bool(COVARIATE_ANALYSIS.search(s or ""))


def extract_trial(abstract, outcome_kws, interv_terms, comp_terms, declared_composite=True, estimand=None):
    """Best conservative extraction for one trial's outcome. Returns dict or a reason.

    declared_composite: whether the review's declared outcome is itself a composite. When False
    (a SINGLE declared outcome), sentences that name a composite endpoint are skipped, so a
    composite number is never read as the single outcome (the FAIR-HF2 wrong-endpoint class).
    Defaults True (guard off) for backward compatibility / callers that do not pass it.

    estimand: the review's REGISTERED estimand for this outcome. When it is a HAZARD RATIO
    (time-to-event), the source-reported HR is PREFERRED over arm counts: reconstructing a crude
    risk ratio from counts discards censoring/follow-up and is the WRONG estimand (dapagliflozin/
    empagliflozin HFpEF: protocol registers HR, DELIVER/EMPEROR report HR in the abstract, yet the
    counts were pooled as RR). For any other estimand the historical order (counts first) is kept."""
    abstract = _norm(abstract)
    _skip_composite = not declared_composite
    dm = _DENOM_EACH.search(abstract)
    if dm and len({int(x) for x in _DENOM_EACH.findall(abstract)}) > 1:
        dm = None  # R4 ambiguity: several different per-arm sizes are stated; none is taken
    cand = [int(x) for x in _NEQ.findall(abstract)]
    if dm:
        cand.append(int(dm.group(1)))
    denom_each = sorted(set(cand)) or None
    # Per-arm sizes WITH ARM IDENTITY (intervention vs comparator), so an inferred-denominator count
    # is only ever paired with its own arm's size — the identity-safe fix for near-equal arms.
    arm_ns = _arm_ns(abstract, interv_terms, comp_terms)
    # FACTORIAL-DESIGN GUARD: a trial with more than one randomised comparison (e.g. SU.FOL.OM3
    # randomised B vitamins AND n-3) can have the extractor bind the WRONG factor's effect (it
    # bound the B-vitamin HR 0.9 instead of the omega-3 HR 1.08). When the design is factorial we
    # only accept an extraction from a sentence that explicitly names OUR intervention, so the
    # number is provably for our comparison, not the co-randomised one.
    factorial = _is_factorial(abstract)
    # MULTI-ARM GUARD: a dose-ranging trial (>1 intervention dose arm vs one comparator, e.g.
    # CANTOS 50/150/300 mg) makes picking one dose's effect ambiguous. Refuse unless the topic's
    # intervention is dose-specified (then the arm is pinned). Generalises the factorial guard.
    if len(_multi_dose_arms(abstract)) >= 2 and not _intervention_dose_specified(interv_terms):
        return {"absent": True, "reason": (
            "multi-arm dose-ranging trial (>1 intervention dose arm vs one comparator): the effect "
            "cannot be attributed to a single pre-specified comparison; refused (multi-arm guard). "
            "Specify the dose in the topic's intervention terms to pin the arm.")}
    sents = _outcome_sentences(abstract, _effective_kws(abstract, outcome_kws))
    if _skip_composite:
        sents = [_leading_single_clause(abstract, s, outcome_kws) for s in sents]
    # REGISTERED-ESTIMAND PREFERENCE (time-to-event): when the review registers a HAZARD RATIO, the
    # trial's source-reported HR is the correct input and PREEMPTS count reconstruction (a crude RR from
    # counts discards censoring). Only a genuine HR effect in an outcome sentence is taken; if none is
    # reported the extractor falls through to the historical count/effect/rate order unchanged.
    if estimand and "hazard" in str(estimand).lower().replace("hr", "hazard"):
        for s in sents:
            if (_is_subgroup_sentence(s) or (factorial and not _interv_in(s, interv_terms))
                    or (_skip_composite and _names_composite(s))
                    or _kw_only_in_null_result(s, outcome_kws)):
                continue
            eff = None if _covariate_model_sentence(s) else extract_effect(s)
            if eff and eff[0] == "HR":
                return {"effect": eff[1], "ci_low": eff[2], "ci_high": eff[3], "scale": "HR",
                        "source": f"abstract source-reported HR (registered estimand): " + s.strip()[:200]}
    _arm_res = []
    for s in sents:
        if (_is_subgroup_sentence(s) or (factorial and not _interv_in(s, interv_terms))
                or (_skip_composite and _names_composite(s))
                or _kw_only_in_null_result(s, outcome_kws)):
            continue
        arms = extract_arm_counts(s, interv_terms, comp_terms, denom_each, arm_ns)
        if arms:
            # ROUND-TRIP (every outcome, not only same-sentence): the count-derived effect must
            # reconcile with the effect the paper reports for THIS outcome — first the same
            # sentence, else the outcome's reported effect anywhere in the abstract.
            rep = extract_effect(s)  # tuple (scale, point, lo, hi) or None
            rep_span = s.strip()
            if not rep:
                d = effect_in_outcome(abstract, outcome_kws)  # dict or None
                if d:
                    rep = (d["scale"], d["effect"], d.get("ci_low"), d.get("ci_high"))
                    rep_span = d.get("source") or ""
            # A7 (r30-C PICU 39935568): a reported effect and the count-derived one that disagree beyond the
            # reported value's rounding are a TYPED state with both values -- never a silent pick of the counts.
            # The gross (factor > 2) round-trip mismatch is the same state (generalises the 19138244 refusal).
            if rep:
                dis = reported_vs_count_derived(arms, rep, rep_span, s.strip())
                if dis:
                    _arm_res.append(dis)
                    continue
            _arm_res.append({"ai": arms[0], "n1i": arms[1], "ci": arms[2], "n2i": arms[3],
                             "source": "abstract arm-level counts (percentage-corroborated): " + s.strip()[:200]})
    if _arm_res:
        if _arm_res[0].get("absent"):
            return _arm_res[0]
        if len({tuple(sorted((k, v) for k, v in r.items() if k != "source"))
                for r in _arm_res if not r.get("absent")}) > 1:
            return {"absent": True, "reason": ("ambiguous: admissible sentences state different "
                    "percentage-corroborated arm counts for this outcome; refused rather than take the first (R4)")}
        return _arm_res[0]
    for s in sents:
        if (_is_subgroup_sentence(s) or (factorial and not _interv_in(s, interv_terms))
                or (_skip_composite and _names_composite(s))
                or _kw_only_in_null_result(s, outcome_kws)):
            continue
        eff = None if _covariate_model_sentence(s) else extract_effect(s)
        if eff:
            return {"effect": eff[1], "ci_low": eff[2], "ci_high": eff[3], "scale": eff[0],
                    "source": f"abstract effect+CI ({eff[0]}): " + s.strip()[:200]}
    # Incidence-rate fallback: explicit per-arm events + person-time (recurrent-event class).
    # Lowest priority so binary counts / ratio effects are preferred; refuses ambiguous rates.
    _rates = []
    for s in sents:
        if (_is_subgroup_sentence(s) or (factorial and not _interv_in(s, interv_terms))
                or (_skip_composite and _names_composite(s))
                or _kw_only_in_null_result(s, outcome_kws)):
            continue
        rate = extract_rate(s, interv_terms, comp_terms)
        if rate:
            _rates.append((rate, s))
    if len({r for r, _ in _rates}) > 1:
        return {"absent": True, "reason": ("ambiguous: admissible sentences state different events + "
                "person-time for this outcome; refused rather than take the first (R4)")}
    if _rates:
        rate, s = _rates[0]
        return {"e1i": rate[0], "t1i": rate[1], "e2i": rate[2], "t2i": rate[3],
                "measure": "IRR",
                "source": "abstract events + person-time (incidence-rate ratio): " + s.strip()[:200]}
    # Reported between-group MEAN DIFFERENCE + CI, for an MD outcome: a REPORTED effect outranks one reconstructed from
    # arm means (the same precedence the ratio path keeps). Same sentence guards as every other path.
    if estimand and str(estimand).upper() in ("MD", "MEAN DIFFERENCE"):
        _mds = []
        for s in sents:
            if (_is_subgroup_sentence(s) or (factorial and not _interv_in(s, interv_terms))
                    or (_skip_composite and _names_composite(s))
                    or _kw_only_in_null_result(s, outcome_kws)):
                continue
            _pct = any(("percent" in k.lower() or "%" in k) for k in (outcome_kws or []))
            e = extract_md_effect(s, require_unit=(r"percentage points?|%|percent" if _pct else None))
            if e:
                _mds.append((e, s))
        if len({(e.point, e.lo, e.hi) for e, _ in _mds}) > 1:
            return {"absent": True, "reason": ("ambiguous: admissible sentences state different reported mean "
                    "differences for this outcome; refused rather than take the first (R4)")}
        if _mds:
            e, s = _mds[0]
            return {"effect": e.point, "ci_low": e.lo, "ci_high": e.hi, "scale": "MD",
                    "source": "abstract reported mean difference + CI: " + s.strip()[:200]}
    # Continuous fallback: mean-difference from per-arm mean+/-SD (+ per-arm n from the abstract).
    ns = _arm_ns(abstract, interv_terms, comp_terms)
    _conts = []
    for s in sents:
        if (_is_subgroup_sentence(s) or (factorial and not _interv_in(s, interv_terms))
                or (_skip_composite and _names_composite(s))
                or _kw_only_in_null_result(s, outcome_kws)):
            continue
        cont = extract_continuous(s, interv_terms, comp_terms, ns)
        if cont:
            _conts.append((cont, s))
    if len({c for c, _ in _conts}) > 1:
        return {"absent": True, "reason": ("ambiguous: admissible sentences state different per-arm "
                "mean/SD for this outcome; refused rather than take the first (R4)")}
    if _conts:
        cont, s = _conts[0]
        return {"mean1": cont[0], "sd1": cont[1], "nc1": cont[2],
                "mean2": cont[3], "sd2": cont[4], "nc2": cont[5], "measure": "MD",
                "source": "abstract mean+/-SD per arm (mean difference): " + s.strip()[:200]}
    if factorial:
        return {"absent": True, "reason": ("factorial-design trial: no extraction sentence explicitly "
                "names the intervention, so the effect cannot be attributed to our comparison "
                "rather than the co-randomised factor; refused (factorial guard)")}
    return {"absent": True, "reason": "no percentage-corroborated arm counts or effect+CI for this outcome found in the abstract"}


def _parse_k(abstract):
    m = _K.search(abstract)
    if m:
        tok = m.group(1).lower()
        return int(tok) if tok.isdigit() else _WORDNUM.get(tok)
    return None


def effect_in_outcome(abstract, kws, window=260):
    """Effect+CI associated with THIS outcome. Each effect is assigned to the outcome keyword
    in its CLAUSE = the text since the previous effect match (capped so a far-back keyword
    can't bind). This handles both a long single-outcome sentence (keyword far before its
    effect) and several effects packed in one sentence (recurrence RR, then AE RR, then
    withdrawal RR) — each effect binds to the keyword in its own clause, not the first.

    window: how far back from an effect the keyword may sit (default 260). A COMPARATOR full text
    packs many outcomes' effects in one prose paragraph, and a 260-char reach binds an effect to a
    keyword that names a DIFFERENT (later) outcome mentioned earlier in the paragraph
    (COMPARATOR_RESULT_CONTEXT_MISMATCH: RRT keyword catching the mortality effect; non-cardiovascular
    catching the all-cause effect). A tight window makes the binding ATOMIC — the effect binds only to
    the outcome phrase IMMEDIATELY preceding it — so label+estimate+CI come from one row."""
    abstract = _norm(abstract)
    low = abstract.lower()
    kl = [k.lower() for k in kws]
    prev_end = 0
    for m in _EFFECT.finditer(abstract):
        clause = low[prev_end:m.start()][-window:]
        if any(k in clause for k in kl):
            # context = the outcome clause + the effect phrase, so a recurrence/person-time footprint
            # ("occurred 264 times", "per person-years", "total ... hospitalizations") preceding the
            # rate-ratio label is visible when deciding IRR vs first-event.
            e = _effect_from_match(m, abstract[max(0, m.start() - 260):m.end() + 120])
            if e:
                return {"effect": e[1], "ci_low": e[2], "ci_high": e[3], "scale": e[0],
                        "source": abstract[prev_end:m.end()].strip()[-240:]}
        prev_end = m.end()
    return None


def comparator_effect(abstract, fulltext, kws):
    """SOURCE HIERARCHY for a published comparator's reported effect, explicit and testable:
      1. the ABSTRACT's headline effect for the outcome (what the authors chose to report), then
      2. the FULL TEXT — used ONLY to fill an outcome the abstract does not state.
    Full text must NOT override an abstract headline: full text carries many analyses
    (subgroups, sensitivity) and grabbing one silently substitutes the wrong figure (this is
    how topic 1's comparator primary became 0.46 instead of the abstract's 0.40).

    ATOMIC binding (window=140): a comparator paragraph lists several outcomes' effects, so the effect
    must bind to the outcome phrase near it, not to a keyword naming another outcome mentioned far
    earlier in the paragraph (the COMPARATOR_RESULT_CONTEXT_MISMATCH class — right number, wrong row).
    140 chars is tight enough to keep the binding on the immediately-preceding outcome phrase yet loose
    enough for a genuinely long single-outcome clause; disambiguating keywords in the topic config do
    the rest."""
    return effect_in_outcome(abstract or "", kws, window=140) or effect_in_outcome(fulltext or "", kws, window=140)


def extract_meta(abstract, outcome_kws):
    """Comparator meta: pooled effect+CI for the outcome, and k."""
    abstract = _norm(abstract)
    eff = None
    for pool_sents in (_outcome_sentences(abstract, outcome_kws), _sentences(abstract)):
        found = [(e, s) for s in pool_sents for e in [extract_effect(s)] if e]
        if found:
            if len({e for e, _ in found}) == 1:  # R4 ambiguity: different effects in the pool -> refused
                e, s = found[0]
                eff = {"effect": e[1], "ci_low": e[2], "ci_high": e[3], "scale": e[0], "source": s.strip()[:220]}
            break
    return {"primary": eff, "k": _parse_k(abstract)}


def outcome_window_mismatch(declared_timepoint: str, keywords, source_span: str) -> str:
    """Refuse a result measured over a DIFFERENT explicit day-window than the outcome declares.

    `timepoint_mismatch` above is deliberately narrow: it fires only for a purely in-hospital /
    index-admission declared timepoint, and returns early when the declared string itself names a
    day window. So an outcome declaring '30-day or in-hospital' had NO guard at all against a source
    reporting the same outcome at a different window.

    corticosteroids-cap-mortality found it. PMID 35723686 (Meduri/ESCAPe) reports "There was no
    significant difference in 60-day all-cause mortality (16% vs. 18%)". docs/refusals.json refuses
    that trial by hand -- "reports 60-day mortality, not the declared 28-day; timepoint mismatch" --
    but the harness had no rule, so when the committed full text became visible to pool construction
    the row was pooled, and only the claimgraph's REFUSED_AND_POOLED check stopped it being served.
    A registry entry written by a person is not a substitute for a rule.

    The allowed windows come from the declared timepoint AND the outcome's own keywords, because a
    topic states its intent in both: this outcome declares '30-day or in-hospital' and enumerates
    '28-day mortality', '28-30', 'death by day 28'. So 28 and 30 are allowed and 60 is not.

    Conservative on purpose -- it fires only when the span attaches an explicit day number to the
    outcome ("60-day all-cause mortality", "mortality at 90 days"), never on a bare number
    elsewhere in the sentence, and never when no window is declared at all.
    """
    dt = (declared_timepoint or "").lower()
    allowed = {int(n) for n in re.findall(r"(\d{1,3})\s*[- ]?\s*day", dt)}
    for k in (keywords or []):
        allowed |= {int(n) for n in re.findall(r"(\d{1,3})\s*[- ]?\s*day", str(k).lower())}
        allowed |= {int(n) for n in re.findall(r"\bday\s+(\d{1,3})\b", str(k).lower())}
        m = re.fullmatch(r"(\d{1,3})\s*-\s*(\d{1,3})", str(k).strip())
        if m:                                  # an explicit span such as '28-30'
            allowed |= set(range(int(m.group(1)), int(m.group(2)) + 1))
    if not allowed:
        return ""
    s = (source_span or "").lower()
    found = set()
    for m in re.finditer(r"(\d{1,3})\s*[- ]?\s*day\s+(?:all[- ]cause\s+)?(?:mortality|death|survival)", s):
        found.add(int(m.group(1)))
    for m in re.finditer(r"(?:mortality|death|survival)\s+at\s+(\d{1,3})\s*days?\b", s):
        found.add(int(m.group(1)))
    outside = sorted(w for w in found if w not in allowed)
    if not outside:
        return ""
    return (f"source reports the outcome at {', '.join(str(w) + '-day' for w in outside)} but the outcome "
            f"declares {declared_timepoint!r} (windows allowed: {sorted(allowed)}); pooling different "
            "measurement windows would be estimand-inconsistent")


_TABLE_ROLE_NEVER_AN_EFFECT_SOURCE = (
    "baseline demographic", "baseline characteristic", "baseline clinical",
    "demographic and clinical characteristic", "patient characteristic",
    "subject characteristic", "study design", "trial design", "inclusion criteria",
    "exclusion criteria", "eligibility criteria", "schedule of assessment",
)


def table_role_refusal(source_span: str) -> str:
    """Refuse an effect read out of a BASELINE / DEMOGRAPHIC / DESIGN table.

    A baseline table's numbers are arm sizes and patient characteristics. They look exactly like
    outcome counts to a keyword-scoped extractor -- same shape, same two arms -- and pooling them
    produces a confident, well-formed, entirely fictitious effect.

    Found in colchicine-secondary-cv-prevention, PMID 32295417, the moment committed held full texts
    reached pool construction: the extracted span was

        "Supplementary Material Supplementary Material === TABLES (structured; cell boundaries =
         ' | ') === TABLE Table 1.: Baseline demographic and clinical characteristics of subject..."

    Nothing downstream would have caught it as a number -- it is arithmetically fine. The build was
    refused only because docs/refusals.json independently refuses that trial and the claimgraph will
    not publish a trial that is both refused and pooled. That is luck, not a gate.

    The guard keys on the TABLE CAPTION nearest the span's start, because the caption is where a
    document states a table's role. It does not key on the word "baseline" anywhere in the span: a
    results table legitimately says "change from baseline", and refusing that would lose real
    effects. Returns a reason or ''.

    UNCAPTIONED TABLES (2026-10-01). An inline table carries no 'Table N:' caption, so the caption
    branch cannot see it -- and the original fallback (no caption found -> scan the whole head for
    the phrases) refused real results that merely mention "baseline characteristics" in a sentence.
    probiotics-aad-prevention PMID 39497860 is the case that forced this: its span
    "Characteristic Probiotic Group (n=170) Placebo Group (n=170) Age Groups (n;%) 18-30 years ..."
    was read as per-arm mean+/-SD, a mean difference of patient AGES entered an RR pool, and the
    estimand mix suppressed the pooled result. So the phrase list applies only to a real caption, and
    an uncaptioned table is refused on STRUCTURE: its content opens with a 'Characteristic(s)' header
    AND a demographic row label (age, sex, BMI, ...) appears in the head.
    """
    s = (source_span or "")
    if not s:
        return ""
    head = s[:600].lower()
    m = re.search(r"table\s+[^:\n]{0,40}:\s*([^\n|]{0,160})", head)
    if m:
        caption = m.group(1).lower()
        for phrase in _TABLE_ROLE_NEVER_AN_EFFECT_SOURCE:
            if phrase in caption:
                return (f"the effect was read from a table whose caption describes it as {phrase!r} "
                        "(baseline/demographic/design tables report arm composition, not outcome events); "
                        "a number from such a table is not an effect")
        return ""
    # The span may carry a provenance label ("abstract mean+/-SD per arm (mean difference): ..."); the table's
    # own content starts after it.
    content = head.split("): ", 1)[1] if "): " in head[:120] else head
    if (_UNCAPTIONED_BASELINE_HEADER.match(content.lstrip())
            and _DEMOGRAPHIC_ROW_LABEL.search(content)):
        return ("the effect was read from an uncaptioned table whose header is 'Characteristic' and whose rows "
                "are patient demographics (a baseline table reports arm composition, not outcome events); "
                "a number from such a table is not an effect")
    return ""


_UNCAPTIONED_BASELINE_HEADER = re.compile(r"(?:baseline\s+)?(?:patient\s+)?characteristics?\b")
_DEMOGRAPHIC_ROW_LABEL = re.compile(
    r"\b(?:age(?:\s+groups?)?|sex|gender|male|female|bmi|body mass index|ethnicity|race|smoking)\b")
_SUBGROUP_RESTRICTION = re.compile(
    r"\bin the (?:sub)?group of (?:patients|participants|subjects|those) (?:who|with)\b"
    r"|\bsubgroup (?:of|analysis|analyses)\b"
    r"|\bamong (?:the )?(?:patients|participants|subjects|those) (?:who (?:were|was) (?:on|receiving|taking|using)|on regular)\b"
    r"|\bin the subset of\b")


def subgroup_refusal(source_span: str) -> str:
    """Refuse an effect that the source itself restricts to a SUBGROUP of the randomised population.

    probiotics-aad-prevention PMID 34541475: "in the group of patients who were on regular PPI, LcS use was
    associated with a lower risk of AAD at 7 (... RR: 0.53, 95% CI: 0.29-0.99)" was harvested as the trial's
    effect the moment its held full text was read. A subgroup estimate is a different population; pooling it
    beside whole-trial effects is estimand-inconsistent. Conservative: fires only on an explicit restriction
    phrase in the sentence that carries the number. "Consistent across subgroups" describes an overall
    result and does not fire. Returns a reason or ''.
    """
    m = _SUBGROUP_RESTRICTION.search((source_span or "").lower())
    if not m:
        return ""
    return (f"the source restricts this result to a subgroup ('{m.group(0)}'), not the randomised population "
            "the outcome declares; a subgroup estimate is a different population and is not pooled")


_ADJUSTED_EFFECT = re.compile(
    r"(?<!un)\badjusted\s+(?:hazard|odds|risk|rate)\s+ratio\b[^.;]{0,40}?"
    r"|\ba(?:HR|OR|RR)\b|\b(?:multivariable|covariate)[- ]adjusted\b")
_EXPLORATORY_STATEMENT = re.compile(r"\bexploratory\s+(?:end[\s-]?point|outcome|analysis|analyses)\b", re.I)
_LABEL_ONLY_KW = re.compile(
    r"^(?:the\s+)?(?:co-?primary|primary|key secondary|secondary|main)[\s-]+(?:composite\s+)?"
    r"(?:outcome|end[\s-]?point|measure|variable|end[\s-]?point event)s?$|^(?:the\s+)?composite", re.I)


def analysis_qualifiers(source_span: str, held_text: str, keywords) -> list:
    """What the source itself says about HOW this result was estimated, with the verbatim span -- never typed.

      COVARIATE_ADJUSTED    the row's own span reports an adjusted ratio ("adjusted hazard ratio", "aHR", ...);
                            "unadjusted" does not fire.
      EXPLORATORY_ENDPOINT  a sentence of the held document states that THIS outcome (one of its declared keywords,
                            label-only keywords such as "primary endpoint" excluded) was an exploratory endpoint.

    Not a refusal: whether such a result is poolable is the protocol's rule. This makes the qualifier visible on the
    row and in any notice about it (omega3 PMID 38199870, DO-HEALTH: "adjusted hazard ratio (aHR) = 1.00" and "The
    risk of MACE ... was an exploratory endpoint of DO-HEALTH"). Returns [] or [{code, quote}].
    """
    out = []
    span = source_span or ""
    # The row's stored span is a SNIPPET (220 chars) and can stop mid-phrase -- DO-HEALTH's ends at "(adjusted hazard".
    # Locate it in the held document and read the whole sentence it came from.
    content = span.split("): ", 1)[1] if "): " in span[:80] else span
    probe = " ".join(content.split())[:60]
    flat = " ".join((held_text or "").split())
    at = flat.find(probe) if len(probe) >= 30 else -1
    if at >= 0:
        stop = re.search(r"(?<=[.!?])\s+[A-Z]", flat[at + len(probe):])
        span = flat[at: at + len(probe) + (stop.start() if stop else 600)]
    m = _ADJUSTED_EFFECT.search(span)
    if m:
        lo, hi = max(0, m.start() - 40), min(len(span), m.end() + 40)
        while lo > 0 and not span[lo - 1].isspace():        # whole words only: the quote is read, not sliced
            lo -= 1
        while hi < len(span) and not span[hi].isspace():
            hi += 1
        out.append({"code": "COVARIATE_ADJUSTED", "quote": span[lo:hi].strip()})
    kws = [str(k).lower() for k in (keywords or []) if str(k).strip() and not _LABEL_ONLY_KW.match(str(k).strip())]
    if kws:
        for sentence in re.split(r"(?<=[.!?])\s+", held_text or ""):
            if not _EXPLORATORY_STATEMENT.search(sentence):
                continue
            low = sentence.lower()
            if any((k in low) if len(k) > 4 else re.search(r"\b" + re.escape(k) + r"\b", low) for k in kws):
                out.append({"code": "EXPLORATORY_ENDPOINT", "quote": sentence.strip()[:300]})
                break
    return out
