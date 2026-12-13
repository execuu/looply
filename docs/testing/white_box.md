# White-box analysis of a request transition

BusinessRepository.transition_request reads the active request, checks its version and validates the target before moving the request and saving an inverse. The graph treats helper calls and transaction entry/exit as atomic. The short-circuit OR has two independent decisions.

| Path through the graph | Input from draft | Expected observable behavior |
| --- | --- | --- |
| A–B–D–F | None | The type guard rejects the input before the transition lookup. |
| A–B–C–D–F | approved | The type passes but draft cannot advance directly to approved. The request remains a draft. |
| A–B–C–E–F | submitted with sufficient balance and stock | The repository reserves the cost, advances the version and records an inverse. |

Six nodes and seven edges in one connected component give V(G) = 7 − 6 + 2 = 3. The test_request_workflow_and_manual_application_undo test exercises all three paths against PostgreSQL. It subsequently approves, applies and reverses the restored status after confirmation. Exceptions raised inside helpers require separate tests, including stale versions and insufficient balance.

[Control flow graph](../srs/figures/request-transition-cfg.png) · [Function](../../src/data/repositories.py) · [Basis-path test](../../tests/test_business_repository.py)
