# Unit tests for file metadata processing
#
# This file may be distributed under the terms of the GNU GPLv3 license.
from __future__ import annotations
import pytest
from moonraker.components.file_manager.file_manager import MetadataStorage


@pytest.mark.asyncio
async def test_valid_pending_metadata_is_removed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    storage = MetadataStorage.__new__(MetadataStorage)
    storage.metadata = {}
    storage.pending_requests = {}
    storage.busy = True
    path_info = {"size": 100, "modified": 123.0}
    first = storage.parse_metadata("first.gcode", path_info)
    second = storage.parse_metadata("second.gcode", path_info)
    # Metadata becomes valid while the requests are queued.
    storage.metadata = {
        "first.gcode": dict(path_info),
        "second.gcode": dict(path_info),
    }
    original_set = first.set

    def set_once() -> None:
        # Fail on a repeated iteration instead of blocking the event loop.
        assert not first.is_set(), "completed request is still queued"
        original_set()

    monkeypatch.setattr(first, "set", set_once)
    await storage._process_metadata_update()
    assert first.is_set()
    assert second.is_set()
    assert not storage.pending_requests
    assert not storage.busy
