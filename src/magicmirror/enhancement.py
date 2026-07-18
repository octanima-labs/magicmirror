import os
import subprocess
from pathlib import Path


REALESRGAN_BACKEND = "realesrgan-ncnn-vulkan"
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
    if backend != REALESRGAN_BACKEND:
        raise ValueError(f"Unsupported AI backend: {backend}")

    source_path = Path(source)
    dest_path = Path(dest)
    if not source_path.exists():
        raise FileNotFoundError(source)
    if source_path.is_dir():
        raise ValueError("AI enhancement supports file sources only")

    executable = _backend_executable(backend)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    command = _build_realesrgan_command(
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
