
import os
import time
import pymysql
from threading import Lock
from flask import Flask, jsonify, request
from waitress import serve

app = Flask(__name__)

clients_cache = {
    "data": None,
    "expires_at": 0
}

CACHE_TTL = 30
CACHE_ENABLED = os.environ.get("CACHE_ENABLED", "true").lower() == "true"

cache_stats = {
    "hits": 0,
    "misses": 0,
    "db_queries": 0
}

stats_lock = Lock()


def get_connection():
    return pymysql.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        cursorclass=pymysql.cursors.DictCursor
    )


def init_db():
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS clients (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    age INT
                )
            """)
        connection.commit()
    finally:
        connection.close()


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "version": "2.0",
        "message": "Deployed automatically with GitHub Actions"
    })


@app.route("/clients", methods=["GET"])
def get_clients():
    current_time = time.time()

    if CACHE_ENABLED:
        if (
            clients_cache["data"] is not None
            and current_time < clients_cache["expires_at"]
        ):
            with stats_lock:
                cache_stats["hits"] += 1

            return jsonify(clients_cache["data"])

    with stats_lock:
        cache_stats["misses"] += 1
        cache_stats["db_queries"] += 1

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT id, name, age FROM clients")
            clients = cursor.fetchall()

        if CACHE_ENABLED:
            clients_cache["data"] = clients
            clients_cache["expires_at"] = time.time() + CACHE_TTL

        return jsonify(clients)
    finally:
        connection.close()


@app.route("/cache-stats", methods=["GET"])
def get_cache_stats():
    with stats_lock:
        hits = cache_stats["hits"]
        misses = cache_stats["misses"]
        db_queries = cache_stats["db_queries"]

    total_requests = hits + misses

    if total_requests > 0:
        hit_rate = round(hits / total_requests * 100, 2)
    else:
        hit_rate = 0

    return jsonify({
        "cache_enabled": CACHE_ENABLED,
        "cache_ttl_seconds": CACHE_TTL,
        "cache_hits": hits,
        "cache_misses": misses,
        "hit_rate_percent": hit_rate,
        "database_queries": db_queries
    })


@app.route("/clients/<int:client_id>", methods=["GET"])
def get_client(client_id):
    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id, name, age FROM clients WHERE id = %s",
                (client_id,)
            )
            client = cursor.fetchone()

        if client is None:
            return jsonify({"error": "Client not found"}), 404

        return jsonify(client)
    finally:
        connection.close()


@app.route("/clients", methods=["POST"])
def add_client():
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data.get("name"):
        return jsonify({"error": "Name is required"}), 400

    connection = get_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO clients (name, age) VALUES (%s, %s)",
                (data["name"], data.get("age"))
            )

            client_id = cursor.lastrowid

        connection.commit()

        clients_cache["data"] = None
        clients_cache["expires_at"] = 0

        return jsonify({
            "id": client_id,
            "name": data["name"],
            "age": data.get("age")
        }), 201
    finally:
        connection.close()


if __name__ == "__main__":
    init_db()
    serve(app, host="0.0.0.0", port=5000)
