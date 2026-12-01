
import json
import os
import logging
import boto3
import pymysql
from botocore.exceptions import ClientError
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)

secrets_client = boto3.client("secretsmanager")
dynamodb = boto3.resource("dynamodb")
raw_table = dynamodb.Table(os.environ["RAW_TABLE_NAME"])

db_connection = None

DB_SECRET_ARN = os.environ["DB_SECRET_ARN"]
DB_NAME = os.environ["DB_NAME"]
DB_HOST = os.environ["DB_HOST"]

SENSOR_RULES = {
    "temperature": {"unit": "C", "min": -40, "max": 85},
    "humidity": {"unit": "%", "min": 0, "max": 100},
    "illumination": {"unit": "lux", "min": 0, "max": 200000}
}


def save_raw_message(record):
    message = json.loads(record["body"])

    if not isinstance(message, dict):
        raise ValueError("Invalid message format")

    sensor_id = message.get("sensor_id")
    measured_at = message.get("measured_at")

    if not isinstance(sensor_id, str) or not sensor_id.strip():
        raise ValueError("Invalid sensor_id")

    if not isinstance(measured_at, str):
        raise ValueError("Invalid measured_at")

    measured_time = datetime.fromisoformat(
        measured_at.replace("Z", "+00:00")
    )

    if measured_time.tzinfo is None:
        raise ValueError("Measurement time must include timezone")

    measured_time = measured_time.astimezone(timezone.utc)

    normalized_time = measured_time.isoformat(
        timespec="microseconds"
    ).replace("+00:00", "Z")

    item = {
        "sensor_id": sensor_id,
        "measured_at": normalized_time,
        "message_id": record["messageId"],
        "received_at": datetime.now(timezone.utc).isoformat(),
        "raw_payload": record["body"]
    }

    try:
        raw_table.put_item(
            Item=item,
            ConditionExpression="attribute_not_exists(sensor_id)"
        )

        logger.info(
            "Raw measurement from sensor %s saved to DynamoDB",
            sensor_id
        )

    except ClientError as error:
        error_code = error.response["Error"]["Code"]

        if error_code == "ConditionalCheckFailedException":
            logger.info(
                "Raw measurement from sensor %s already exists",
                sensor_id
            )
        else:
            raise


def get_db_connection():
    global db_connection

    if db_connection is not None:
        db_connection.ping(reconnect=True)
        return db_connection

    secret = secrets_client.get_secret_value(
        SecretId=DB_SECRET_ARN
    )
    credentials = json.loads(secret["SecretString"])

    db_connection = pymysql.connect(
        host=DB_HOST,
        user=credentials["username"],
        password=credentials["password"],
        database=DB_NAME,
        port=int(credentials.get("port", 3306)),
        connect_timeout=5,
        autocommit=True,
        charset="utf8mb4"
    )

    with db_connection.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS measurements (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                sensor_id VARCHAR(100) NOT NULL,
                sensor_type VARCHAR(30) NOT NULL,
                value DOUBLE NOT NULL,
                unit VARCHAR(20) NOT NULL,
                lat DOUBLE NOT NULL,
                lon DOUBLE NOT NULL,
                measured_at DATETIME(6) NOT NULL,
                is_anomaly BOOLEAN NOT NULL DEFAULT FALSE,
                UNIQUE KEY uq_sensor_measurement (sensor_id, measured_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        )

    return db_connection


def process_measurement(message):
    sensor_id = message["sensor_id"]
    sensor_type = message["sensor_type"]
    value = message["value"]
    unit = message["unit"]
    location = message["location"]
    measured_at = message["measured_at"]

    if not isinstance(sensor_id, str) or not sensor_id.strip():
        raise ValueError("Invalid sensor_id")

    if sensor_type not in SENSOR_RULES:
        raise ValueError("Unknown sensor_type")

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Invalid measurement value")

    if not isinstance(location, dict):
        raise ValueError("Invalid location")

    lat = location["lat"]
    lon = location["lon"]

    if not isinstance(lat, (int, float)) or not -90 <= lat <= 90:
        raise ValueError("Invalid latitude")

    if not isinstance(lon, (int, float)) or not -180 <= lon <= 180:
        raise ValueError("Invalid longitude")

    rule = SENSOR_RULES[sensor_type]

    if unit != rule["unit"]:
        raise ValueError("Invalid measurement unit")

    if not isinstance(measured_at, str):
        raise ValueError("Invalid measured_at")

    measured_time = datetime.fromisoformat(
        measured_at.replace("Z", "+00:00")
    )

    if measured_time.tzinfo is None:
        raise ValueError("Measurement time must include timezone")

    measured_time = measured_time.astimezone(timezone.utc)
    measured_time = measured_time.replace(tzinfo=None)

    is_anomaly = not rule["min"] <= value <= rule["max"]

    connection = get_db_connection()

    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT IGNORE INTO measurements
            (sensor_id, sensor_type, value, unit, lat, lon,
             measured_at, is_anomaly)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                sensor_id,
                sensor_type,
                value,
                unit,
                lat,
                lon,
                measured_time,
                is_anomaly
            )
        )

    logger.info(
        "Processed sensor %s, type %s, anomaly: %s",
        sensor_id,
        sensor_type,
        is_anomaly
    )


def lambda_handler(event, context):
    batch_item_failures = []

    for record in event["Records"]:
        try:
            save_raw_message(record)

            message = json.loads(record["body"])
            process_measurement(message)

        except Exception:
            logger.exception(
                "Failed to process message %s",
                record.get("messageId", "unknown")
            )
            batch_item_failures.append({
                "itemIdentifier": record["messageId"]
            })

    return {
        "batchItemFailures": batch_item_failures
    }
