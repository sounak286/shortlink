# Observability and operations

The Lambda functions emit JSON request completion events with `request_id`, `short_code`, `status_code`, `latency_ms`, and `operation`. Additional failure events avoid logging full URLs or request bodies. Lambda runtime and SDK logs may not be JSON. A failed counter update emits `click_update_failed`; a successful redirect can therefore undercount. Access to logs should be restricted because codes may disclose destination access.

The template creates Lambda log groups with configurable retention (30 days by default). CloudWatch alarms detect an API Gateway `5xx` error rate >= 5% over five minutes when there are at least 20 requests, redirect Lambda duration p99 > 2000 ms over five minutes, and DynamoDB `ThrottledRequests` >= 1/minute. These are starter thresholds; customize them and add an SNS/on-call action before production. Consider a separate low-volume 5xx count alarm, a shorten Lambda p99 alarm, failure-event metric filters, and per-route dashboards.

Lambda X-Ray active tracing is enabled. API Gateway HTTP APIs do not support X-Ray tracing, so the trace does not cover the gateway hop. X-Ray adds cost and may sample requests; configure sampling and permissions for your environment. CloudWatch alarms without actions do not notify anyone.
