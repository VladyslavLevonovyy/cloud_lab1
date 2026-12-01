import json
import os
import math
import logging
import boto3
from datetime import datetime, timezone
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

sqs = boto3.client("sqs")
QUEUE_URL = os.environ["SQS_QUEUE_URL"]

SENSOR_RULES = {
    "temperature": "C",
    "humidity": "%",
    "illumination": "lux"
}


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(body)
    }


def validate_measurement(message):
    if not isinstance(message, dict):
        raise ValueError("JSON body must be an object")

    required_fields = {
        "sensor_id",
        "sensor_type",
        "value",
        "unit",
        "location",
        "measured_at"
    }

    if not required_fields.issubset(message):
        raise ValueError("Missing required fields")

    sensor_id = message["sensor_id"]

    if not isinstance(sensor_id, str) or not sensor_id.strip():
        raise ValueError("Invalid sensor_id")

    sensor_type = message["sensor_type"]

    if sensor_type not in SENSOR_RULES:
        raise ValueError("Invalid sensor_type")

    value = message["value"]

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Invalid value")

    if not math.isfinite(value):
        raise ValueError("Value must be finite")

    if message["unit"] != SENSOR_RULES[sensor_type]:
        raise ValueError("Invalid unit for sensor_type")

    location = message["location"]

    if not isinstance(location, dict):
        raise ValueError("Invalid location")

    lat = location.get("lat")
    lon = location.get("lon")

    if isinstance(lat, bool) or not isinstance(lat, (int, float)):
        raise ValueError("Invalid latitude")

    if isinstance(lon, bool) or not isinstance(lon, (int, float)):
        raise ValueError("Invalid longitude")

    if not math.isfinite(lat) or not -90 <= lat <= 90:
        raise ValueError("Latitude must be between -90 and 90")

    if not math.isfinite(lon) or not -180 <= lon <= 180:
        raise ValueError("Longitude must be between -180 and 180")

    measured_at = message["measured_at"]

    if not isinstance(measured_at, str):
        raise ValueError("Invalid measured_at")

    try:
        measured_time = datetime.fromisoformat(
            measured_at.replace("Z", "+00:00")
        )
    except ValueError:
        raise ValueError("Invalid measured_at format")

    if measured_time.tzinfo is None:
        raise ValueError("measured_at must include UTC timezone")

    if measured_time.utcoffset() != timezone.utc.utcoffset(measured_time):
        raise ValueError("measured_at must be in UTC")

    message["measured_at"] = (
        measured_time.astimezone(timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )

    return message


def lambda_handler(event, context):
    try:
        body = event.get("body")

        if not isinstance(body, str):
            return response(400, {"error": "Missing request body"})

        if event.get("isBase64Encoded"):
            import base64
            body = base64.b64decode(body).decode("utf-8")

        message = json.loads(body)
        message = validate_measurement(message)

    except (ValueError, TypeError, json.JSONDecodeError) as error:
        return response(400, {"error": str(error)})

    try:
        result = sqs.send_message(
            QueueUrl=QUEUE_URL,
            MessageBody=json.dumps(message)
        )

        logger.info(
            "Measurement queued: %s",
            result["MessageId"]
        )

        return response(202, {
            "message": "Measurement accepted",
            "message_id": result["MessageId"]
        })

    except ClientError:
        logger.exception("Failed to send measurement to SQS")
        return response(500, {"error": "Failed to queue measurement"})
