from dataclasses import dataclass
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
SWINIR_RELEASE_URL = "https://github.com/JingyunLiang/SwinIR/releases/download/v0.0"
SWINIR_MODEL_NAME = "003_realSR_BSRGAN_DFO_s64w8_SwinIR-M_x4_GAN.pth"
SWINIR_MODEL_URL = f"{SWINIR_RELEASE_URL}/{SWINIR_MODEL_NAME}"
SWINIR_PIP_PACKAGES = ("torch", "numpy", "opencv-python", "timm", "requests")
REALESRGAN_MODELS = (
    "realesrgan-x4plus",
    "realesrnet-x4plus",
    "realesrgan-x4plus-anime",
    "realesr-animevideov3",
)
WAIFU2X_MODELS = {
    "cunet": "models-cunet",
    "anime": "models-upconv_7_anime_style_art_rgb",
    "photo": "models-upconv_7_photo",
}
DEFAULT_SWINIR_MODEL = "real_sr_x4"


@dataclass(frozen=True)
class SwinIRModel:
    filename: str
    scale: int
    large_model: bool = False

    @property
    def url(self) -> str:
        return f"{SWINIR_RELEASE_URL}/{self.filename}"

    @property
    def result_dir(self) -> str:
        suffix = "_large" if self.large_model else ""
        return f"swinir_real_sr_x{self.scale}{suffix}"


SWINIR_MODELS = {
    "real_sr_x2": SwinIRModel("003_realSR_BSRGAN_DFO_s64w8_SwinIR-M_x2_GAN.pth", 2),
    DEFAULT_SWINIR_MODEL: SwinIRModel(SWINIR_MODEL_NAME, 4),
    "real_sr_x4_large": SwinIRModel("003_realSR_BSRGAN_DFOWMFC_s64w8_SwinIR-L_x4_GAN.pth", 4, True),
}


def install_ai_backend(backend: str) -> Path:
    if backend == REALESRGAN_BACKEND:
        return _install_ncnn_backend(REALESRGAN_BACKEND, REALESRGAN_URLS)
    if backend == WAIFU2X_BACKEND:
        return _install_ncnn_backend(WAIFU2X_BACKEND, WAIFU2X_URLS)
    if backend == SWINIR_BACKEND:
        return _install_swinir()

    supported = ", ".join(SUPPORTED_BACKENDS)
    raise ValueError(f"Unsupported AI backend: {backend}. Supported backends: {supported}")


def ensure_realesrgan_model(backend_dir: Path, model_name: str) -> str:
    if model_name not in REALESRGAN_MODELS:
        supported = ", ".join(REALESRGAN_MODELS)
        raise ValueError(f"Unsupported Real-ESRGAN model: {model_name}. Supported models: {supported}")

    model_dir = backend_dir / "models"
    missing = [path for path in (model_dir / f"{model_name}.param", model_dir / f"{model_name}.bin") if not path.exists()]
    if missing:
        missing_paths = ", ".join(str(path) for path in missing)
        raise FileNotFoundError(
            f"Real-ESRGAN model files not found for {model_name}: {missing_paths}. "
            f"Rerun `magicmirror install-ai-backend {REALESRGAN_BACKEND}`."
        )
    return model_name


def ensure_waifu2x_model(backend_dir: Path, model_name: str) -> Path:
    try:
        model_dir_name = WAIFU2X_MODELS[model_name]
    except KeyError as error:
        supported = ", ".join(WAIFU2X_MODELS)
        raise ValueError(f"Unsupported waifu2x model: {model_name}. Supported models: {supported}") from error

    model_dir = backend_dir / model_dir_name
    if not model_dir.is_dir():
        raise FileNotFoundError(
            f"waifu2x model directory not found for {model_name}: {model_dir}. "
            f"Rerun `magicmirror install-ai-backend {WAIFU2X_BACKEND}`."
        )
    return model_dir


def resolve_swinir_model(model_name: str | None) -> SwinIRModel:
    selected = DEFAULT_SWINIR_MODEL if model_name is None else model_name
    try:
        return SWINIR_MODELS[selected]
    except KeyError as error:
        supported = ", ".join(SWINIR_MODELS)
        raise ValueError(f"Unsupported SwinIR model: {selected}. Supported models: {supported}") from error


def ensure_swinir_model(backend_dir: Path, model_name: str | None) -> SwinIRModel:
    model = resolve_swinir_model(model_name)
    model_path = backend_dir / "models" / model.filename
    if not model_path.exists():
        _download(model.url, model_path)
    return model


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
