
import json
import os
import logging
import boto3
import pymysql
from boto3.dynamodb.conditions import Key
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


def get_db_connection():
    global db_connection

    if db_connection is not None:
        try:
            db_connection.ping(reconnect=True)
            return db_connection
        except Exception:
            db_connection = None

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
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor
    )

    return db_connection


def parse_date(value):
    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError("Invalid date format")

    try:
        result = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
    except ValueError:
        raise ValueError("Invalid date format")

    if result.tzinfo is None:
        raise ValueError("Date must include timezone")

    return result.astimezone(timezone.utc).replace(tzinfo=None)


def format_dynamodb_date(value):
    return value.replace(
        tzinfo=timezone.utc
    ).isoformat(
        timespec="microseconds"
    ).replace("+00:00", "Z")


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(body)
    }


def get_mysql_history(sensor_id, date_from, date_to, limit):
    conditions = ["sensor_id = %s"]
    parameters = [sensor_id]

    if date_from is not None:
        conditions.append("measured_at >= %s")
        parameters.append(date_from)

    if date_to is not None:
        conditions.append("measured_at <= %s")
        parameters.append(date_to)

    query = """
        SELECT sensor_id, sensor_type, value, unit,
               lat, lon, measured_at, is_anomaly
        FROM measurements
        WHERE """ + " AND ".join(conditions) + """
        ORDER BY measured_at DESC
        LIMIT %s
    """

    parameters.append(limit)

    connection = get_db_connection()

    with connection.cursor() as cursor:
        cursor.execute(query, parameters)
        rows = cursor.fetchall()

    for row in rows:
        row["measured_at"] = (
            row["measured_at"].replace(tzinfo=timezone.utc)
            .isoformat()
            .replace("+00:00", "Z")
        )
        row["is_anomaly"] = bool(row["is_anomaly"])

    return rows


def get_dynamodb_history(sensor_id, date_from, date_to, limit):
    key_condition = Key("sensor_id").eq(sensor_id)

    if date_from is not None and date_to is not None:
        key_condition = key_condition & Key("measured_at").between(
            format_dynamodb_date(date_from),
            format_dynamodb_date(date_to)
        )

    elif date_from is not None:
        key_condition = key_condition & Key("measured_at").gte(
            format_dynamodb_date(date_from)
        )

    elif date_to is not None:
        key_condition = key_condition & Key("measured_at").lte(
            format_dynamodb_date(date_to)
        )

    result = raw_table.query(
        KeyConditionExpression=key_condition,
        ScanIndexForward=False,
        Limit=limit
    )

    rows = []

    for item in result.get("Items", []):
        measurement = json.loads(item["raw_payload"])

        measurement["measured_at"] = item["measured_at"]
        measurement["message_id"] = item["message_id"]
        measurement["received_at"] = item["received_at"]

        rows.append(measurement)

    return rows


def lambda_handler(event, context):
    path_parameters = event.get("pathParameters") or {}
    query_parameters = event.get("queryStringParameters") or {}

    sensor_id = path_parameters.get("sensor_id")

    if not isinstance(sensor_id, str) or not sensor_id.strip():
        return response(400, {"error": "Invalid sensor_id"})

    try:
        date_from = parse_date(query_parameters.get("from"))
        date_to = parse_date(query_parameters.get("to"))

        limit_value = query_parameters.get("limit", "100")

        if not isinstance(limit_value, str) or not limit_value.isdigit():
            raise ValueError("Invalid limit")

        limit = int(limit_value)

        if not 1 <= limit <= 500:
            raise ValueError("Limit must be between 1 and 500")

        if date_from is not None and date_to is not None:
            if date_from > date_to:
                raise ValueError("from must be earlier than to")

        source = query_parameters.get("source", "mysql")

        if source not in ("mysql", "dynamodb"):
            raise ValueError("Source must be mysql or dynamodb")

    except ValueError as error:
        return response(400, {"error": str(error)})

    try:
        if source == "dynamodb":
            rows = get_dynamodb_history(
                sensor_id,
                date_from,
                date_to,
                limit
            )
        else:
            rows = get_mysql_history(
                sensor_id,
                date_from,
                date_to,
                limit
            )

        return response(200, {
            "sensor_id": sensor_id,
            "source": source,
            "count": len(rows),
            "measurements": rows
        })

    except Exception:
        logger.exception("Failed to get sensor history")
        return response(500, {"error": "Internal server error"})
