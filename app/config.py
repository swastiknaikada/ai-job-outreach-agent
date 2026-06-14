"""Central config: env loading, user profile, defaults."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DEFAULT_PROVIDER = os.getenv("LLM_PROVIDER", "opencode")
DEFAULT_MODEL = os.getenv("OPENCODE_MODEL", "deepseek-v4-flash-free")
OPENCODE_BASE_URL = "https://opencode.ai/zen/v1"
DAILY_EMAIL_CAP = int(os.getenv("DAILY_EMAIL_CAP", "50"))
DEMO_RECIPIENT = os.getenv("DEMO_RECIPIENT", "").strip()

RESUMES_DIR = ROOT / "resumes"
OUTPUT_DIR = ROOT / "output"

# Filled by the user via .env; blank-safe.
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "").strip()
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "").strip()

# Generic profile — user edits in README setup. No real personal data committed.
USER_PROFILE = {
    "name": os.getenv("PROFILE_NAME", "Your Name"),
    "email": os.getenv("PROFILE_EMAIL", "you@example.com"),
    "phone": os.getenv("PROFILE_PHONE", "+00-0000000000"),
    "location": os.getenv("PROFILE_LOCATION", "Your City"),
}
