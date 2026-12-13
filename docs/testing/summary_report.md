# CS 3110 test summary · December 13, 2026

The test run used the integrated security candidate (PR #26/#28). The disposable PostgreSQL suite also includes the SQLite demo tests. All 196 tests passed. FastAPI's test client emitted one dependency deprecation warning.

| Measure | Result |
| --- | --- |
| Service branch outcomes | 171/204 (83.8%) in src/services and src/viewmodels. Combined line and branch coverage is 90%. |
| Wider branch scope | Adding src/security gives 78% combined coverage across the security modules. |
| Layer and trace integrity | 29 Python files, zero layer violations. All 38 requirements have case links. |
| Recorded acceptance | 16/38 passed. The release trace lists 47 diagnostics across status, source mapping and acceptance. One requirement can trigger several diagnostics. |
| User acceptance | Simulated only; an AI-operated T1–T7 walkthrough is recorded in `docs/evidence/uat-simulation.txt`. No representative-user or human participant outcomes are claimed. |
| Reviewed defect | PRE-01, fresh-profile host startup, fixed in 10f920b. Android emulator startup issue #15 is closed. Self-review #8, #9 and #10 remain open. |

Coverage gaps include business command fallback handling, client error handling and workspace validation, refresh and retry branches. Preferences and instructor viewmodels also have missed branches. The coverage report lists exact missed lines and arcs. Assess them alongside the unexecuted classroom tasks before accepting the release.

Bandit's three B608 findings in the SQLite repository were reviewed: the dynamic SQL uses allowlisted table and column names and bound values, and the reviewed lines carry `# nosec B608` justifications. A fresh pip-audit run on requirements.txt reports no known vulnerabilities after the cryptography upgrade. Current scans and passing tests alone cannot certify the remaining classroom and IAS gates.

[Pytest](../evidence/pytest.txt) · [Coverage detail](../evidence/coverage.txt) · [Strict trace](../evidence/trace_release.txt) · [Self-review list](https://github.com/execuu/looply/issues?q=is%3Aissue+label%3Aself-review)
