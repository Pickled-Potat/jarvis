import pytest

from jarvis.tools import filesystem


async def test_filesystem_refuses_to_delete_workspace_root(monkeypatch, tmp_path):
    monkeypatch.setattr(filesystem, "ROOT", tmp_path.resolve())

    result = await filesystem.run({"action": "delete", "path": "."})

    assert result == {"error": "refusing to delete the workspace root"}


async def test_filesystem_refuses_to_move_workspace_root(monkeypatch, tmp_path):
    monkeypatch.setattr(filesystem, "ROOT", tmp_path.resolve())

    result = await filesystem.run(
        {"action": "move", "src": ".", "dst": "renamed-workspace"}
    )

    assert result == {"error": "refusing to move the workspace root"}


async def test_filesystem_rejects_workspace_escape(monkeypatch, tmp_path):
    monkeypatch.setattr(filesystem, "ROOT", tmp_path.resolve())

    with pytest.raises(RuntimeError, match="Path escapes workspace"):
        await filesystem.run({"action": "read", "path": "../outside.txt"})
