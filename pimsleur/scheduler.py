"""Pimsleur-style *graduated interval recall* scheduling.

Each card is shown several times. The interval before a card comes back grows
after every showing, and other cards are slotted into those gaps. The result is
an interleaved order: you meet a few new phrases, then an earlier one resurfaces
just as you are about to forget it.

The algorithm is a deterministic event scheduler:

* New cards are introduced one at a time, in file order, whenever nothing is due.
* When a card is shown, its next showing is scheduled ``gaps[k]`` slots ahead,
  where ``k`` is how many times it has been shown so far (so the gap grows).
* A min-heap keyed on the due slot decides what plays next; ties break by
  insertion order, which keeps the whole thing reproducible.
"""

from __future__ import annotations

import heapq
from typing import List, Optional

DEFAULT_BASE_GAP = 3


def default_gaps(repetitions: int) -> List[int]:
    """Geometric gap profile of length ``repetitions - 1``: 3, 6, 12, 24, ...

    The first repeat comes soon; later ones are spaced progressively further
    apart, which is the essence of graduated interval recall.
    """
    if repetitions <= 1:
        return []
    return [DEFAULT_BASE_GAP * (2**i) for i in range(repetitions - 1)]


def build_schedule(
    num_cards: int,
    repetitions: int = 3,
    gaps: Optional[List[int]] = None,
) -> List[int]:
    """Return the order in which card indices should be presented.

    Args:
        num_cards: How many distinct cards there are.
        repetitions: How many times each card is heard.
        gaps: Optional explicit gap profile. Must have at least
            ``repetitions - 1`` entries. Defaults to :func:`default_gaps`.

    Returns:
        A list of card indices (values in ``range(num_cards)``); each index
        appears exactly ``repetitions`` times.
    """
    if repetitions < 1:
        raise ValueError(f"repetitions must be >= 1, got {repetitions}")
    if num_cards <= 0:
        return []

    if gaps is None:
        gaps = default_gaps(repetitions)
    if len(gaps) < repetitions - 1:
        raise ValueError(
            f"need at least {repetitions - 1} gaps for {repetitions} repetitions, got {len(gaps)}"
        )

    result: List[int] = []
    # Heap entries: (due_slot, insertion_seq, card_index, times_shown)
    heap: List[tuple] = []
    seq = 0
    next_new = 0
    slot = 0

    while next_new < num_cards or heap:
        if heap and heap[0][0] <= slot:
            _, _, idx, shown = heapq.heappop(heap)
        elif next_new < num_cards:
            idx, shown = next_new, 0
            next_new += 1
        else:
            # Nothing new left and nothing due yet: jump forward to the next due slot.
            slot = heap[0][0]
            continue

        result.append(idx)
        shown += 1
        if shown < repetitions:
            heapq.heappush(heap, (slot + gaps[shown - 1], seq, idx, shown))
            seq += 1
        slot += 1

    return result
