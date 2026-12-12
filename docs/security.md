# Security and IAM

The create function has `dynamodb:PutItem` on the links table; the redirect function has `dynamodb:GetItem` and `dynamodb:UpdateItem` on that table. SAM creates separate execution roles with the logging and X-Ray permissions it requires. No scan, query, delete, or wildcard DynamoDB resource is granted.

URL validation accepts only HTTP(S), checks host and port syntax, rejects credentials, control characters, spaces and backslashes, and prevents response-header injection. This service is intentionally an **open redirect**: valid HTTP(S) URLs can still lead to phishing, malware, private destinations, or abusive content. Scheme validation does not detect malicious destinations. Do not claim otherwise or use this public endpoint without abuse mitigation.

For a production launch, add authenticated creation and per-user quotas, reputation/safe-browsing checks, takedown and incident-response procedures, and WAF or equivalent edge controls. HTTP API route throttles are best-effort account/stage targets, not per-user quotas or a guarantee against abuse or unexpected cost. Wildcard CORS is appropriate only for a deliberately public API; restrict origins for a controlled client. Logs include short codes, which can reveal sensitive links; apply retention and access controls. Do not put secrets in URLs.

API Gateway execute-api endpoints use HTTPS; use an HTTPS custom domain with ACM for branded links. Set `PublicBaseUrl` to the externally visible HTTPS URL including any base path. IAM and TLS do not prevent malicious content at destination sites. DynamoDB encrypts data at rest, with PITR enabled.
