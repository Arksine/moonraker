# Unit tests for G-code estimated print time parsing
#
# This file may be distributed under the terms of the GNU GPLv3 license.
from __future__ import annotations

import pytest
from moonraker.components.file_manager.metadata import PrusaSlicer


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        (
            "; estimated printing time = {print_time}\n"
            "; estimated printing time (normal mode) = 1h 2m 3s\n",
            3723.0,
        ),
        ("; estimated printing time = {print_time}\n", None),
        (
            "; estimated printing time = unknown\n"
            "; estimated printing time (normal mode) = 42s\n",
            42.0,
        ),
        (
            "; estimated printing time (normal mode) = 1d 2h 3m 4s\n"
            "; estimated printing time (silent mode) = 2d\n",
            93784.0,
        ),
        ("; estimated printing time = unknown\n", None),
        ("; layer_height = 0.2\n", None),
        ("; estimated printing time (normal mode) = 0s\n", 0.0),
    ],
)
def test_parse_estimated_time(data: str, expected: float | None) -> None:
    slicer = PrusaSlicer("test.gcode", len(data), data)
    assert slicer.parse_estimated_time() == expected
