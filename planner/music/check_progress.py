"""How far a "what is still to do" check has got, for the build-all bar.

Before an analysis measures its first title it looks every title up, a stat
per file: seconds over a big library, minutes on a USB stick. Marcel
2026-12-06: the librosa and MERT/Chroma steps said nothing all that time.
"""
from collections.abc import Callable, Iterator, Sequence

CHECK_EVERY = 50


def reporting_check[T](items: Sequence[T],
                       scan_cb: Callable[[int, int], None] | None) -> Iterator[T]:
    """`items` one by one, telling `scan_cb(checked, of)` at the start, every
    `CHECK_EVERY` items and at the end. No callback: just the items."""
    if scan_cb is None:
        yield from items
        return
    total = len(items)
    scan_cb(0, total)
    for i, item in enumerate(items, 1):
        yield item
        if i % CHECK_EVERY == 0 and i < total:
            scan_cb(i, total)
    if total:
        scan_cb(total, total)
