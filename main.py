from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
import pandas as pd
import os

app = FastAPI()

CSV_FILE = "power_log.csv"
HTML_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates", "dashboard.html")

# In-memory continuous log — never trimmed, accumulates every new row seen
_continuous_log: list = []
_last_seen_key = None   # (Timestamp, Voltage) fingerprint to detect new rows


def _read_csv():
    if not os.path.exists(CSV_FILE):
        return None
    try:
        df = pd.read_csv(CSV_FILE)
        return df if not df.empty else None
    except Exception:
        return None


@app.get("/", response_class=HTMLResponse)
async def index():
    with open(HTML_FILE, "r", encoding="utf-8") as f:
        html = f.read()
    return HTMLResponse(content=html)


@app.get("/api/latest")
async def get_latest():
    global _last_seen_key, _continuous_log

    df = _read_csv()
    if df is None:
        return JSONResponse({"new": False})

    row = df.iloc[-1]
    key = (str(row.get("Timestamp")), str(row.get("Voltage (V)")))

    if key == _last_seen_key:
        return JSONResponse({"new": False})

    _last_seen_key = key
    record = {k: (None if pd.isna(v) else v) for k, v in row.to_dict().items()}
    _continuous_log.append(record)

    return JSONResponse({"new": True, "data": record})


@app.get("/api/log")
async def get_log():
    return JSONResponse(list(reversed(_continuous_log)))