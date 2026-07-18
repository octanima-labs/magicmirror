import subprocess
from pathlib import Path

import pytest
from PIL import Image

from magicmirror import enhancement
from magicmirror.cli import main


def test_build_realesrgan_command_includes_options(tmp_path: Path) -> None:
    executable = tmp_path / "realesrgan-ncnn-vulkan"
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"

    assert enhancement._build_realesrgan_command(
        executable,
        source,
        dest,
        ai_scale=4,
        ai_model="realesrgan-x4plus",
        tile=400,
    ) == [
        str(executable),
        "-i",
        str(source),
        "-o",
        str(dest),
        "-s",
        "4",
        "-n",
        "realesrgan-x4plus",
        "-t",
        "400",
    ]


def test_enhance_runs_realesrgan_backend(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"
    executable = tmp_path / "tools" / "ai" / "realesrgan-ncnn-vulkan" / "realesrgan-ncnn-vulkan"
    source.write_bytes(b"image")
    executable.parent.mkdir(parents=True)
    executable.write_text("binary", encoding="utf-8")
    commands: list[list[str]] = []

    def fake_run(command: list[str], check: bool, cwd: Path) -> subprocess.CompletedProcess[str]:
        assert cwd == executable.parent
        commands.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(enhancement, "AI_TOOLS_DIR", tmp_path / "tools" / "ai")
    monkeypatch.setattr(enhancement.subprocess, "run", fake_run)

    assert enhancement.enhance(source, dest, ai_scale=2, ai_model="model", tile=128) == dest
    assert commands == [
        [
            str(executable),
            "-i",
            str(source),
            "-o",
            str(dest),
            "-s",
            "2",
            "-n",
            "model",
            "-t",
            "128",
        ]
    ]


def test_enhance_missing_backend_raises_clear_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"
    source.write_bytes(b"image")
    monkeypatch.setattr(enhancement, "AI_TOOLS_DIR", tmp_path / "tools" / "ai")

    with pytest.raises(FileNotFoundError, match="AI backend executable not found"):
        enhancement.enhance(source, dest)


def test_enhance_rejects_directories(tmp_path: Path) -> None:
    source = tmp_path / "source"
    dest = tmp_path / "dest.png"
    source.mkdir()

    with pytest.raises(ValueError, match="file sources only"):
        enhancement.enhance(source, dest)


def test_cli_enhance_prints_output_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"
    calls: list[tuple[str, str, str, int, str, int]] = []

    def fake_enhance(
        source_arg: str,
        dest_arg: str,
        *,
        backend: str,
        ai_scale: int | None,
        ai_model: str | None,
        tile: int | None,
    ) -> Path:
        assert ai_scale is not None
        assert ai_model is not None
        assert tile is not None
        calls.append((source_arg, dest_arg, backend, ai_scale, ai_model, tile))
        return Path(dest_arg)

    monkeypatch.setattr("magicmirror.cli.enhance", fake_enhance)

    assert main(
        [
            "enhance",
            str(source),
            str(dest),
            "--ai-scale",
            "4",
            "--ai-model",
            "realesrgan-x4plus",
            "--tile",
            "400",
        ]
    ) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{dest}\n"
    assert captured.err == ""
    assert calls == [(str(source), str(dest), "realesrgan-ncnn-vulkan", 4, "realesrgan-x4plus", 400)]


def test_cli_enhance_missing_backend_uses_argparse_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"

    def fake_enhance(*args: object, **kwargs: object) -> Path:
        raise FileNotFoundError("AI backend executable not found: missing")

    monkeypatch.setattr("magicmirror.cli.enhance", fake_enhance)

    with pytest.raises(SystemExit) as exc_info:
        main(["enhance", str(source), str(dest)])

    captured = capsys.readouterr()
    assert exc_info.value.code == 2
    assert "usage: magicmirror enhance" in captured.err
    assert "AI backend executable not found" in captured.err


def test_cli_install_ai_backend_stub_uses_argparse_error(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["install-ai-backend", "realesrgan-ncnn-vulkan"])

    captured = capsys.readouterr()
    assert exc_info.value.code == 2
    assert "usage: magicmirror install-ai-backend" in captured.err
    assert "not implemented yet" in captured.err


def test_cli_convert_path_still_works(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.jpg"
    Image.new("RGB", (1, 1), color=(255, 0, 0)).save(source, "PNG")

    assert main([str(source), str(dest)]) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{dest}\n"
