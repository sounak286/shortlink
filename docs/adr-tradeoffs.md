# Engineering decisions and roadmap

## ADR: 302 instead of 301

302 with `Cache-Control: no-store` discourages browser and intermediary caching so more visits reach the service. Counts are nevertheless approximate because clients, retries, and failed writes affect them. 301 may cache permanently and miss later visits or destination changes.

## ADR: split Lambda functions

Separate functions isolate write permissions from read/update permissions and permit independent alarms and scaling. This costs more infrastructure configuration than a single router function.

## ADR: synchronous best-effort counter

An atomic DynamoDB increment avoids lost updates; failures are logged and do not block the redirect from succeeding. The SDK uses short timeouts and bounded retries, but the update still adds latency. For stronger availability or richer analytics, move counting to a durable, decoupled pipeline and design idempotency and privacy controls.

## Roadmap

- Authenticate link creation; add quotas, destination reputation checks, reporting and takedown workflows.
- Add a custom domain using Route 53 and ACM, with deployment-specific base path configuration.
- Evaluate DAX or another cache for hot links only after measuring access patterns and expiry semantics.
- Add an analytics dashboard backed by durable, privacy-conscious event processing.
- Add per-route alarm coverage, alert destinations, load tests, backups and disaster recovery drills.
