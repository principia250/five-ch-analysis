from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
DB_PATH = DATA_DIR / "five-ch.sqlite"
DATA_JSON_PATH = REPO_ROOT / "data.json"
CONFIG_DIR = REPO_ROOT / "config"
NORMALIZE_RULES_PATH = CONFIG_DIR / "normalize_rules.tsv"
USER_DICT_PATH = CONFIG_DIR / "user_dict.csv"
STOP_TERMS_PATH = CONFIG_DIR / "stop_terms.txt"
STOP_GENERIC_PATH = CONFIG_DIR / "stop_generic.txt"

SUBBACK_URL = "https://medaka.5ch.io/prog/subback.html"
KAKO_URL = "https://medaka.5ch.io/prog/kako/kako0000.html"
KAKO_SNAPSHOT_PATH = DATA_DIR / "kako_snapshot.json"
THREAD_BASE_URL = "https://medaka.5ch.io/test/read.cgi/prog/{thread_id}"

MAX_SAVED_RES_NO = 1000


def thread_url(thread_id: str, suffix: str) -> str:
    base = THREAD_BASE_URL.format(thread_id=thread_id)
    return f"{base}/{suffix}" if suffix else base

USER_AGENT = "five-ch-analysis/0.1 (+https://github.com/five-ch-analysis)"
REQUEST_DELAY_SEC = 2.0

FETCH_STEPS = ("l50", "l500", "")