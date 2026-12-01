import os
import hmac

def lambda_handler(event, context):
    expected_key = os.environ["API_KEY"]

    headers = event.get("headers") or {}
    provided_key = headers.get("x-api-key", "")

    is_authorized = hmac.compare_digest(
        provided_key,
        expected_key
    )

    return {
        "isAuthorized": is_authorized
    }
