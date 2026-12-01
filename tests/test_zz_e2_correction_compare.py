"""LABS-1.070: the correction comparison treats only compare_measurements' symmetric incomparability reasons as
unordered (scripts/e2_correction_compare.py, SYMMETRIC_REASONS). Directional or different reasons, reasons in other
fields and other "(X vs Y)" texts are never treated as equivalent. No database."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("e2_correction_compare", ROOT / "scripts/e2_correction_compare.py")
CC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CC)

COND_A, COND_B = "[('wind below 2 m/s',)]", "[('Wind below 2 m/s',)]"


def same(a, b, key="reason"):
    return CC.canon({key: a}) == CC.canon({key: b})


def test_the_two_symmetric_reasons_are_unordered():
    assert same("different coverage levels (0.9544997361036416 vs 0.9973002039367398)",
                "different coverage levels (0.9973002039367398 vs 0.9544997361036416)")
    assert same(f"different measurement conditions ({COND_A} vs {COND_B})",
                f"different measurement conditions ({COND_B} vs {COND_A})")
    assert same("different coverage levels (None vs 0.95)", "different coverage levels (0.95 vs None)")


def test_different_sides_or_different_reasons_stay_different():
    assert not same(f"different measurement conditions ({COND_A} vs {COND_B})",
                    f"different measurement conditions ({COND_A} vs [('wind gusting 8 m/s',)])")
    assert not same("different coverage levels (0.95 vs 0.99)", "different coverage levels (0.95 vs 0.997)")
    assert not same("different coverage levels (0.95 vs 0.99)", f"different measurement conditions ({COND_A} vs {COND_B})")
    assert not same("valid times do not overlap", "different units (no common SI unit)")


def test_directional_and_other_vs_texts_are_not_reordered():
    for text in ("a before b (o-a vs o-b)", "chains disagree (A vs B)", "superseded (att-1 vs att-2)",
                 "different coverage levels (high vs low)",                 # sides are not numbers: not the reason
                 "different measurement conditions (warm vs cold)"):        # sides are not condition lists
        assert CC.symmetric_reason(text) == text
    assert not same("a before b (o-a vs o-b)", "a before b (o-b vs o-a)")


def test_only_the_reason_field_is_normalised():
    text_ab = "different coverage levels (0.95 vs 0.99)"
    text_ba = "different coverage levels (0.99 vs 0.95)"
    assert same(text_ab, text_ba, key="reason")
    assert not same(text_ab, text_ba, key="content") and not same(text_ab, text_ba, key="judgement")


def test_an_ambiguous_split_is_left_as_it_is():
    text = "different measurement conditions ([('a vs b',)] vs [('c',)])"   # a side itself contains " vs "
    assert same(text, "different measurement conditions ([('c',)] vs [('a vs b',)])")   # only one split parses
    odd = "different measurement conditions ([] vs [] vs [])"              # two valid splits: no reordering
    assert CC.symmetric_reason(odd) == odd
