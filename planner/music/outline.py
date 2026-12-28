"""A title's waveform outline, as it is measured, stored and drawn."""
from typing import NamedTuple


class Outline(NamedTuple):
    """The outline in both kinds, one value 0..1 per slice, each kind scaled
    to its own loudest slice."""
    average: list[float]
    peaks: list[float]
