import json
import os
import subprocess
import sys
import time
from datetime import date
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "processed" / "ml"
PREDICTIONS_FILE = DATA_DIR / "live_predictions.json"
LOCK_FILE = DATA_DIR / ".auto_refresh.lock"
ATTEMPT_FILE = DATA_DIR / ".last_auto_refresh_attempt"


def _predictions_are_current(today):
    try:
        with PREDICTIONS_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)

        predictions = data.get("predictions", [])
        total = int(data.get("total_cities", 0))
        successful = int(data.get("successful_predictions", 0))

        return (
            total == 50
            and successful == 50
            and len(predictions) == 50
            and len({p.get("city") for p in predictions}) == 50
            and all(p.get("prediction_date") == today for p in predictions)
        )
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return False


def ensure_fresh_predictions():
    today = date.today().isoformat()
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if _predictions_are_current(today):
        return "CURRENT", "Today's ML predictions are ready."

    # Avoid duplicate attempts during Streamlit reruns.
    try:
        if ATTEMPT_FILE.exists():
            if ATTEMPT_FILE.read_text(encoding="utf-8").strip() == today:
                return "STALE", "Today's automatic refresh was already attempted."
    except OSError:
        pass

    # Acquire a shared lock across Streamlit sessions.
    try:
        fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode("ascii"))
        os.close(fd)
    except FileExistsError:
        try:
            if time.time() - LOCK_FILE.stat().st_mtime > 1800:
                LOCK_FILE.unlink()
                return "RETRY", "An old refresh lock was cleared. Reopen the app."
        except OSError:
            pass
        return "RUNNING", "ML predictions are being refreshed."

    try:
        if _predictions_are_current(today):
            return "CURRENT", "Today's ML predictions are ready."

        ATTEMPT_FILE.write_text(today, encoding="utf-8")

        old_predictions = (
            PREDICTIONS_FILE.read_bytes()
            if PREDICTIONS_FILE.exists()
            else None
        )

        commands = [
            (
                "Weather data collection",
                [sys.executable, "-m", "src.ml.live_weather_collector"],
                1200,
            ),
            (
                "ML prediction generation",
                [sys.executable, "-m", "src.ml.weather_predictor"],
                600,
            ),
        ]

        for label, command, timeout in commands:
            result = subprocess.run(
                command,
                cwd=BASE_DIR,
                capture_output=True,
                text=True,
                encoding="utf-8",
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                timeout=timeout,
            )

            if result.returncode != 0:
                raise RuntimeError(
                    f"{label} failed: {result.stderr[-1500:]}"
                )

        if not _predictions_are_current(today):
            raise RuntimeError(
                "The prediction file did not contain valid predictions "
                "for all 50 cities for today."
            )

        return "UPDATED", "Fresh ML predictions generated successfully."

    except Exception as exc:
        if old_predictions is not None:
            temp_file = PREDICTIONS_FILE.with_suffix(".backup.tmp")
            temp_file.write_bytes(old_predictions)
            temp_file.replace(PREDICTIONS_FILE)

        return "FAILED", f"Automatic ML refresh failed: {exc}"

    finally:
        try:
            LOCK_FILE.unlink(missing_ok=True)
        except OSError:
            pass
