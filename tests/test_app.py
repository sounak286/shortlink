import importlib
import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
os.environ.update(AWS_DEFAULT_REGION="us-east-1", AWS_ACCESS_KEY_ID="testing", AWS_SECRET_ACCESS_KEY="testing", TABLE_NAME="links", AWS_EC2_METADATA_DISABLED="true")


@pytest.fixture
def service(monkeypatch):
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        table = dynamodb.create_table(TableName="links", KeySchema=[{"AttributeName": "short_code", "KeyType": "HASH"}], AttributeDefinitions=[{"AttributeName": "short_code", "AttributeType": "S"}], BillingMode="PAY_PER_REQUEST")
        app = importlib.import_module("app")
        monkeypatch.setattr(app, "_dynamodb", dynamodb)
        monkeypatch.delenv("PUBLIC_BASE_URL", raising=False)
        yield app, table


def create_event(data):
    return {"body": json.dumps(data), "requestContext": {"domainName": "example.execute-api.us-east-1.amazonaws.com", "stage": "$default"}}


def redirect_event(code):
    return {"pathParameters": {"short_code": code}}


CONTEXT = SimpleNamespace(aws_request_id="test-request")


def test_create_and_redirect(service):
    app, table = service
    response = app.shorten_handler(create_event({"long_url": "https://example.com/path?q=1", "ttl_days": 2}), CONTEXT)
    assert response["statusCode"] == 201
    result = json.loads(response["body"])
    assert len(result["short_code"]) == 7
    assert result["short_url"].endswith("/" + result["short_code"])
    item = table.get_item(Key={"short_code": result["short_code"]})["Item"]
    assert item["click_count"] == 0 and item["expires_at"] > time.time()
    redirect = app.redirect_handler(redirect_event(result["short_code"]), CONTEXT)
    assert redirect["statusCode"] == 302
    assert redirect["headers"]["Location"] == result["long_url"]
    assert table.get_item(Key={"short_code": result["short_code"]})["Item"]["click_count"] == 1


def test_custom_alias_collision(service):
    app, _ = service
    event = create_event({"long_url": "https://example.com", "custom_alias": "myLink"})
    assert app.shorten_handler(event, CONTEXT)["statusCode"] == 201
    assert app.shorten_handler(event, CONTEXT)["statusCode"] == 409


def test_generated_collision_retries(service, monkeypatch):
    app, table = service
    table.put_item(Item={"short_code": "taken12", "long_url": "https://original.example", "click_count": 0})
    codes = iter(["taken12", "newcode"])
    monkeypatch.setattr(app, "generate_code", lambda: next(codes))
    response = app.shorten_handler(create_event({"long_url": "https://example.com"}), CONTEXT)
    assert json.loads(response["body"])["short_code"] == "newcode"
    assert table.get_item(Key={"short_code": "taken12"})["Item"]["long_url"] == "https://original.example"


def test_collision_exhaustion(service, monkeypatch):
    app, table = service
    table.put_item(Item={"short_code": "taken12", "long_url": "https://example.com", "click_count": 0})
    monkeypatch.setattr(app, "generate_code", lambda: "taken12")
    assert app.shorten_handler(create_event({"long_url": "https://example.com"}), CONTEXT)["statusCode"] == 503


def test_missing_and_expired(service):
    app, table = service
    assert app.redirect_handler(redirect_event("missing"), CONTEXT)["statusCode"] == 404
    table.put_item(Item={"short_code": "expired", "long_url": "https://example.com", "click_count": 0, "expires_at": int(time.time()) - 1})
    assert app.redirect_handler(redirect_event("expired"), CONTEXT)["statusCode"] == 404
    assert table.get_item(Key={"short_code": "expired"})["Item"]["click_count"] == 0


def test_failed_metric_write_does_not_fail_redirect(service, monkeypatch):
    app, table = service
    table.put_item(Item={"short_code": "good", "long_url": "https://example.com", "click_count": 0})
    class BrokenUpdate:
        get_item = table.get_item
        update_item = Mock(side_effect=ClientError({"Error": {"Code": "ThrottlingException", "Message": "throttled"}}, "UpdateItem"))
    monkeypatch.setattr(app, "_table", lambda: BrokenUpdate())
    assert app.redirect_handler(redirect_event("good"), CONTEXT)["statusCode"] == 302


def test_failed_read_is_not_misreported_as_not_found(service, monkeypatch):
    app, _ = service
    class BrokenRead:
        get_item = Mock(side_effect=ClientError({"Error": {"Code": "ThrottlingException", "Message": "throttled"}}, "GetItem"))
    monkeypatch.setattr(app, "_table", lambda: BrokenRead())
    assert app.redirect_handler(redirect_event("good"), CONTEXT)["statusCode"] == 503


@pytest.mark.parametrize("payload", [
    {}, {"long_url": "javascript:alert(1)"}, {"long_url": "https://user:pass@example.com"},
    {"long_url": "https://example.com\r\nX-Injected: yes"}, {"long_url": "https://example.com:99999"},
    {"long_url": "https://example.com", "ttl_days": True}, {"long_url": "https://example.com", "ttl_days": 0},
    {"long_url": "https://example.com", "custom_alias": "shorten"},
    {"long_url": "https://example.com", "custom_alias": "bad/alias"},
    {"long_url": "https://example.com", "extra": "unexpected"},
])
def test_invalid_inputs(service, payload):
    app, _ = service
    assert app.shorten_handler(create_event(payload), CONTEXT)["statusCode"] == 400


def test_bad_json_and_missing_url_context(service):
    app, _ = service
    assert app.shorten_handler({"body": "{"}, CONTEXT)["statusCode"] == 400
    assert app.shorten_handler({"body": '{"long_url":"https://example.com"}'}, CONTEXT)["statusCode"] == 500


def test_custom_domain_and_named_stage(service, monkeypatch):
    app, _ = service
    event = create_event({"long_url": "https://example.com", "custom_alias": "first"})
    event["requestContext"]["stage"] = "dev"
    assert json.loads(app.shorten_handler(event, CONTEXT)["body"])["short_url"].endswith("/dev/first")
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://links.example.com/go/")
    event["body"] = json.dumps({"long_url": "https://example.com", "custom_alias": "second"})
    assert json.loads(app.shorten_handler(event, CONTEXT)["body"])["short_url"] == "https://links.example.com/go/second"
    monkeypatch.setenv("PUBLIC_BASE_URL", "http://insecure.example.com")
    assert app.shorten_handler(event, CONTEXT)["statusCode"] == 500
