# ADR-001 · Place shared commands on a trusted host

**Status.** Accepted for the classroom design. The offline release implements the service contract with a SQLite-backed demo gateway.

**Context.** A checker and instructor can act on the same student's balance. A second create after a lost response must preserve the first receipt. Packaged clients need a common interface without database credentials.

**Decision.** Send client commands to the host under an opaque session. Let the gateway select the acting account and the dispatcher call a repository inside the operation's transaction. Keep PostgreSQL for the shared business-data design. The offline host uses the same operations against SQLite. The PostgreSQL business suite and offline gateway suite exercise different deployment paths.

**Consequences.** Clients can change presentation without changing storage. The host must be reachable for shared work. A passing offline role cycle and a passing PostgreSQL repository test alone cannot establish a signed-in classroom PostgreSQL deployment.

[Comparison and scores](../style_decision.md) · [Host](../../../src/host.py) · [Service contract](../../../src/services/contracts.py) · [Offline cycle](../../../tests/test_demo_cycle.py)
