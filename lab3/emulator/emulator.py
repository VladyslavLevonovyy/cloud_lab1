
import os
import time
import random
import logging
import threading
import requests
from datetime import datetime, timezone


API_URL = os.getenv(
    "API_URL",
    "https://rhghntp5g3.execute-api.eu-north-1.amazonaws.com/sensors"
)

API_KEY = os.getenv("API_KEY")

SENSORS = [
    {
        "sensor_id": "sensor-temperature-001",
        "sensor_type": "temperature",
        "unit": "C",
        "min": -10,
        "max": 35,
        "interval_ms": int(os.getenv("SENSOR_TEMPERATURE_INTERVAL_MS", "20"))
    },
    {
        "sensor_id": "sensor-humidity-001",
        "sensor_type": "humidity",
        "unit": "%",
        "min": 20,
        "max": 80,
        "interval_ms": int(os.getenv("SENSOR_HUMIDITY_INTERVAL_MS", "50"))
    },
    {
        "sensor_id": "sensor-illumination-001",
        "sensor_type": "illumination",
        "unit": "lux",
        "min": 100,
        "max": 100000,
        "interval_ms": int(os.getenv("SENSOR_ILLUMINATION_INTERVAL_MS", "100"))
    }
]

LOCATION = {
    "lat": 49.8397,
    "lon": 24.0297
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)

stop_event = threading.Event()
stats_lock = threading.Lock()

sent_count = 0
error_count = 0


def create_measurement(sensor):
    return {
        "sensor_id": sensor["sensor_id"],
        "sensor_type": sensor["sensor_type"],
        "value": round(
            random.uniform(sensor["min"], sensor["max"]), 2
        ),
        "unit": sensor["unit"],
        "location": LOCATION,
        "measured_at": datetime.now(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    }


def send_measurement(measurement):
    global sent_count, error_count

    headers = {
        "x-api-key": API_KEY
    }

    try:
        response = requests.post(
            API_URL,
            json=measurement,
            headers=headers,
            timeout=5
        )

        response.raise_for_status()
        result = response.json()

        with stats_lock:
            sent_count += 1

        logging.info(
            "Sent %s: value=%s %s, message_id=%s",
            measurement["sensor_id"],
            measurement["value"],
            measurement["unit"],
            result.get("message_id", "unknown")
        )

    except requests.RequestException as error:
        with stats_lock:
            error_count += 1

        logging.error(
            "Failed to send %s: %s",
            measurement["sensor_id"],
            error
        )


def sensor_worker(sensor):
    interval = sensor["interval_ms"] / 1000

    logging.info(
        "Started %s with interval %s ms",
        sensor["sensor_id"],
        sensor["interval_ms"]
    )

    while not stop_event.is_set():
        start_time = time.monotonic()

        measurement = create_measurement(sensor)
        send_measurement(measurement)

        elapsed = time.monotonic() - start_time
        wait_time = max(0, interval - elapsed)

        stop_event.wait(wait_time)


def log_statistics():
    with stats_lock:
        logging.info(
            "Statistics: successfully sent=%s, errors=%s",
            sent_count,
            error_count
        )


def main():
    if not API_KEY:
        raise ValueError("API_KEY environment variable is required")

    for sensor in SENSORS:
        if not 20 <= sensor["interval_ms"] <= 100:
            raise ValueError(
                "Every sensor interval must be between 20 and 100 ms"
            )

    logging.info("Starting IoT sensor emulator")
    logging.info("API endpoint: %s", API_URL)

    threads = []

    for sensor in SENSORS:
        thread = threading.Thread(
            target=sensor_worker,
            args=(sensor,),
            daemon=True
        )
        threads.append(thread)
        thread.start()

    try:
        while not stop_event.wait(10):
            log_statistics()

    except KeyboardInterrupt:
        logging.info("Stopping sensor emulator")

    finally:
        stop_event.set()

        for thread in threads:
            thread.join()

        log_statistics()
        logging.info("Sensor emulator stopped")


if __name__ == "__main__":
    main()
