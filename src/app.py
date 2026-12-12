"""Lambda handlers for a DynamoDB-backed URL shortener."""

import base64
import binascii
import json
import logging
import os
import time
from datetime import datetime, timezone
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from utils import generate_code, valid_code, valid_url

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
for handler in logging.getLogger().handlers:
    handler.setFormatter(logging.Formatter("%(message)s"))

# Keep the best-effort metrics write bounded, including SDK retries.
_dynamodb = boto3.resource("dynamodb", config=Config(connect_timeout=1, read_timeout=1, retries={"total_max_attempts": 2, "mode": "standard"}))
MAX_ATTEMPTS = 8


def _table():
    return _dynamodb.Table(os.environ["TABLE_NAME"])


def _response(status: int, payload: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"statusCode": status, "headers": {"Cache-Control": "no-store", **(headers or {})}}
    if payload is not None:
        result["headers"]["Content-Type"] = "application/json"
        result["body"] = json.dumps(payload)
    return result


def _base_url(event: dict[str, Any]) -> str:
    configured = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")
    if configured:
        if not valid_url(configured) or not configured.startswith("https://") or "?" in configured or "#" in configured:
            raise ValueError("PUBLIC_BASE_URL must be an HTTPS URL without query or fragment")
        return configured
    context = event.get("requestContext") or {}
    domain = context.get("domainName")
    if not isinstance(domain, str) or not domain:
        raise ValueError("Missing API Gateway domain name")
    stage = context.get("stage", "$default")
    prefix = "" if stage in ("$default", "", None) else f"/{stage}"
    return f"https://{domain}{prefix}"


def _decode_body(event: dict[str, Any]) -> dict[str, Any]:
    body = event.get("body") or ""
    if not isinstance(body, str) or len(body) > 8192:
        raise ValueError("Invalid request body")
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body, validate=True).decode("utf-8")
    parsed = json.loads(body)
    if not isinstance(parsed, dict):
        raise ValueError("Request body must be an object")
    return parsed


def _shorten(event: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    try:
        body = _decode_body(event)
    except (ValueError, UnicodeDecodeError, binascii.Error):
        return _response(400, {"message": "Invalid JSON request body"}), None
    if set(body) - {"long_url", "custom_alias", "ttl_days"}:
        return _response(400, {"message": "Unexpected request fields"}), None
    long_url = body.get("long_url")
    alias = body.get("custom_alias")
    ttl_days = body.get("ttl_days")
    if not valid_url(long_url):
        return _response(400, {"message": "long_url must be a valid HTTP or HTTPS URL"}), None
    if "custom_alias" in body and not valid_code(alias):
        return _response(400, {"message": "custom_alias must contain 1–32 alphanumeric characters and not be reserved"}), None
    if "ttl_days" in body and (isinstance(ttl_days, bool) or not isinstance(ttl_days, int) or not 1 <= ttl_days <= 3650):
        return _response(400, {"message": "ttl_days must be an integer between 1 and 3650"}), None
    try:
        base_url = _base_url(event)
    except ValueError:
        return _response(500, {"message": "Service configuration error"}), None
    now = int(time.time())
    for _ in range(1 if alias else MAX_ATTEMPTS):
        code = alias or generate_code()
        item: dict[str, Any] = {"short_code": code, "long_url": long_url, "created_at": datetime.fromtimestamp(now, timezone.utc).isoformat(), "click_count": 0}
        if ttl_days is not None:
            item["expires_at"] = now + ttl_days * 86400
        try:
            _table().put_item(Item=item, ConditionExpression="attribute_not_exists(short_code)")
            return _response(201, {"short_code": code, "short_url": f"{base_url}/{code}", "long_url": long_url}), code
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                if alias:
                    return _response(409, {"message": "Alias already exists"}), code
                continue
            logger.error(json.dumps({"event": "dynamodb_write_failed", "error_type": exc.response.get("Error", {}).get("Code", "unknown")}))
            return _response(503, {"message": "Service temporarily unavailable"}), code
        except BotoCoreError:
            logger.error(json.dumps({"event": "dynamodb_write_failed", "error_type": "sdk_error"}))
            return _response(503, {"message": "Service temporarily unavailable"}), code
    return _response(503, {"message": "Could not allocate a short code; retry"}), None


def _redirect(event: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    code = (event.get("pathParameters") or {}).get("short_code")
    if not valid_code(code):
        return _response(404, {"message": "Link not found"}), None
    try:
        item = _table().get_item(Key={"short_code": code}, ConsistentRead=True).get("Item")
    except (ClientError, BotoCoreError):
        logger.error(json.dumps({"event": "dynamodb_read_failed", "short_code": code}))
        return _response(503, {"message": "Service temporarily unavailable"}), code
    now = int(time.time())
    if not item or ("expires_at" in item and item["expires_at"] <= now):
        return _response(404, {"message": "Link not found"}), code
    if not valid_url(item.get("long_url")):
        logger.error(json.dumps({"event": "invalid_stored_url", "short_code": code}))
        return _response(500, {"message": "Service configuration error"}), code
    try:
        _table().update_item(
            Key={"short_code": code}, UpdateExpression="ADD click_count :inc",
            ConditionExpression="attribute_exists(short_code) AND (attribute_not_exists(expires_at) OR expires_at > :now)",
            ExpressionAttributeValues={":inc": 1, ":now": now},
        )
    except (ClientError, BotoCoreError):
        logger.warning(json.dumps({"event": "click_update_failed", "short_code": code}))
    return _response(302, headers={"Location": item["long_url"]}), code


def _handle(event: dict[str, Any], context: Any, operation: str) -> dict[str, Any]:
    start = time.perf_counter()
    code = None
    try:
        response, code = _shorten(event) if operation == "shorten" else _redirect(event)
    except Exception:
        logger.exception(json.dumps({"event": "unhandled_error", "operation": operation}))
        response = _response(500, {"message": "Internal server error"})
    logger.info(json.dumps({"event": "request_completed", "request_id": getattr(context, "aws_request_id", None), "short_code": code, "status_code": response["statusCode"], "latency_ms": round((time.perf_counter() - start) * 1000, 2), "operation": operation}))
    return response


def shorten_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    return _handle(event, context, "shorten")


def redirect_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    return _handle(event, context, "redirect")
