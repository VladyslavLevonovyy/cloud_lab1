import json
import logging
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s: %(message)s"
)


class SensorHandler(BaseHTTPRequestHandler):

    def do_POST(self):
        if self.path != "/sensors":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            measurement = json.loads(self.rfile.read(length))

            required = [
                "sensor_id",
                "sensor_type",
                "value",
                "unit",
                "location",
                "measured_at"
            ]

            if not all(field in measurement for field in required):
                self.send_error(400, "Missing required fields")
                return

            message_id = str(uuid.uuid4())

            logging.info(
                "Received measurement: %s",
                json.dumps(measurement, ensure_ascii=False)
            )

            response = {
                "message": "Measurement accepted",
                "message_id": message_id
            }

            body = json.dumps(response).encode("utf-8")

            self.send_response(202)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        except (ValueError, json.JSONDecodeError):
            self.send_error(400, "Invalid JSON")

    def log_message(self, format, *args):
        logging.info(format, *args)


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", 8000), SensorHandler)

    logging.info("Local receiver started on port 8000")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("Local receiver stopped")
        server.server_close()
