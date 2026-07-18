import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib import request
import venv
import zipfile


REALESRGAN_BACKEND = "realesrgan-ncnn-vulkan"
WAIFU2X_BACKEND = "waifu2x-ncnn-vulkan"
SWINIR_BACKEND = "swinir"
SUPPORTED_BACKENDS = (REALESRGAN_BACKEND, WAIFU2X_BACKEND, SWINIR_BACKEND)

AI_TOOLS_DIR = Path(__file__).parent / "tools" / "ai"

REALESRGAN_URLS = {
    "linux": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-ubuntu.zip",
    "macos": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-macos.zip",
    "windows": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip",
}
WAIFU2X_URLS = {
    "linux": "https://github.com/nihui/waifu2x-ncnn-vulkan/releases/download/20250915/waifu2x-ncnn-vulkan-20250915-linux.zip",
    "macos": "https://github.com/nihui/waifu2x-ncnn-vulkan/releases/download/20250915/waifu2x-ncnn-vulkan-20250915-macos.zip",
    "windows": "https://github.com/nihui/waifu2x-ncnn-vulkan/releases/download/20250915/waifu2x-ncnn-vulkan-20250915-windows.zip",
}
SWINIR_COMMIT = "6545850fbf8df298df73d81f3e8cba638787c8bd"
SWINIR_REPO_URL = f"https://github.com/JingyunLiang/SwinIR/archive/{SWINIR_COMMIT}.zip"
SWINIR_MODEL_NAME = "003_realSR_BSRGAN_DFO_s64w8_SwinIR-M_x4_GAN.pth"
SWINIR_MODEL_URL = f"https://github.com/JingyunLiang/SwinIR/releases/download/v0.0/{SWINIR_MODEL_NAME}"
SWINIR_PIP_PACKAGES = ("torch", "numpy", "opencv-python", "timm", "requests")


def install_ai_backend(backend: str) -> Path:
    if backend == REALESRGAN_BACKEND:
        return _install_ncnn_backend(REALESRGAN_BACKEND, REALESRGAN_URLS)
    if backend == WAIFU2X_BACKEND:
        return _install_ncnn_backend(WAIFU2X_BACKEND, WAIFU2X_URLS)
    if backend == SWINIR_BACKEND:
        return _install_swinir()

    supported = ", ".join(SUPPORTED_BACKENDS)
    raise ValueError(f"Unsupported AI backend: {backend}. Supported backends: {supported}")


def _install_ncnn_backend(backend: str, urls: dict[str, str]) -> Path:
    platform_key = _platform_key()
    backend_dir = AI_TOOLS_DIR / backend
    archive_url = urls[platform_key]

    with tempfile.TemporaryDirectory() as temp_name:
        temp_dir = Path(temp_name)
        archive_path = temp_dir / f"{backend}.zip"
        extracted_dir = temp_dir / "extracted"
        _download(archive_url, archive_path)
        _extract_zip(archive_path, extracted_dir)

        _reset_dir(backend_dir)
        _copy_extracted_root(extracted_dir, backend_dir)

    executable = backend_dir / _executable_name(backend)
    if not executable.exists():
        raise FileNotFoundError(f"Installed backend executable not found: {executable}")
    _make_executable(executable)
    return backend_dir


def _install_swinir() -> Path:
    backend_dir = AI_TOOLS_DIR / SWINIR_BACKEND
    repo_dir = backend_dir / "repo"
    models_dir = backend_dir / "models"
    venv_dir = backend_dir / "venv"

    with tempfile.TemporaryDirectory() as temp_name:
        temp_dir = Path(temp_name)
        repo_archive = temp_dir / "swinir.zip"
        extracted_dir = temp_dir / "extracted"
        model_path = temp_dir / SWINIR_MODEL_NAME

        _download(SWINIR_REPO_URL, repo_archive)
        _download(SWINIR_MODEL_URL, model_path)
        _extract_zip(repo_archive, extracted_dir)

        _reset_dir(backend_dir)
        _copy_extracted_root(extracted_dir, repo_dir)
        models_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(model_path, models_dir / SWINIR_MODEL_NAME)

    venv.EnvBuilder(with_pip=True).create(venv_dir)
    subprocess.run(
        [str(_venv_python(venv_dir)), "-m", "pip", "install", *SWINIR_PIP_PACKAGES],
        check=True,
    )
    return backend_dir


def _download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    request.urlretrieve(url, dest)  # noqa: S310


def _extract_zip(archive_path: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    dest_root = dest.resolve()
    with zipfile.ZipFile(archive_path) as archive:
        for member in archive.infolist():
            member_path = (dest / member.filename).resolve()
            if not member_path.is_relative_to(dest_root):
                raise ValueError(f"Unsafe archive path: {member.filename}")
        archive.extractall(dest)


def _copy_extracted_root(source: Path, dest: Path) -> None:
    roots = [path for path in source.iterdir()]
    root = roots[0] if len(roots) == 1 and roots[0].is_dir() else source
    dest.mkdir(parents=True, exist_ok=True)
    for item in root.iterdir():
        target = dest / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)


def _reset_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True)


def _platform_key() -> str:
    if sys.platform.startswith("linux"):
        return "linux"
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("win"):
        return "windows"
    raise ValueError(f"Unsupported platform for AI backend install: {sys.platform}")


def _executable_name(backend: str) -> str:
    return f"{backend}.exe" if os.name == "nt" else backend


def _make_executable(path: Path) -> None:
    if os.name == "nt":
        return
    path.chmod(path.stat().st_mode | 0o755)


def _venv_python(venv_dir: Path) -> Path:
    if os.name == "nt":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"
