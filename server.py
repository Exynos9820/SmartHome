import sqlite3
import threading
import time
import traceback
import asyncio
from fastapi import FastAPI
from fastapi.responses import FileResponse
from bleak import BleakScanner
from typing import Dict


from TempSensor.helper import parse_temp_data, TempSensorData
from contextlib import asynccontextmanager

TARGET_MAC = "A4:C1:38:43:0D:F4"

current: TempSensorData = TempSensorData()

batch: list[TempSensorData] = []

lock = threading.Lock()

db_connection: sqlite3.Connection = sqlite3.connect("smarthome.db", check_same_thread=False)

cursor: sqlite3.Cursor = db_connection.cursor()
cursor.execute("""
    CREATE TABLE IF NOT EXISTS tempsensor (
        timestamp INTEGER NOT NULL,
        sensor_id TEXT NOT NULL,
        temperature INTEGER,
        humidity INTEGER,
        battery INTEGER,
        voltage_mv INTEGER,
        PRIMARY KEY(timestamp, sensor_id)
    )
""")

async def periodic_flash():
    last_flush = time.monotonic()
    while True:
        await asyncio.sleep(30)
        sleep_time = time.monotonic() - last_flush
        if sleep_time >= 300 or len(batch) >= 30:
            try:
                flush()
                last_flush = time.monotonic()
            except Exception:
                traceback.print_exc()


def flush():
    # Func to flush already collected data
    global lock
    global batch

    if len(batch) == 0:
        return

    with lock:
        for e in batch:
            db_connection.execute(
                "INSERT INTO tempsensor VALUES (?,?,?,?,?,?)",
                (int(e.timestamp), e.sensor_id, e.temperature, e.humidity, e.battery_pct, e.voltage_mv)
            )
        db_connection.commit()
        batch.clear()
        print("Flash happened")






def detection_callback(device, advertising_data):
    if device.address.lower() == TARGET_MAC.lower():
        for uuid, data in advertising_data.service_data.items():
            if "fcd2" in uuid.lower():
                parsed = parse_temp_data(data, TARGET_MAC)
                if parsed.temperature != 0:
                    global current
                    current = parsed
                else:
                    continue

                global lock
                with lock:
                    global batch
                    batch.append(parsed)
                    print(f"Batch size is {len(batch)}")

                # Only print if we actually parsed meaningful weather/power data
                print("\n=== XIAOMI BLE SENSOR DATA ===")
                print(f"Temperature: {parsed.temperature} °C")
                print(f"Humidity   : {parsed.humidity} %")
                print(f"Battery    : {parsed.voltage_mv} mV")
                print(f"Capacity   : {parsed.battery_pct}%")
                print("==============================")



@asynccontextmanager
async def lifespan(app: FastAPI):
    scanner = BleakScanner(detection_callback=detection_callback)
    await scanner.start()
    task = asyncio.create_task(periodic_flash())
    yield
    # If exit - flush the data
    task.cancel()
    flush()
    await scanner.stop()
    db_connection.close()


app = FastAPI(lifespan=lifespan)


@app.get("/api/data")
def data():
    global lock
    with lock:
        query = """
            SELECT * FROM tempsensor
            WHERE timestamp = (
            SELECT MAX(timestamp) FROM tempsensor
            )
            LIMIT 1
        """
        db_connection.row_factory = sqlite3.Row
        entry = db_connection.execute(query).fetchone()
        return dict(entry)

@app.get("/")
def index():
    return FileResponse("index.html")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
