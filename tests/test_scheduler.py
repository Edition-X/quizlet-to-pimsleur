"""Tests for the Pimsleur graduated-interval-recall scheduler.

The scheduler decides the *order* in which cards are presented. Each card is
shown ``repetitions`` times, and the gap before a card reappears grows each time
(graduated interval recall), with other cards interleaved in between so you are
forced to recall rather than parrot.
"""

from collections import Counter

import pytest

from pimsleur.scheduler import build_schedule, default_gaps

# --- default_gaps ----------------------------------------------------------


def test_default_gaps_length_is_repetitions_minus_one():
    assert len(default_gaps(3)) == 2
    assert len(default_gaps(5)) == 4


def test_default_gaps_are_strictly_increasing_and_positive():
    gaps = default_gaps(5)
    assert all(g > 0 for g in gaps)
    assert all(b > a for a, b in zip(gaps, gaps[1:])), gaps


def test_default_gaps_for_one_repetition_is_empty():
    assert default_gaps(1) == []


# --- exact, deterministic sequences ---------------------------------------


def test_single_card_repeats_itself():
    # With one card there is nothing to interleave, so it simply repeats.
    assert build_schedule(1, repetitions=3, gaps=[2, 4]) == [0, 0, 0]


def test_two_cards_interleave():
    assert build_schedule(2, repetitions=2, gaps=[2]) == [0, 1, 0, 1]


def test_three_cards_known_sequence():
    # Hand-computed expected ordering for a fixed gap profile.
    assert build_schedule(3, repetitions=3, gaps=[2, 4]) == [0, 1, 0, 1, 2, 0, 2, 1, 2]


def test_one_repetition_is_just_each_card_once_in_order():
    assert build_schedule(4, repetitions=1) == [0, 1, 2, 3]


# --- invariants over a larger deck ----------------------------------------


@pytest.mark.parametrize("n", [2, 3, 5, 10, 25])
def test_every_card_appears_exactly_repetitions_times(n):
    schedule = build_schedule(n, repetitions=3)
    counts = Counter(schedule)
    assert set(counts) == set(range(n))
    assert all(c == 3 for c in counts.values())
    assert len(schedule) == n * 3


@pytest.mark.parametrize("n", [2, 3, 5, 10, 25])
def test_no_card_appears_twice_in_a_row(n):
    schedule = build_schedule(n, repetitions=3)
    assert all(a != b for a, b in zip(schedule, schedule[1:]))


def test_gaps_between_repeats_are_graduated():
    # For each card, the distance between successive appearances should not shrink.
    schedule = build_schedule(3, repetitions=3, gaps=[2, 4])
    for card in set(schedule):
        positions = [i for i, c in enumerate(schedule) if c == card]
        diffs = [b - a for a, b in zip(positions, positions[1:])]
        assert all(b >= a for a, b in zip(diffs, diffs[1:])), (card, positions)


def test_schedule_is_deterministic():
    assert build_schedule(12, repetitions=4) == build_schedule(12, repetitions=4)


def test_all_cards_get_introduced():
    schedule = build_schedule(8, repetitions=3)
    assert set(schedule) == set(range(8))


# --- edge cases ------------------------------------------------------------


def test_zero_cards_returns_empty():
    assert build_schedule(0, repetitions=3) == []


def test_negative_cards_returns_empty():
    assert build_schedule(-5, repetitions=3) == []


def test_repetitions_below_one_is_rejected():
    with pytest.raises(ValueError):
        build_schedule(5, repetitions=0)


def test_too_few_gaps_is_rejected():
    with pytest.raises(ValueError):
        build_schedule(5, repetitions=3, gaps=[2])  # needs 2 gaps, given 1
