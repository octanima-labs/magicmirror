from pathlib import Path

import pytest

from magicmirror import deps
from magicmirror.cli import main


class FakeResponse:
    def __init__(self, content: bytes) -> None:
        self.content = content

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        return None

    def read(self) -> bytes:
        return self.content


def test_install_deps_downloads_and_overwrites_tool(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    tool_path = tmp_path / "tools" / "zipperzero.py"
    monkeypatch.setattr(deps, "TOOLS_DIR", tool_path.parent)
    monkeypatch.setattr(deps, "ZIPPERZERO_PATH", tool_path)
    monkeypatch.setattr(deps, "urlopen", lambda url: FakeResponse(b"new content\n"))
    tool_path.parent.mkdir()
    tool_path.write_text("old content\n", encoding="utf-8")

    assert deps.install_deps() == tool_path
    assert tool_path.read_text(encoding="utf-8") == "new content\n"


def test_cli_install_deps_prints_downloaded_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    tool_path = tmp_path / "tools" / "zipperzero.py"

    def fake_install_deps() -> Path:
        tool_path.parent.mkdir()
        tool_path.write_text("content\n", encoding="utf-8")
        return tool_path

    monkeypatch.setattr("magicmirror.cli.install_deps", fake_install_deps)

    assert main(["install-deps"]) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{tool_path}\n"
    assert captured.err == ""
    assert tool_path.exists()
