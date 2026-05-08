
import serial
import json
import pandas as pd
from datetime import datetime

PORT = 'COM3'
BAUD = 19200
OUTPUT_FILE = "power_log.csv"
SAVE_INTERVAL = 10
MAX_ROWS = 100          # keep only the most recent rows in the CSV

ser = serial.Serial(PORT, BAUD, timeout=1)
data = []
row_count = 0

print(f"Listening on {PORT} at {BAUD} baud...")


def save_csv(rows):
    df = pd.DataFrame(rows)
    # Trim to last MAX_ROWS before writing
    if len(df) > MAX_ROWS:
        df = df.tail(MAX_ROWS).reset_index(drop=True)
    df.to_csv(OUTPUT_FILE, index=False)
    return df.to_dict(orient="records")  # return trimmed list


try:
    while True:
        raw = ser.readline()
        if not raw:
            continue

        line = raw.decode('utf-8', errors='ignore').strip()
        if not line.startswith('{'):
            print(f"  [SKIP] Not JSON: {line}")
            continue

        try:
            packet = json.loads(line)

            if packet.get("fault"):
                print(f"  [FAULT] {line}")

            data.append({
                "Timestamp":        datetime.now().strftime("%H:%M:%S"),
                "Voltage (V)":      packet.get("voltage"),
                "Current (A)":      packet.get("current"),
                "Power (W)":        packet.get("power"),
                "Temp (°C)":        packet.get("temp"),
                "Capacity (mAh)":   packet.get("mAh"),
                "Energy (Wh)":      packet.get("Wh"),
                "Remaining (min)":  packet.get("remaining"),
                "Fault":            packet.get("fault"),
            })
            row_count += 1

            print(
                f"[{row_count}] "
                f"{packet.get('voltage')}V | "
                f"{packet.get('current')}A | "
                f"{packet.get('power')}W | "
                f"{packet.get('temp')}°C | "
                f"{packet.get('remaining')} min left"
            )

            if row_count % SAVE_INTERVAL == 0:
                data = save_csv(data)          # replace in-memory list with trimmed version
                print(f"  -> Saved (trimmed to {MAX_ROWS}) to {OUTPUT_FILE}")

        except json.JSONDecodeError as e:
            print(f"  [BAD JSON] {e} | Raw: {line}")

except KeyboardInterrupt:
    print("\nStopped. Saving final data...")
    if data:
        save_csv(data)
        print(f"Saved to {OUTPUT_FILE}")
    ser.close()