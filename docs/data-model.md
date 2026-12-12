# Data model

One DynamoDB table uses `short_code` (string) as the partition key. Items also hold `long_url`, UTC ISO-8601 `created_at`, numeric `click_count`, and optional numeric `expires_at` (Unix epoch seconds). A missing expiry means the link does not expire.

Seven random Base62 characters provide 62^7 = 3,521,614,606,208 possible codes; six would provide approximately 56.8 billion. `secrets.choice` samples independently. Collisions remain possible: `PutItem` uses `attribute_not_exists(short_code)` and retries generated codes up to eight times. Custom aliases are never overwritten and return 409 on conflict. An expired item still occupies its alias until TTL eventually deletes it; no immediate alias reuse is promised.

Expiry is checked in application code before redirect because DynamoDB TTL deletion is asynchronous, often taking days. The atomic counter update also checks that the item still exists and remains unexpired. Counter writes are best-effort and may undercount; a deletion or expiry concurrent with the redirect can still race after the read.

On-demand capacity reduces provisioning work for variable traffic. DynamoDB may still throttle sudden traffic spikes or account-level limits. Point-in-time recovery and server-side encryption are enabled. The stack retains the table on deletion and replacement to avoid accidental data loss.
