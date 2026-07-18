from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType
from urllib.request import urlopen


ZIPPERZERO_URL = "https://github.com/octanima-labs/codepills/raw/refs/heads/main/python/zipperzero.py"
TOOLS_DIR = Path(__file__).parent / "tools"
ZIPPERZERO_PATH = TOOLS_DIR / "zipperzero.py"


def install_deps() -> Path:
    TOOLS_DIR.mkdir(parents=True, exist_ok=True)
    with urlopen(ZIPPERZERO_URL) as response:
        ZIPPERZERO_PATH.write_bytes(response.read())
    return ZIPPERZERO_PATH


def ensure_zipperzero() -> Path:
    if not ZIPPERZERO_PATH.exists():
        return install_deps()
    return ZIPPERZERO_PATH


def load_zipperzero() -> ModuleType:
    path = ensure_zipperzero()
    spec = spec_from_file_location("magicmirror._tools.zipperzero", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load zipperzero helper from {path}")

    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
