import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "processed" / "imd"
IMD_FILE = DATA_DIR / "district_warnings.json"
LOCK_FILE = DATA_DIR / ".auto_refresh.lock"
ATTEMPT_FILE = DATA_DIR / ".last_auto_refresh_attempt"

IST = ZoneInfo("Asia/Kolkata")
MAX_DATA_AGE = timedelta(hours=6)
RETRY_INTERVAL = timedelta(minutes=30)


def _data_is_fresh():
    try:
        data = json.loads(IMD_FILE.read_text(encoding="utf-8"))
        collected_at = datetime.fromisoformat(data["collected_at"])

        if collected_at.tzinfo is None:
            return False

        age = datetime.now(IST) - collected_at.astimezone(IST)

        return timedelta(0) <= age <= MAX_DATA_AGE

    except (OSError, ValueError, KeyError, TypeError):
        return False


def ensure_fresh_imd_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(IST)

    if _data_is_fresh():
        return "CURRENT", "Official IMD data is fresh."

    try:
        if ATTEMPT_FILE.exists():
            last_attempt = datetime.fromisoformat(
                ATTEMPT_FILE.read_text(encoding="utf-8").strip()
            )
            if now - last_attempt < RETRY_INTERVAL:
                return "STALE", "Recent IMD refresh attempted; retaining available data."
    except (OSError, ValueError):
        pass

    try:
        fd = os.open(
            str(LOCK_FILE),
            os.O_CREAT | os.O_EXCL | os.O_WRONLY
        )
        os.write(fd, str(os.getpid()).encode("ascii"))
        os.close(fd)

    except FileExistsError:
        try:
            if time.time() - LOCK_FILE.stat().st_mtime > 1800:
                LOCK_FILE.unlink()
                return "RETRY", "An old IMD refresh lock was cleared. Reopen the app."
        except OSError:
            pass

        return "RUNNING", "Official IMD data is being refreshed."

    try:
        if _data_is_fresh():
            return "CURRENT", "Official IMD data is fresh."

        ATTEMPT_FILE.write_text(now.isoformat(), encoding="utf-8")

        result = subprocess.run(
            [sys.executable, "-m", "src.alerts.imd_collector"],
            cwd=BASE_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            timeout=300,
        )

        if result.returncode != 0:
            raise RuntimeError(result.stderr[-1500:] or result.stdout[-1500:])

        if not _data_is_fresh():
            raise RuntimeError(
                "Collector finished, but the saved IMD data is not fresh."
            )

        return "UPDATED", "Official IMD district warnings refreshed successfully."

    except Exception as exc:
        return "FAILED", f"IMD refresh failed; previous data was preserved. {exc}"

    finally:
        try:
            LOCK_FILE.unlink(missing_ok=True)
        except OSError:
            pass
