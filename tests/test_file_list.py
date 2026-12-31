# File listing tests
# This file may be distributed under the terms of the GNU GPLv3 license.

from __future__ import annotations
import os
from pathlib import Path
from unittest.mock import Mock
import pytest

from moonraker.common import WebRequest
from moonraker.components.file_manager.file_manager import FileManager
from moonraker.eventloop import EventLoop
from moonraker.utils import ServerError


@pytest.fixture
def manager(tmp_path: Path) -> FileManager:
    # Exercise the file list without starting Klippy or a filesystem observer.
    fm = FileManager.__new__(FileManager)
    fm.server = Mock(error=ServerError)
    fm.file_paths = {"gcodes": str(tmp_path), "logs": str(tmp_path)}
    fm.full_access_roots = {"gcodes"}
    fm.reserved_paths = {}
    fm.add_reserved_path("private", tmp_path / "private", False)
    return fm


async def files(fm: FileManager, **args: object) -> list[dict]:
    fm.event_loop = EventLoop()
    return await fm._handle_filelist_request(WebRequest("/server/files/list", args))


@pytest.mark.asyncio
async def test_file_list(manager: FileManager, tmp_path: Path) -> None:
    assert await files(manager, sort="modified", limit=9) == []
    for name, seconds in [
        ("a.gcode", 4), ("Z.g", 3), ("sub/b.GCODE", 2), ("C.nc", 2),
        ("ignore.txt", 5), ("private/skip.gcode", 6),
    ]:
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"G28")
        os.utime(path, (seconds, seconds))

    original = await files(manager)
    assert [f["path"] for f in original] == ["a.gcode", "C.nc", "sub/b.GCODE", "Z.g"]
    assert await files(manager, limit=20) == original
    reverse = await files(manager, sort="path", order="desc", limit=2)
    assert reverse == original[::-1][:2]
    oldest = await files(manager, sort="modified")
    assert oldest == [original[1], original[2], original[3], original[0]]
    logs = await files(manager, root="logs", sort="modified", order="desc", limit=1)
    assert logs[0]["path"] == "ignore.txt"
    assert logs[0]["permissions"] == "r"

    manager.get_path_info = Mock(wraps=manager.get_path_info)
    newest = await files(manager, sort="modified", order="desc", limit="3")
    assert newest == [original[0], original[3], original[1]]
    assert manager.get_path_info.call_count == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("args", [
    {"sort": "unknown"}, {"order": "invalid"}, {"limit": 0}, {"limit": -1},
    {"limit": "bad"}, {"limit": None}, {"limit": 1.5}, {"limit": True},
])
async def test_invalid_file_args(manager: FileManager, args: dict) -> None:
    with pytest.raises(ServerError) as error:
        await files(manager, **args)
    assert error.value.status_code == 400


@pytest.mark.asyncio
async def test_files_changed_during_scan(manager: FileManager, tmp_path: Path) -> None:
    for i in range(3):
        path = tmp_path / f"{i}.gcode"
        path.touch()
        os.utime(path, (i, i))
    get_info = manager.get_path_info

    def change_file(path: str, root: str) -> dict:
        if path.endswith("2.gcode"):
            os.unlink(path)
        elif path.endswith("1.gcode"):
            os.utime(path, (0, 0))
        return get_info(path, root)

    manager.get_path_info = Mock(side_effect=change_file)
    result = await files(manager, sort="modified", order="desc", limit=3)
    assert [f["path"] for f in result] == ["0.gcode", "1.gcode"]
