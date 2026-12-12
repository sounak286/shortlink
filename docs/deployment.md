# Deployment and local testing

## Prerequisites

Install Python 3.12, AWS CLI, SAM CLI and Docker; configure an AWS account/region and permissions to create the resources in `template.yaml`. Review expected costs and IAM before deployment. The CLI commands below are for an operator's own environment; no AWS resources are deployed by this repository itself.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r tests/requirements.txt
pytest -q
sam validate --lint
sam build
sam deploy --guided
```

Take `ApiUrl` from the stack outputs. For a custom domain, set `PublicBaseUrl` to its HTTPS base including an API mapping prefix; deploy that custom domain separately. Use one stack per environment.

```sh
API_URL="https://YOUR_API_ID.execute-api.YOUR_REGION.amazonaws.com"
curl -i -X POST "$API_URL/shorten" -H 'Content-Type: application/json' -d '{"long_url":"https://example.com","ttl_days":7}'
curl -i "$API_URL/SHORT_CODE_FROM_RESPONSE"
```

## Local simulation

`sam local start-api` requires Docker and the built artifacts. It executes handlers locally, but DynamoDB remains a real AWS service unless you explicitly configure a compatible local endpoint and application support for it. SAM local cannot automatically resolve the deployed CloudFormation table reference: use `sam local start-api --env-vars env.json` with `env.json` mapping both `ShortenFunction` and `RedirectFunction` to `TABLE_NAME` for a disposable deployed table and `PUBLIC_BASE_URL` set to an HTTPS test URL. Ensure your local AWS credentials can access that table. The generated link points to the configured HTTPS URL, so use the local `http://127.0.0.1:3000/{short_code}` endpoint to test redirects. Never use production data for local tests.

## Teardown

`sam delete` removes stack-managed resources except the intentionally retained DynamoDB table. Inspect and manually delete the retained table, backups, and any separately configured resources only after confirming their data is no longer required. Log groups are deleted with the stack.
