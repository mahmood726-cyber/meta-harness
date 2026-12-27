"""Linux replay mismatch on dpp4 (PR #114 CI): the served core carried study_effect.standard_error as an UNROUNDED libm
result. Windows UCRT math.log(1.05) is one ulp from the correctly-rounded value glibc returns, so the omarigliptin row's
SE was 0.28026338681063107 on Windows and 0.2802633868106311 on ubuntu, and the review core hashed 9522bc7d v 09ebbf58
(reproduced exactly by substituting the glibc value into the committed review.json). A one-ulp libm difference must not
reach the canonical core."""
import math

from harness import design_key

WIN_SE, GLIBC_SE = 0.28026338681063107, 0.2802633868106311     # the two values the two platforms produced


def _obj(yi, vi):
    return design_key.study_effect_object({"provenance": "abstract", "source": "s"}, yi=yi, vi=vi, estimand="HR",
                                          analysis_population="p", scale="HR")


def test_PLANT_one_ulp_libm_difference_does_not_reach_the_study_effect_object():
    assert WIN_SE != GLIBC_SE and math.nextafter(WIN_SE, 1) == GLIBC_SE
    a, b = _obj(math.log(0.6), WIN_SE ** 2), _obj(math.log(0.6), GLIBC_SE ** 2)
    assert a["standard_error"] == b["standard_error"]
    y = math.log(0.6)
    assert _obj(y, 0.01)["effect_estimate"] == _obj(math.nextafter(y, 1), 0.01)["effect_estimate"]
    assert _obj(y, 0.01)["effect_estimate"] == _obj(math.nextafter(y, -1), 0.01)["effect_estimate"]


def test_canonical_study_effect_keeps_twelve_significant_digits():
    o = _obj(math.log(0.6), WIN_SE ** 2)
    assert o["standard_error"] == 0.280263386811 and o["effect_estimate"] == 0.6
    md = design_key.study_effect_object({}, yi=-1.23456789012345, vi=0.25, estimand="MD", analysis_population="p",
                                        scale="MD")
    assert md["effect_estimate"] == -1.23456789012 and md["standard_error"] == 0.5
