import subprocess
from pathlib import Path
import zipfile

import pytest
from PIL import Image

from magicmirror import ai_backends
from magicmirror import enhancement
from magicmirror.cli import main


def test_build_realesrgan_command_includes_options(tmp_path: Path) -> None:
    executable = tmp_path / "realesrgan-ncnn-vulkan"
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    (model_dir / "realesrgan-x4plus.param").write_text("param", encoding="utf-8")
    (model_dir / "realesrgan-x4plus.bin").write_bytes(b"bin")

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


def test_build_waifu2x_command_includes_supported_options(tmp_path: Path) -> None:
    executable = tmp_path / "waifu2x-ncnn-vulkan"
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"
    model_dir = tmp_path / "models-upconv_7_anime_style_art_rgb"
    model_dir.mkdir()

    assert enhancement._build_waifu2x_command(
        executable,
        source,
        dest,
        ai_scale=2,
        ai_model="anime",
        tile=128,
    ) == [
        str(executable),
        "-i",
        str(source),
        "-o",
        str(dest),
        "-s",
        "2",
        "-m",
        str(model_dir),
        "-t",
        "128",
    ]


def test_build_waifu2x_command_rejects_unknown_model(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unsupported waifu2x model: missing"):
        enhancement._build_waifu2x_command(
            tmp_path / "waifu2x-ncnn-vulkan",
            tmp_path / "source.png",
            tmp_path / "dest.png",
            ai_model="missing",
        )


def test_build_waifu2x_command_rejects_missing_model_dir(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Rerun `magicmirror install-ai-backend waifu2x-ncnn-vulkan`"):
        enhancement._build_waifu2x_command(
            tmp_path / "waifu2x-ncnn-vulkan",
            tmp_path / "source.png",
            tmp_path / "dest.png",
            ai_model="photo",
        )


def test_build_realesrgan_command_rejects_missing_model_files(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Rerun `magicmirror install-ai-backend realesrgan-ncnn-vulkan`"):
        enhancement._build_realesrgan_command(
            tmp_path / "realesrgan-ncnn-vulkan",
            tmp_path / "source.png",
            tmp_path / "dest.png",
            ai_model="realesrgan-x4plus",
        )


def test_build_realesrgan_command_rejects_unknown_model(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unsupported Real-ESRGAN model: missing"):
        enhancement._build_realesrgan_command(
            tmp_path / "realesrgan-ncnn-vulkan",
            tmp_path / "source.png",
            tmp_path / "dest.png",
            ai_model="missing",
        )


def test_build_swinir_command_uses_default_model_and_tile(tmp_path: Path) -> None:
    repo_dir = tmp_path / "tools" / "ai" / "swinir" / "repo"
    input_dir = tmp_path / "input"
    model = ai_backends.resolve_swinir_model(None)

    assert enhancement._build_swinir_command(repo_dir, input_dir, model, ai_scale=4, tile=64) == [
        str(tmp_path / "tools" / "ai" / "swinir" / "venv" / "bin" / "python"),
        str(repo_dir / "main_test_swinir.py"),
        "--task",
        "real_sr",
        "--scale",
        "4",
        "--model_path",
        str(tmp_path / "tools" / "ai" / "swinir" / "models" / model.filename),
        "--folder_lq",
        str(input_dir),
        "--tile",
        "64",
    ]


def test_build_swinir_command_rejects_unsupported_options(tmp_path: Path) -> None:
    repo_dir = tmp_path / "tools" / "ai" / "swinir" / "repo"
    input_dir = tmp_path / "input"
    model = ai_backends.resolve_swinir_model("real_sr_x2")

    with pytest.raises(ValueError, match="Unsupported SwinIR model"):
        ai_backends.resolve_swinir_model("other")
    with pytest.raises(ValueError, match="requires ai-scale 2"):
        enhancement._build_swinir_command(repo_dir, input_dir, model, ai_scale=4)


def test_build_swinir_command_uses_large_model_flag(tmp_path: Path) -> None:
    repo_dir = tmp_path / "tools" / "ai" / "swinir" / "repo"
    input_dir = tmp_path / "input"
    model = ai_backends.resolve_swinir_model("real_sr_x4_large")

    command = enhancement._build_swinir_command(repo_dir, input_dir, model)

    assert "--large_model" in command
    assert str(tmp_path / "tools" / "ai" / "swinir" / "models" / model.filename) in command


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
    model_dir = executable.parent / "models"
    model_dir.mkdir()
    (model_dir / "realesrgan-x4plus.param").write_text("param", encoding="utf-8")
    (model_dir / "realesrgan-x4plus.bin").write_bytes(b"bin")
    commands: list[list[str]] = []

    def fake_run(command: list[str], check: bool, cwd: Path) -> subprocess.CompletedProcess[str]:
        assert cwd == executable.parent
        commands.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(enhancement, "AI_TOOLS_DIR", tmp_path / "tools" / "ai")
    monkeypatch.setattr(enhancement.subprocess, "run", fake_run)

    assert enhancement.enhance(source, dest, ai_scale=2, ai_model="realesrgan-x4plus", tile=128) == dest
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
            "realesrgan-x4plus",
            "-t",
            "128",
        ]
    ]


def test_enhance_runs_waifu2x_backend(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"
    executable = tmp_path / "tools" / "ai" / "waifu2x-ncnn-vulkan" / "waifu2x-ncnn-vulkan"
    source.write_bytes(b"image")
    executable.parent.mkdir(parents=True)
    executable.write_text("binary", encoding="utf-8")
    model_dir = executable.parent / "models-cunet"
    model_dir.mkdir()
    commands: list[list[str]] = []

    def fake_run(command: list[str], check: bool, cwd: Path) -> subprocess.CompletedProcess[str]:
        assert check is True
        assert cwd == executable.parent
        commands.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(enhancement, "AI_TOOLS_DIR", tmp_path / "tools" / "ai")
    monkeypatch.setattr(enhancement.subprocess, "run", fake_run)

    assert enhancement.enhance(source, dest, backend="waifu2x-ncnn-vulkan", ai_scale=2, ai_model="cunet", tile=128) == dest
    assert commands == [
        [
            str(executable),
            "-i",
            str(source),
            "-o",
            str(dest),
            "-s",
            "2",
            "-m",
            str(model_dir),
            "-t",
            "128",
        ]
    ]


def test_enhance_runs_swinir_backend_and_copies_output(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"
    backend_dir = tmp_path / "tools" / "ai" / "swinir"
    repo_dir = backend_dir / "repo"
    python = backend_dir / "venv" / "bin" / "python"
    model = backend_dir / "models" / ai_backends.SWINIR_MODEL_NAME
    source.write_bytes(b"image")
    python.parent.mkdir(parents=True)
    python.write_text("python", encoding="utf-8")
    model.parent.mkdir(parents=True)
    model.write_bytes(b"model")
    repo_dir.mkdir(parents=True)
    (repo_dir / "main_test_swinir.py").write_text("script", encoding="utf-8")
    commands: list[list[str]] = []

    def fake_run(command: list[str], check: bool, cwd: Path) -> subprocess.CompletedProcess[str]:
        assert check is True
        assert cwd == repo_dir
        commands.append(command)
        input_dir = Path(command[command.index("--folder_lq") + 1])
        output = repo_dir / "results" / "swinir_real_sr_x4" / f"{(input_dir / source.name).stem}_SwinIR.png"
        output.parent.mkdir(parents=True)
        output.write_bytes(b"enhanced")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(enhancement, "AI_TOOLS_DIR", tmp_path / "tools" / "ai")
    monkeypatch.setattr(enhancement.subprocess, "run", fake_run)

    assert enhancement.enhance(source, dest, backend="swinir", tile=64) == dest

    assert dest.read_bytes() == b"enhanced"
    assert len(commands) == 1
    assert commands[0][:9] == [
        str(python),
        str(repo_dir / "main_test_swinir.py"),
        "--task",
        "real_sr",
        "--scale",
        "4",
        "--model_path",
        str(model),
        "--folder_lq",
    ]
    assert commands[0][-2:] == ["--tile", "64"]


def test_enhance_swinir_downloads_selected_missing_model(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"
    backend_dir = tmp_path / "tools" / "ai" / "swinir"
    repo_dir = backend_dir / "repo"
    python = backend_dir / "venv" / "bin" / "python"
    selected_model = ai_backends.resolve_swinir_model("real_sr_x2")
    source.write_bytes(b"image")
    python.parent.mkdir(parents=True)
    python.write_text("python", encoding="utf-8")
    repo_dir.mkdir(parents=True)
    (repo_dir / "main_test_swinir.py").write_text("script", encoding="utf-8")
    downloaded_urls: list[str] = []
    commands: list[list[str]] = []

    def fake_download(url: str, dest_path: Path) -> None:
        downloaded_urls.append(url)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        dest_path.write_bytes(b"model")

    def fake_run(command: list[str], check: bool, cwd: Path) -> subprocess.CompletedProcess[str]:
        assert check is True
        assert cwd == repo_dir
        commands.append(command)
        input_dir = Path(command[command.index("--folder_lq") + 1])
        output = repo_dir / "results" / selected_model.result_dir / f"{(input_dir / source.name).stem}_SwinIR.png"
        output.parent.mkdir(parents=True)
        output.write_bytes(b"enhanced-x2")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(enhancement, "AI_TOOLS_DIR", tmp_path / "tools" / "ai")
    monkeypatch.setattr(ai_backends, "_download", fake_download)
    monkeypatch.setattr(enhancement.subprocess, "run", fake_run)

    assert enhancement.enhance(source, dest, backend="swinir", ai_model="real_sr_x2", ai_scale=2) == dest

    assert downloaded_urls == [selected_model.url]
    assert (backend_dir / "models" / selected_model.filename).read_bytes() == b"model"
    assert dest.read_bytes() == b"enhanced-x2"
    assert commands[0][commands[0].index("--scale") + 1] == "2"
    assert commands[0][commands[0].index("--model_path") + 1] == str(backend_dir / "models" / selected_model.filename)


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


def test_enhance_rejects_unknown_backend(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"
    source.write_bytes(b"image")

    with pytest.raises(ValueError, match="Unsupported AI backend: missing"):
        enhancement.enhance(source, dest, backend="missing")


def test_enhance_missing_swinir_install_raises_clear_error(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source = tmp_path / "source.png"
    dest = tmp_path / "dest.png"
    source.write_bytes(b"image")
    monkeypatch.setattr(enhancement, "AI_TOOLS_DIR", tmp_path / "tools" / "ai")

    with pytest.raises(FileNotFoundError, match="SwinIR venv Python not found"):
        enhancement.enhance(source, dest, backend="swinir")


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


def test_cli_install_ai_backend_prints_output_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    install_path = tmp_path / "tools" / "ai" / "realesrgan-ncnn-vulkan"

    def fake_install_ai_backend(backend: str) -> Path:
        assert backend == "realesrgan-ncnn-vulkan"
        return install_path

    monkeypatch.setattr("magicmirror.cli.install_ai_backend", fake_install_ai_backend)

    assert main(["install-ai-backend", "realesrgan-ncnn-vulkan"]) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{install_path}\n"
    assert captured.err == ""


def test_cli_install_ai_backend_error_uses_argparse_error(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fake_install_ai_backend(backend: str) -> Path:
        raise ValueError(f"Unsupported AI backend: {backend}")

    monkeypatch.setattr("magicmirror.cli.install_ai_backend", fake_install_ai_backend)

    with pytest.raises(SystemExit) as exc_info:
        main(["install-ai-backend", "missing"])

    captured = capsys.readouterr()
    assert exc_info.value.code == 2
    assert "usage: magicmirror install-ai-backend" in captured.err
    assert "Unsupported AI backend: missing" in captured.err


@pytest.mark.parametrize(
    ("backend", "expected_asset"),
    [
        ("realesrgan-ncnn-vulkan", "realesrgan-ncnn-vulkan-20220424-ubuntu.zip"),
        ("waifu2x-ncnn-vulkan", "waifu2x-ncnn-vulkan-20250915-linux.zip"),
    ],
)
def test_install_ncnn_backend_extracts_archive_and_marks_executable(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    backend: str,
    expected_asset: str,
) -> None:
    tools_dir = tmp_path / "tools" / "ai"
    old_file = tools_dir / backend / "old.txt"
    old_file.parent.mkdir(parents=True)
    old_file.write_text("old", encoding="utf-8")
    downloaded_urls: list[str] = []

    def fake_download(url: str, dest: Path) -> None:
        downloaded_urls.append(url)
        with zipfile.ZipFile(dest, "w") as archive:
            archive.writestr(f"{backend}/README.txt", "backend")
            archive.writestr(f"{backend}/{backend}", "binary")

    monkeypatch.setattr(ai_backends, "AI_TOOLS_DIR", tools_dir)
    monkeypatch.setattr(ai_backends.sys, "platform", "linux")
    monkeypatch.setattr(ai_backends, "_download", fake_download)

    install_path = ai_backends.install_ai_backend(backend)
    executable = install_path / backend

    assert install_path == tools_dir / backend
    assert executable.exists()
    assert executable.stat().st_mode & 0o111
    assert not old_file.exists()
    assert len(downloaded_urls) == 1
    assert expected_asset in downloaded_urls[0]


def test_install_ai_backend_rejects_unknown_backend() -> None:
    with pytest.raises(ValueError, match="Unsupported AI backend: missing"):
        ai_backends.install_ai_backend("missing")


def test_install_swinir_creates_repo_model_and_local_venv(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    tools_dir = tmp_path / "tools" / "ai"
    commands: list[list[str]] = []

    def fake_download(url: str, dest: Path) -> None:
        if url == ai_backends.SWINIR_REPO_URL:
            with zipfile.ZipFile(dest, "w") as archive:
                archive.writestr("SwinIR-main/main_test_swinir.py", "script")
                archive.writestr("SwinIR-main/models/network_swinir.py", "model")
            return
        if url == ai_backends.SWINIR_MODEL_URL:
            dest.write_bytes(b"model")
            return
        raise AssertionError(f"unexpected url: {url}")

    class FakeEnvBuilder:
        def __init__(self, *, with_pip: bool) -> None:
            assert with_pip is True

        def create(self, env_dir: Path) -> None:
            python = ai_backends._venv_python(env_dir)
            python.parent.mkdir(parents=True)
            python.write_text("python", encoding="utf-8")

    def fake_run(command: list[str], check: bool) -> subprocess.CompletedProcess[str]:
        assert check is True
        commands.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(ai_backends, "AI_TOOLS_DIR", tools_dir)
    monkeypatch.setattr(ai_backends, "_download", fake_download)
    monkeypatch.setattr(ai_backends.venv, "EnvBuilder", FakeEnvBuilder)
    monkeypatch.setattr(ai_backends.subprocess, "run", fake_run)

    install_path = ai_backends.install_ai_backend("swinir")

    assert install_path == tools_dir / "swinir"
    assert (install_path / "repo" / "main_test_swinir.py").exists()
    assert (install_path / "models" / ai_backends.SWINIR_MODEL_NAME).read_bytes() == b"model"
    assert commands == [
        [
            str(install_path / "venv" / "bin" / "python"),
            "-m",
            "pip",
            "install",
            *ai_backends.SWINIR_PIP_PACKAGES,
        ]
    ]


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
