from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

APP_DIR = ROOT_DIR / "app"

ASSETS_DIR = APP_DIR / "assets"
PROMPTS_DIR = ROOT_DIR / "prompts"
STYLES_DIR = ROOT_DIR / "styles"
SESSIONS_DIR = ROOT_DIR / "carousel_sessions"

WORKFLOWS_DIR = APP_DIR / "generation" / "comfyui" / "workflows"

def to_relative(path: str | Path) -> str:
    return Path(path).resolve().relative_to(ROOT_DIR).as_posix()

def to_absolute(path: str | Path) -> Path:
    return (ROOT_DIR / path).resolve()