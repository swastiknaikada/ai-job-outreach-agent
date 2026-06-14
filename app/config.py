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

# Hunt-loop bounds. The graph re-scrapes up to MAX_SCRAPE_ROUNDS times chasing
# the email target; recursion limit is sized from the worst-case pool so a
# fully-emailless pool still terminates cleanly instead of raising.
MAX_SCRAPE_ROUNDS = int(os.getenv("MAX_SCRAPE_ROUNDS", "4"))
POOL_SIZE_HINT = int(os.getenv("POOL_SIZE_HINT", "120"))
GRAPH_RECURSION_LIMIT = (POOL_SIZE_HINT * (MAX_SCRAPE_ROUNDS + 1) * 3) + 50

APIFY_READY = bool(os.getenv("APIFY_TOKEN_1", "").strip() or os.getenv("APIFY_TOKEN", "").strip())

RESUMES_DIR = ROOT / "resumes"
OUTPUT_DIR = ROOT / "output"

# Filled by the user via .env; blank-safe.
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS", "").strip()
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "").strip()

# Generic profile — user edits in README setup. No real personal data committed.
USER_PROFILE = {
    "name": os.getenv("PROFILE_NAME", "[Your Name]"),
    "email": os.getenv("PROFILE_EMAIL", "[your.email@example.com]"),
    "phone": os.getenv("PROFILE_PHONE", "[+1-0000000000]"),
    "location": os.getenv("PROFILE_LOCATION", "[Your City]"),
}
