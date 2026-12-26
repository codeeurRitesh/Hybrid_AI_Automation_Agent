
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

WORKSPACE = (BASE_DIR / os.getenv(
    "AGENT_WORKSPACE", "workspace"
)).resolve()

REPORTS_DIR = BASE_DIR / "reports"

WORKSPACE.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

APINEX_API_KEY = os.getenv("APINEX_API_KEY", "")
APINEX_BASE_URL = os.getenv(
    "APINEX_BASE_URL", "https://api.apinex.bond/v1"
)
APINEX_MODEL = os.getenv(
    "APINEX_MODEL", "free/gpt-6-luna"
)

LOCAL_MODEL = os.getenv("LOCAL_MODEL", "qwen3:4b")
LOCAL_BASE_URL = "http://localhost:11434/v1"

MAX_TOOL_ROUNDS = 5
MAX_FILE_SIZE = 2 * 1024 * 1024

