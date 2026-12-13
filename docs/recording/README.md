# Recording scripts

These scripts are for the three course deliverables. They use the published `v1.0.2` release and
the tagged source archive; re-record from those artifacts, not from a development checkout.

| Course | Target | Script | Presenters |
|---|---|---|---|
| CCCS 106 | 10–15 minutes, packaged release | [`cccs106_walkthrough_full_script.md`](cccs106_walkthrough_full_script.md) (verbatim) · [`cccs106_walkthrough.md`](cccs106_walkthrough.md) (outline) | All three; Martinez narrates |
| CS 3110 | 10–15 minutes, engineering | [`cs3110_engineering_video.md`](cs3110_engineering_video.md) | All three; at least 3 minutes each |
| CS 319 | About 25 minutes, IAS | [`cs319_ias_full_recording.md`](cs319_ias_full_recording.md) | All three, on camera |
| CS 319 | Ronnith's 5–6 minute segment | [`ronnith_ias_segment.md`](ronnith_ias_segment.md) | Ronnith |

For starting the host, activating a new account, switching roles and troubleshooting, use the
[`demo_operator_guide.md`](demo_operator_guide.md).

## Common rules

- Verify the archive and release hashes before recording.
- Do the manual packaged-release Settings-CA (A3) check before recording.
- Use synthetic data only; never show real names, passwords, grades or contacts.
- Keep command-and-result segments uncut; do not edit a failure into a pass.
- Disclose AI assistance under the 13 December approval.
- Upload as Unlisted, verify signed-out playback, add the links in a README-only post-tag commit,
  then submit to the classrooms and save receipts.

## Source facts to quote

- Release: https://github.com/execuu/looply/releases/tag/v1.0.2
- Commit: `6ddd8fe4b514295fc8d5c732d5f1b27bbdad52e2`
- Combined source ZIP SHA-256:
  `fd7ca82fe62444b3a17c4c3d95ffff1661ac26b03979e25fbcc33ba83f40b1cc`
- Packaged Linux self-test: `docs/evidence/packaged-linux-self-test.txt`
- Test evidence: `docs/evidence/pytest.txt`, `coverage.txt`, `trace_release.txt`
- Restore evidence: `docs/evidence/ias-restore.txt`
- AI approval: `docs/approvals/ias-ai-approval-2026-12-13.md`
