from pathlib import Path
import os
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")
DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

APP_NAME = "PathoInsight"
APP_TAGLINE = "Smart pathology lab operations & analytics"
DEFAULT_ADMIN_EMAIL = os.getenv("PATHOINSIGHT_ADMIN_EMAIL", "akashkushwaha63062@gmail.com")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(DATA_DIR / 'pathoinsight.db').as_posix()}")
