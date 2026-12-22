"""Central settings, loaded from the repo-root .env (plus optional env overrides)."""
import os
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

_missing = [k for k in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB") if not os.getenv(k)]
if _missing:
    raise RuntimeError(f"Missing in .env ({ROOT / '.env'}): {', '.join(_missing)}")

DATABASE_URL = "postgresql://{user}:{password}@{host}:{port}/{db}".format(
    user=quote(os.environ["POSTGRES_USER"], safe=""),
    password=quote(os.environ["POSTGRES_PASSWORD"], safe=""),
    host=os.getenv("POSTGRES_HOST", "localhost"),
    port=os.getenv("POSTGRES_PORT", "5432"),
    db=quote(os.environ["POSTGRES_DB"], safe=""),
)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "qwen2.5:7b")
SPIDER_DIR = Path(os.getenv("SPIDER_DIR", ROOT / "data" / "spider_data"))
