# CS 3110 test plan

Use Python 3.12, the pinned dependencies and synthetic fixtures. Enter the automated run when the source schema is synchronized and the disposable PostgreSQL cluster can initialize. The SQLite role cycle uses a temporary application-data directory. Run Ruff, the full pytest suite with branch instrumentation, layer checking and both trace modes. Run manual acceptance on the supported clients. Dane records UAT separately.

| Exit criterion | Measurement on b0091e5 | Decision |
| --- | --- | --- |
| At least 15 passing automated tests, no failures | 180 passed on the disposable database suite. Ruff clean. | Met locally |
| At least 80% of ViewModel/service branch outcomes executed | 171/204 = 83.8%. Including src/security gives 317/444 = 71.4%. | Met for specified directories |
| No forbidden imports or broken trace links | 27 files, zero layer violations. 38 requirement–case pairs, zero structural errors. | Met |
| Complete acceptance or justified deferrals | Sixteen recorded passes. Strict release trace reports 47 diagnostics. | Open |
| Three participants complete UAT, with attributable observations | Zero participant sessions recorded. | Open |
| Classroom access across clients | Packaged emulator launch is documented. Full signed-in classroom HTTPS acceptance is outstanding. | Open |

**Black-box design.** For five submitted bottles, exercise accepted quantities −1, 0, 1, 5 and 6. For a four-point offer, use balances 3, 4 and 5, then repeat the request to check duplicate handling. Compare allowed and refused instructor transitions. Record the precise input and resulting balance, receipt or refusal.

[Manual procedures and outcomes](test_cases.csv) · [White-box analysis](white_box.md) · [UAT record](uat_results.md) · [Summary](summary_report.md)
