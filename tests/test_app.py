"""Tests for the Merge Sort app. Run with:  python -m pytest -v
sorted() is used ONLY here, to check the hand-written algorithm's answers."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import (merge_sort_with_frames, parse_stops, is_sorted_desc,
                 random_stops, load_sample_stops, render_frame, render_ranking,
                 render_error)


def stops_from(counts):
    return [{"name": f"S{i}", "crowd": c} for i, c in enumerate(counts)]


def crowds(stops):
    return [s["crowd"] for s in stops]


def expected(counts):
    return sorted(counts, reverse=True)


# ---- algorithm -------------------------------------------------------------
def test_typical():
    result, _ = merge_sort_with_frames(stops_from([42, 87, 63, 95, 18]))
    assert crowds(result) == [95, 87, 63, 42, 18]


def test_empty():
    result, frames = merge_sort_with_frames([])
    assert result == []
    assert len(frames) >= 1


def test_single():
    result, _ = merge_sort_with_frames(stops_from([7]))
    assert crowds(result) == [7]


def test_two_items_each_order():
    assert crowds(merge_sort_with_frames(stops_from([1, 2]))[0]) == [2, 1]
    assert crowds(merge_sort_with_frames(stops_from([2, 1]))[0]) == [2, 1]


def test_already_sorted_and_reverse():
    assert crowds(merge_sort_with_frames(stops_from([9, 7, 5, 3]))[0]) == [9, 7, 5, 3]
    assert crowds(merge_sort_with_frames(stops_from([3, 5, 7, 9]))[0]) == [9, 7, 5, 3]


def test_all_equal():
    result, _ = merge_sort_with_frames(stops_from([5, 5, 5, 5]))
    assert crowds(result) == [5, 5, 5, 5]


def test_zeros():
    assert crowds(merge_sort_with_frames(stops_from([0, 3, 0, 1]))[0]) == [3, 1, 0, 0]


def test_stability_ties_keep_input_order():
    items = [{"name": "A", "crowd": 5}, {"name": "B", "crowd": 9},
             {"name": "C", "crowd": 5}, {"name": "D", "crowd": 9}]
    result, _ = merge_sort_with_frames(items)
    assert [s["name"] for s in result] == ["B", "D", "A", "C"]


def test_input_not_modified():
    items = stops_from([3, 1, 2])
    before = [dict(s) for s in items]
    merge_sort_with_frames(items)
    assert items == before


def test_random_against_builtin():
    rng = random.Random(121)
    for _ in range(300):
        counts = [rng.randint(0, 40) for _ in range(rng.randint(0, 30))]
        result, _ = merge_sort_with_frames(stops_from(counts))
        assert crowds(result) == expected(counts)


def test_frames_are_consistent():
    """Every frame is a permutation of the input; the last frame is the sorted result."""
    counts = [42, 87, 63, 95, 18, 71, 110, 63]
    items = stops_from(counts)
    result, frames = merge_sort_with_frames(items)
    names = sorted(s["name"] for s in items)
    for f in frames:
        assert sorted(s["name"] for s in f["items"]) == names     # nothing lost/duplicated
        assert len(f["roles"]) == len(f["items"])
    assert frames[0]["items"] == items
    assert frames[-1]["items"] == result
    assert set(frames[-1]["roles"]) == {"done"}


def test_compare_frames_highlight_two_items():
    _, frames = merge_sort_with_frames(stops_from([4, 2, 9, 1]))
    compares = [f for f in frames if "COMPARE" in f["message"]]
    assert compares
    for f in compares:
        assert f["roles"].count("compare") == 2


# ---- input validation ------------------------------------------------------
def test_parse_valid():
    stops, errors = parse_stops("Library, 87\n  Arena ,18\n\n")
    assert errors == []
    assert stops == [{"name": "Library", "crowd": 87}, {"name": "Arena", "crowd": 18}]


def test_parse_name_with_comma():
    stops, errors = parse_stops("Hall, North, 12")
    assert errors == [] and stops[0] == {"name": "Hall, North", "crowd": 12}


def test_parse_empty():
    assert parse_stops("")[1]
    assert parse_stops("   \n \n")[1]
    assert parse_stops(None)[1]


def test_parse_bad_lines():
    for bad in ["Library", "Library, abc", "Library, 4.5", "Library, -3", ", 10",
                "Library, 99999999"]:
        stops, errors = parse_stops(bad)
        assert errors, f"expected an error for {bad!r}"
        assert stops == []


def test_parse_duplicate_names():
    _, errors = parse_stops("Library, 1\nlibrary, 2")
    assert any("duplicate" in e for e in errors)


def test_parse_too_many():
    text = "\n".join(f"Stop{i}, {i}" for i in range(31))
    assert any("Too many" in e for e in parse_stops(text)[1])


def test_parse_reports_all_errors():
    _, errors = parse_stops("A, x\nB, 2\nC")
    assert len(errors) == 2


# ---- helpers / rendering ---------------------------------------------------
def test_is_sorted_desc():
    assert is_sorted_desc(stops_from([]))
    assert is_sorted_desc(stops_from([5, 5, 3]))
    assert not is_sorted_desc(stops_from([3, 5]))


def test_random_and_sample_data():
    a, b = random_stops(8, seed=1), random_stops(8, seed=1)
    assert a == b and len(a) == 8
    assert len(random_stops(500)) <= 20
    assert parse_stops("\n".join(f"{s['name']}, {s['crowd']}" for s in a))[1] == []
    sample = load_sample_stops()
    assert len(sample) >= 5


def test_render_escapes_html():
    items = [{"name": "<script>x</script>", "crowd": 3}]
    html = render_frame({"items": items, "roles": ["idle"], "message": "m"}, 0, 1)
    assert "<script>" not in html


def test_render_ranking_text():
    ranked, _ = merge_sort_with_frames(stops_from([5, 9, 9]))
    text = render_ranking(ranked, 2)
    assert "tie" in text
    ranked, _ = merge_sort_with_frames(stops_from([5, 9, 1]))
    assert "S1" in render_ranking(ranked, 1)


# ---- step info, comparison counter and sound markers ------------------------

def test_frames_have_kinds_and_sound_values():
    _, frames = merge_sort_with_frames(stops_from([4, 2, 9, 1]))
    assert frames[0]["kind"] == "start" and frames[-1]["kind"] == "done"
    assert {f["kind"] for f in frames} <= {"start", "split", "compare", "place", "merged", "done"}
    for f in frames:
        if f["kind"] == "compare":
            assert len(f["sound"]) == 2      # the two crowds being compared
        if f["kind"] == "place":
            assert len(f["sound"]) == 1      # the crowd that was placed


def test_comparison_counter():
    _, frames = merge_sort_with_frames(stops_from([5, 3, 8, 1, 9, 2]))
    counts = [f["comparisons"] for f in frames]
    assert counts == sorted(counts)          # never goes down
    assert counts[-1] == sum(1 for f in frames if f["kind"] == "compare")
    _, frames = merge_sort_with_frames(stops_from([7]))
    assert frames[-1]["comparisons"] == 0    # nothing to compare


def test_recursion_levels():
    _, frames = merge_sort_with_frames(stops_from([1, 2, 3, 4]))
    splits = [f["depth"] for f in frames if f["kind"] == "split"]
    assert splits == [0, 1, 1]               # whole list, then each half


def test_tie_message_mentions_stability():
    _, frames = merge_sort_with_frames(stops_from([5, 5]))
    assert any("tie" in f["message"] and "stable" in f["message"] for f in frames)


def test_render_frame_has_sound_marker_and_counter():
    _, frames = merge_sort_with_frames(stops_from([4, 2, 9, 1]))
    compare = next(i for i, f in enumerate(frames) if f["kind"] == "compare")
    html = render_frame(frames[compare], compare, len(frames))
    assert 'class="sfx-marker"' in html and 'data-kind="compare"' in html
    assert "Comparisons so far" in html


def test_render_error_lists_problems_safely():
    html = render_error(["bad <b>line</b>", "another"])
    assert 'data-kind="error"' in html
    assert "<b>line</b>" not in html and "another" in html
    assert render_error(["x"]) != render_error(["x"])   # unique, so the sound replays


def test_render_ranking_reports_comparisons():
    ranked, frames = merge_sort_with_frames(stops_from([5, 9, 1, 3]))
    text = render_ranking(ranked, 2, frames[-1]["comparisons"])
    assert f"{frames[-1]['comparisons']} comparison" in text
