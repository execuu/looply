# Component interface contracts

| Provider and caller | Inputs → outputs | Refusal, failure or recovery |
| --- | --- | --- |
| Workspace → Shell | Validated form fields and the current session → a refreshed account-scoped snapshot and subscriber notifications. | Reject invalid counts before dispatch. Clear private state at sign-out. A confirmed change with a failed refresh carries a distinct saved-change result. |
| LooplyClient → Workspace | Configured HTTPS origin, operation, fields and credential → decoded service payload. | Reject invalid origins. Translate malformed replies and transport failures. An uncertain create retains its request ID for replay. |
| SecurityGateway → host routes | login(fields) → token. workspace(credential) → authorized records. command(credential, operation, fields) → result. logout(credential) ends the session. | The host converts ServiceFailure into an HTTP error. The gateway checks session, scope and capability before dispatch. Client visibility alone cannot authorize a call. |
| apply_business_command → gateway | Already authorized operation and allowlisted form fields → repository receipt with id, version and optional undo_id. | Reject unknown operations, extra fields and missing required fields. Create uses an idempotency key and a service-selected student where applicable. |
| Business repositories → dispatcher | Record IDs, expected version and business values → updated record receipt. | Reject stale versions and invalid transitions. Transaction rollback keeps stock, balance and status consistent. |
| Audit verification → authorized caller | Audit records ordered by the existing verifier → valid flag and checked count. | Report the result of the released hash check. The planned keyed integrity control has no release evidence here. |

[Host protocol](../../src/services/contracts.py) · [Dispatcher](../../src/services/business.py) · [Client error handling](../../src/services/client.py) · [Layer checker output](../evidence/check_layers.txt)
