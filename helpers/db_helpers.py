import sqlite3
import threading
from typing import List

from temp_sensor.helper import TempSensorData

def create_tables_if_not_exist(db_connection: sqlite3.Connection):
    db_connection.execute("PRAGMA foreign_keys = ON")

    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS sensors (
            id   INTEGER PRIMARY KEY,
            mac  TEXT NOT NULL UNIQUE,
            name TEXT
        )
    """)
    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS tempsensor (
            timestamp   INTEGER NOT NULL,
            sensor_id   INTEGER NOT NULL REFERENCES sensors(id),
            temperature INTEGER,
            humidity    INTEGER,
            battery     INTEGER,
            PRIMARY KEY (sensor_id, timestamp)
        )
    """)

    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS tempsensor_min (
            timestamp   INTEGER NOT NULL,
            sensor_id   INTEGER NOT NULL REFERENCES sensors(id),
            temperature INTEGER,
            humidity    INTEGER,
            battery     INTEGER,
            PRIMARY KEY (sensor_id, timestamp)
        )
    """)

    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS tempsensor_hours (
            timestamp   INTEGER NOT NULL,
            sensor_id   INTEGER NOT NULL REFERENCES sensors(id),
            temperature INTEGER,
            humidity    INTEGER,
            battery     INTEGER,
            PRIMARY KEY (sensor_id, timestamp)
        )
    """)

    db_connection.execute("""
        CREATE TABLE IF NOT EXISTS tempsensor_days (
            timestamp   INTEGER NOT NULL,
            sensor_id   INTEGER NOT NULL REFERENCES sensors(id),
            temperature INTEGER,
            humidity    INTEGER,
            battery     INTEGER,
            PRIMARY KEY (sensor_id, timestamp)
        )
    """)

def flush(batch: List[TempSensorData], db_connection: sqlite3.Connection, lock: threading.Lock):
    # Func to flush already collected data
    if len(batch) == 0:
        return

    with lock:
        try:
            for e in batch:
                db_connection.execute(
                    "INSERT OR IGNORE INTO sensors (mac) VALUES (?)", (e.sensor_id,)
                )
                sensor_id = db_connection.execute(
                    "SELECT id FROM sensors WHERE mac = ?", (e.sensor_id,)
                ).fetchone()[0]
                db_connection.execute(
                    "INSERT OR IGNORE INTO tempsensor VALUES (?,?,?,?,?)",
                    (int(e.timestamp), sensor_id, e.temperature, e.humidity, e.battery)
                )
            db_connection.commit()
        except Exception:
            db_connection.rollback()
            raise

        batch.clear()
        print("Flash happened")


def organize_minutes_data(db_connection: sqlite3.Connection):
    pass
