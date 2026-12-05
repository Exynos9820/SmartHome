import asyncio
import sqlite3
import threading
import time
import traceback
from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from bleak import BleakScanner
from typing import Dict, Optional, Union

from fastapi.staticfiles import StaticFiles

from helpers.db_helpers import create_tables_if_not_exist, flush
from helpers.host_info import get_stats as get_stats_host
from temp_sensor.helper import parse_temp_data, TempSensorData
from contextlib import asynccontextmanager, closing

TARGET_MAC = "A4:C1:38:43:0D:F4"

first_data: Optional[TempSensorData] = None
last_data: Optional[TempSensorData] = None

batch: list[TempSensorData] = []

lock = threading.Lock()

db_connection: sqlite3.Connection = sqlite3.connect("smarthome.db", check_same_thread=False)
create_tables_if_not_exist(db_connection)

cursor: sqlite3.Cursor = db_connection.cursor()


async def periodic_flash():
    last_flush = time.monotonic()
    while True:
        await asyncio.sleep(30)
        sleep_time = time.monotonic() - last_flush
        if sleep_time >= 300 or len(batch) >= 30:
            try:
                flush(batch, db_connection, lock)
                last_flush = time.monotonic()
            except Exception:
                traceback.print_exc()


def detection_callback(device, advertising_data):
    if device.address.lower() == TARGET_MAC.lower():
        for uuid, data in advertising_data.service_data.items():
            if "fcd2" in uuid.lower():
                parsed = parse_temp_data(data, TARGET_MAC)
                if parsed.temperature != 0:
                    global last_data
                    last_data = parsed
                else:
                    continue

                global lock
                with lock:
                    global batch
                    batch.append(parsed)


@asynccontextmanager
async def lifespan(app: FastAPI):
    scanner = BleakScanner(detection_callback=detection_callback)
    await scanner.start()
    task = asyncio.create_task(periodic_flash())
    yield
    # If exit - flush the data
    task.cancel()
    flush(batch, db_connection, lock)
    await scanner.stop()
    db_connection.close()


app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/api/history")
def history(minutes: int = Query(60, ge=1)):
    cutoff = int(time.time() - minutes * 60)

    with closing(sqlite3.connect("smarthome.db")) as c:
        c.row_factory = sqlite3.Row
        rows = c.execute(
            "SELECT * FROM tempsensor WHERE timestamp >= ? ORDER BY timestamp",
            (cutoff,),
        ).fetchall()

    return [dict(row) for row in rows]

@app.get("/api/host_health")
def host_health():
    return get_stats_host()

@app.get("/api/battery_prediction")
def battery_prediction():
    global first_data
    if not first_data:
        with closing(sqlite3.connect("smarthome.db")) as c:
            c.row_factory = sqlite3.Row
            row = dict(c.execute(
                "SELECT * FROM tempsensor ORDER BY timestamp LIMIT 1"
            ).fetchone())
            first_data = TempSensorData(
                battery=row["battery"],
                temperature=row["temperature"],
                sensor_id=row["sensor_id"],
                humidity=row["humidity"],
                timestamp=row["timestamp"],
            )
    if not last_data or first_data.battery - last_data.battery <= 0:
        return {"prediction_days" : "UNKNOWN"}

    battery_diff = first_data.battery - last_data.battery
    time_diff = last_data.timestamp - first_data.timestamp
    prediction = (100 / battery_diff) * time_diff / 60 / 60 / 24
    return {"prediction_days" : prediction}


@app.get("/api/last_data")
def last():
    if last_data:
        return last_data

    # if there is no data, then we need to read from DB...
    with closing(sqlite3.connect("smarthome.db")) as c:
        c.row_factory = sqlite3.Row
        row = c.execute(
            "SELECT timestamp, temperature FROM tempsensor ORDER BY timestamp DESC LIMIT 1"
        ).fetchone()
    return dict(row) if row else {}

@app.get("/")
def index():
    return FileResponse("static/index.html")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
