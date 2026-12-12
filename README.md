# Serverless URL shortener

A Python 3.12 URL-shortening API using AWS SAM, API Gateway HTTP API, two Lambda functions and DynamoDB. Short links use 7-character random Base62 codes, conditional writes and optional expiry. Redirects use 302 and increment a best-effort counter.

![Architecture](docs/architecture.png)

**Flow:** `POST /shorten` validates the request and conditionally stores a mapping; `GET /{short_code}` checks it, best-effort increments its count, and redirects. Both functions emit structured logs to CloudWatch. API Gateway applies route throttling; DynamoDB TTL performs eventual cleanup.

## Quick start

Requires AWS credentials, AWS CLI, SAM CLI, Docker (for local invocation), and Python 3.12. Deployment creates billable AWS resources.

```sh
sam build
sam deploy --guided
```

Retrieve the `ApiUrl` stack output (or use the output printed by SAM), then:

```sh
API_URL="https://YOUR_API_ID.execute-api.YOUR_REGION.amazonaws.com"
curl -i -X POST "$API_URL/shorten" -H 'Content-Type: application/json' \
  -d '{"long_url":"https://example.com/path","custom_alias":"example","ttl_days":30}'
curl -i "$API_URL/example"
```

The deployment is not performed automatically. You must configure AWS credentials and deploy into your own account. For production, restrict who may create links, add abuse controls, configure alerts and set an appropriate rate limit; this public API is not an abuse-proof production deployment. See [security](docs/security.md).

## Web interface

The Next.js interface sends creation requests directly to the deployed API. Set the project environment variable `SHORTENER_API_URL` to the HTTPS `ApiUrl` stack output (including any API mapping path) and redeploy the web interface. Until it is configured, the form shows a setup message and cannot create links. Link creation remains public under the current SAM template; the interface does not add authentication or abuse controls.

## Documentation

- [Data model](docs/data-model.md)
- [OpenAPI contract](docs/api-spec.yaml)
- [Security and IAM](docs/security.md)
- [Observability](docs/observability.md)
- [Deployment and testing](docs/deployment.md)
- [Engineering decisions](docs/adr-tradeoffs.md)

`sam delete` deletes the stack but **retains the DynamoDB table and its data** by design. Remove retained resources separately only when you are certain they are no longer needed.
