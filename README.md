# OCI free capacity watcher

Bounded retry of a single A1 instance in an existing dedicated compartment. No actual configuration or credentials are committed. Standard hosted Linux runner. Schedule every two hours; manual dispatch defaults to inventory only. Scheduled runs require WATCH_ENABLED=true. Stops on accepted launch, existing resource, expiry or error other than explicit host capacity. Never upgrades accounts or changes quotas. Budget alerts are not spending caps. Use a dedicated scoped OCI service account; revoke its API key when done.
