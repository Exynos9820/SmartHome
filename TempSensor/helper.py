import time
from dataclasses import dataclass

@dataclass
class TempSensorData:
    packet_counter: byte = 0
    battery_pct: byte = 0
    temperature: short = 0
    humidity: short = 0
    voltage_mv: short = 0
    timestamp: float = time.monotonic()
    sensor_id: str = "UNKNOWN"



def parse_temp_data(data: bytes, mac_adress: str) -> TempSensorData:
    i = 1
    parsed_data: TempSensorData = TempSensorData()
    parsed_data.sensor_id = mac_adress
    parsed_data.timestamp = time.monotonic()

    if len(data) < 2:
        return parsed_data

    while i < len(data):
        obj_id = data[i]
        i += 1

        # Packet Counter (ID 0x00) - 1 Byte unsigned char
        if obj_id == 0x00:
            if i + 1 <= len(data):
                parsed_data.packet_counter = data[i]
                i += 1

        # Battery Percent (ID 0x01) - 1 Byte, unsigned char
        elif obj_id == 0x01:
            if i + 1 <= len(data):
                parsed_data.battery_pct = data[i]
                i += 1

        # Temperature (ID 0x02) - 2 Bytes, signed short, scale 0.01
        elif obj_id == 0x02:
            if i + 2 <= len(data):
                val = int.from_bytes(data[i:i+2], byteorder='little', signed=True)
                parsed_data.temperature = round(val * 0.01, 2)
                i += 2

        # Humidity (ID 0x03) - 2 Bytes, unsigned short, scale 0.01
        elif obj_id == 0x03:
            if i + 2 <= len(data):
                val = int.from_bytes(data[i:i+2], byteorder='little', signed=False)
                parsed_data.humidity = round(val * 0.01, 2)
                i += 2

        # Battery Voltage (ID 0x0C) - 2 Bytes, unsigned short, scale 0.001 (V to mV)
        elif obj_id == 0x0C:
            if i + 2 <= len(data):
                val = int.from_bytes(data[i:i+2], byteorder='little', signed=False)
                parsed_data.voltage_mv = val
                i += 2
        else:
            break

    return parsed_data
