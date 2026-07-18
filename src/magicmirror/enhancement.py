import os
import shutil
import subprocess
from pathlib import Path
import tempfile

from magicmirror.ai_backends import SWINIR_BACKEND, SWINIR_MODEL_NAME, WAIFU2X_BACKEND


REALESRGAN_BACKEND = "realesrgan-ncnn-vulkan"
SUPPORTED_BACKENDS = (REALESRGAN_BACKEND, WAIFU2X_BACKEND, SWINIR_BACKEND)
AI_TOOLS_DIR = Path(__file__).parent / "tools" / "ai"


def enhance(
    source: str | Path,
    dest: str | Path,
    *,
    backend: str = REALESRGAN_BACKEND,
    ai_scale: int | None = None,
    ai_model: str | None = None,
    tile: int | None = None,
) -> Path:
    if backend not in SUPPORTED_BACKENDS:
        supported = ", ".join(SUPPORTED_BACKENDS)
        raise ValueError(f"Unsupported AI backend: {backend}. Supported backends: {supported}")

    source_path = Path(source)
    dest_path = Path(dest)
    if not source_path.exists():
        raise FileNotFoundError(source)
    if source_path.is_dir():
        raise ValueError("AI enhancement supports file sources only")

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    if backend == SWINIR_BACKEND:
        return _enhance_swinir(source_path, dest_path, ai_scale=ai_scale, ai_model=ai_model, tile=tile)

    executable = _backend_executable(backend)
    if backend == REALESRGAN_BACKEND:
        command = _build_realesrgan_command(
            executable,
            source_path,
            dest_path,
            ai_scale=ai_scale,
            ai_model=ai_model,
            tile=tile,
        )
    else:
        command = _build_waifu2x_command(
            executable,
            source_path,
            dest_path,
            ai_scale=ai_scale,
            ai_model=ai_model,
            tile=tile,
        )

    try:
        subprocess.run(command, check=True, cwd=executable.parent)
    except subprocess.CalledProcessError as error:
        raise ValueError(f"AI enhancement failed for {source_path} -> {dest_path}: {error}") from error

    return dest_path


def _enhance_swinir(
    source: Path,
    dest: Path,
    *,
    ai_scale: int | None = None,
    ai_model: str | None = None,
    tile: int | None = None,
) -> Path:
    repo_dir = _swinir_repo_dir()
    with tempfile.TemporaryDirectory() as temp_name:
        input_dir = Path(temp_name) / "input"
        input_dir.mkdir()
        input_path = input_dir / source.name
        shutil.copy2(source, input_path)

        output_path = _swinir_output_path(repo_dir, input_path)
        if output_path.exists():
            output_path.unlink()

        command = _build_swinir_command(
            repo_dir,
            input_dir,
            ai_scale=ai_scale,
            ai_model=ai_model,
            tile=tile,
        )
        try:
            subprocess.run(command, check=True, cwd=repo_dir)
        except subprocess.CalledProcessError as error:
            raise ValueError(f"AI enhancement failed for {source} -> {dest}: {error}") from error

        if not output_path.exists():
            raise FileNotFoundError(f"SwinIR output not found: {output_path}")
        shutil.copy2(output_path, dest)

    return dest


def install_ai_backend(backend: str) -> Path:
    from magicmirror.ai_backends import install_ai_backend as _install_ai_backend

    return _install_ai_backend(backend)


def _backend_executable(backend: str) -> Path:
    backend_dir = AI_TOOLS_DIR / backend
    executable_name = f"{backend}.exe" if os.name == "nt" else backend
    executable = backend_dir / executable_name
    if executable.exists():
        return executable

    raise FileNotFoundError(
        f"AI backend executable not found: {executable}. "
        f"Install it under {backend_dir} or run `magicmirror install-ai-backend {backend}` when available."
    )


def _swinir_repo_dir() -> Path:
    backend_dir = AI_TOOLS_DIR / SWINIR_BACKEND
    repo_dir = backend_dir / "repo"
    python = _swinir_python(backend_dir)
    model_path = backend_dir / "models" / SWINIR_MODEL_NAME
    script = repo_dir / "main_test_swinir.py"

    if not python.exists():
        raise FileNotFoundError(
            f"SwinIR venv Python not found: {python}. Run `magicmirror install-ai-backend {SWINIR_BACKEND}`."
        )
    if not script.exists():
        raise FileNotFoundError(
            f"SwinIR script not found: {script}. Run `magicmirror install-ai-backend {SWINIR_BACKEND}`."
        )
    if not model_path.exists():
        raise FileNotFoundError(
            f"SwinIR model not found: {model_path}. Run `magicmirror install-ai-backend {SWINIR_BACKEND}`."
        )
    return repo_dir


def _swinir_python(backend_dir: Path) -> Path:
    if os.name == "nt":
        return backend_dir / "venv" / "Scripts" / "python.exe"
    return backend_dir / "venv" / "bin" / "python"


def _swinir_output_path(repo_dir: Path, input_path: Path) -> Path:
    return repo_dir / "results" / "swinir_real_sr_x4" / f"{input_path.stem}_SwinIR.png"


def _build_realesrgan_command(
    executable: Path,
    source: Path,
    dest: Path,
    *,
    ai_scale: int | None = None,
    ai_model: str | None = None,
    tile: int | None = None,
) -> list[str]:
    command = [str(executable), "-i", str(source), "-o", str(dest)]
    if ai_scale is not None:
        if ai_scale <= 0:
            raise ValueError("ai-scale must be greater than 0")
        command.extend(["-s", str(ai_scale)])
    if ai_model is not None:
        command.extend(["-n", ai_model])
    if tile is not None:
        if tile < 0:
            raise ValueError("tile must be greater than or equal to 0")
        command.extend(["-t", str(tile)])
    return command


def _build_waifu2x_command(
    executable: Path,
    source: Path,
    dest: Path,
    *,
    ai_scale: int | None = None,
    ai_model: str | None = None,
    tile: int | None = None,
) -> list[str]:
    if ai_model is not None:
        raise ValueError("ai-model is only supported for realesrgan-ncnn-vulkan")

    command = [str(executable), "-i", str(source), "-o", str(dest)]
    if ai_scale is not None:
        if ai_scale <= 0:
            raise ValueError("ai-scale must be greater than 0")
        command.extend(["-s", str(ai_scale)])
    if tile is not None:
        if tile < 0:
            raise ValueError("tile must be greater than or equal to 0")
        command.extend(["-t", str(tile)])
    return command


def _build_swinir_command(
    repo_dir: Path,
    input_dir: Path,
    *,
    ai_scale: int | None = None,
    ai_model: str | None = None,
    tile: int | None = None,
) -> list[str]:
    if ai_model is not None:
        raise ValueError("ai-model is only supported for realesrgan-ncnn-vulkan")
    if ai_scale not in (None, 4):
        raise ValueError("swinir currently supports only ai-scale 4")
    if tile is not None and tile < 0:
        raise ValueError("tile must be greater than or equal to 0")

    backend_dir = repo_dir.parent
    command = [
        str(_swinir_python(backend_dir)),
        str(repo_dir / "main_test_swinir.py"),
        "--task",
        "real_sr",
        "--scale",
        "4",
        "--model_path",
        str(backend_dir / "models" / SWINIR_MODEL_NAME),
        "--folder_lq",
        str(input_dir),
    ]
    if tile is not None:
        command.extend(["--tile", str(tile)])
    return command
