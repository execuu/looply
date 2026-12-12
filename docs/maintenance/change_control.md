# Change control and maintenance

These entries describe work observed in this repository. The team reports no original LT7 change-control or debt log. Dates are Philippine time. Each contributor will record their own elapsed effort and M2 review.

| Observed change | Impact and decision | Verification and status |
| --- | --- | --- |
| December 9–10 · fresh Linux host startup | A missing user-data parent prevented the first launch. The host now creates its directory before use. | Corrected in `10f920b`. The published package launches in a fresh profile. |
| December 10 · Android cold start | A build alone did not prove that the downloaded APK reached Collections. Verify the digest, install that artifact on API 35 and capture the visible navigation result. | Fixed in `02d5840` and exercised on the published preview. [Defect #15](https://github.com/execuu/looply/issues/15) |
| December 10 · account display preferences | An account switch could reuse another user's theme, filter and order. Key preferences by host and opaque account ID. Keep the classroom origin and public CA with the device. | Two fictional workspace identities, guest restoration and a second launch passed. Classroom sign-in remains open for TC-024. [PR #16](https://github.com/execuu/looply/pull/16) |
| December 10 · recycling student references | A request could reference an unregistered student. Preserve existing preview references during migration and enforce student references for submissions, requests and ledger rows. | TC-033 passed. The populated preview upgrade preserved six original fingerprints. A separate database restored seven populated tables. The hosted migration preserved all prior rows. [PR #17](https://github.com/execuu/looply/pull/17) |

## Open maintenance work

| Owner | Item | Evidence needed to close |
| --- | --- | --- |
| Gornal | The trusted gateway and identity provisioning are still required. | Student-authored, reviewed code and observed active/inactive, own/other and session outcomes on the integrated host. [Issue #8](https://github.com/execuu/looply/issues/8) |
| Martinez | Recovery currently covers the seven business tables. | Repeat with the team’s identity, field protection and audit records and reconcile a transaction after restore. [Issue #10](https://github.com/execuu/looply/issues/10) |
| Rocil | Physical LAN, a signed-in instructor workflow and UAT are outstanding. | Retain the actual device/build, anonymized task outcomes, defects and retests for three participants. [Issue #9](https://github.com/execuu/looply/issues/9) |
| Martinez | The pinned FastAPI test client reports an upstream HTTPX deprecation. | Recheck upstream compatibility on a dependency branch, then run the full host suite and package builds before changing the pin. [Test output](../evidence/pytest.txt) |

For each new change, open a scoped issue with its affected requirement, owner, expected result and impact. Put the change and its test on a feature branch, get peer review, then record the merged commit and observed result. Preserve old estimates and compare them with elapsed time supplied by the person who did the work. A human review stays open until its reviewer records a decision.
