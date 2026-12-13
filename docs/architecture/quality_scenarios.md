# Quality attribute scenarios

| ID | Stimulus and operating condition | Observable response | Tactic and evidence |
| --- | --- | --- | --- |
| QA-01 · latency | A student opens a catalog of 200 offers over the classroom LAN. | The first page appears within 2 s in at least 19 of 20 warm trials. | Measure the complete client request and render. Repository filters reduce the records returned. TC-026 awaits classroom measurements. |
| QA-02 · integrity | A checker retries a create after losing the response, then verifies three of five bottles. | The retry returns the original receipt. The wallet receives three points once. | Actor-scoped create receipts and atomic ledger postings. See the receipt replay and five-bottle tests in test_business_repository.py. |
| QA-03 · reversibility | An instructor reopens the application after marking a request applied. | One authorized reversal restores the prior state after external correction is confirmed. A stale version cannot overwrite a later change. | Persist inverse data with the actor and record version. Component evidence exists. TC-023 still requires its full restart demonstration. |
| QA-04 · confidentiality | Two students sign in to the same demo host. One requests their workspace. | The response contains zero collections owned by the other student. | Resolve identity on the trusted host and scope repository queries. TC-003 remains open in the register. |

The response measures are targets. The acceptance register records which complete procedures have passed.
