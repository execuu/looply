# LOOPLY | Revised project blueprint

Team 2 • Application Development, Software Engineering, and Information Assurance and Security  
Working baseline • 9 December 2026 • Release target v1.0.0

## 1. The product the team will demonstrate

A CCS student brings plastic bottles to a collection point. An authorized checker inspects and records the bottles. Accepted bottles earn fictional EcoPoints. A student may spend those points on a course incentive offered by their instructor. The instructor decides the request, applies the benefit outside LOOPLY and then records completion. The outcome is traceable from accepted bottles to a course decision.

**Actors.** Students see their own points, recycling history and requests. Checkers verify physical deliveries. Instructors manage their own incentives and decide the requests for their courses. Administrators manage accounts, assignments and operations. A read-only auditor inspects security records. Use fictional students, courses and quiz incentives in every demonstration.

**Scope.** Use one fictional EcoPoint per accepted bottle for the pilot. An instructor defines an incentive's course, eligibility, limit and positive point cost. The prototype records manual application. Real student grades, LMS write-back, cash, generalized merchandise, sensors, QR scanners and automated bottle recognition sit outside the release.

**First functional checkpoint.** With synthetic accounts, verify two bottles, see two points in student history and balance, request a two-point incentive, approve it as the assigned instructor and mark it applied. Inspect the same persisted record after restart. Collect feedback on this cycle before refining presentation.

## 2. Workflows and data

**Bottle collection.** Capture the student, recorder, submitted and accepted quantities, decision and time. Reject non-integers, negative counts and accepted quantities above the submitted count. Zero accepted earns zero points. Finalization generates at most one credit; a retry must preserve the original balance. A correction records who reversed the event and its effect.

**Academic incentives.** Draft → Submitted → Approved → Applied is the normal four-stage workflow. Submitting reserves the current point cost. Approval converts that reservation into spending once. Rejection or an eligible cancellation releases the reservation. Only the assigned instructor may approve and record application. Verify eligibility and sufficient available points before submitting; store the quoted cost for that request. Two requests competing for the final points cannot both succeed.

**Accounting.** Derive available points from credits, spending and active reservations. A held amount affects availability once through approval. Keep prior transactions and append compensating corrections. At a balance of ten points, a four-point request leaves six available on submission, six after approval and six after application. Rejecting it while submitted restores ten once.

**State Option.** ST1 connects three navigable views to an observable store. ST2 enforces transitions in the ViewModel and rechecks them at the trusted service. ST3 persists undo for destructive actions and every status change, including the previous state and related balances. Prevent stale replay. Undo of an Applied record requires the instructor to confirm the external correction. ST4 persists theme, sort and filter across restarts. ST5 derives all counts and balances in ViewModel properties.

**CRUD and statistics.** Demonstrate complete create, read, edit, archive/delete, undo and search on the related incentive and request records. Also demonstrate checker collections and student history. Summarize accepted bottles, distinct participating students, available points and request counts from source records. Preserve auditability of finalized decisions.

## 3. Architecture and access

**Client and host.** Use Python 3.12+ and pinned Flet 0.86.5. Provide a Linux desktop package, a native Android APK and a dynamic browser view served by the trusted laptop on the same Wi-Fi. Browser and phone sessions address the laptop through a reachable LAN address. Test the actual display at 360 and 1280 pixels. Test real installs and the browser only after the relevant toolchains are available.

**Trust boundary.** Views collect input. Flet-free ViewModels maintain state and call the service interface. Every protected operation reaches the team's central authorization decision on the trusted laptop before a repository touches data. Only that process connects to Supabase PostgreSQL using psycopg and a dedicated limited database role. Disable direct Data API access, apply RLS on every application table and keep database credentials and shared keys off the clients. Provision configuration privately on the host and require protected transport for real credentials.

**Persistent records.** Model users, roles, permissions and their many-to-many relationships; collection records and EcoPoint ledger entries; courses, incentives and requests; preferences, undo operations, sessions and audit events. Link records using database foreign keys. Persist changes that must agree, such as a submission and its reservation, in one transaction. Handle lost connections with a friendly message and a redacted log entry in the application data folder.

**IAS ownership.** The members design, implement, test and explain the restricted security core, author the IAS documents and keep their own development logs under the course's AI-use rules. Use the combined guide's Track A criteria for a design with RBAC from the start; claim the gate only after G1–G8 have genuine evidence. Map S1–S9 and authorization tests to the member-owned controls. Schedule the real peer exchange, retests and backup/restore exercise early.

## 4. Three members, one device

**Account isolation.** Give each member a separate local clone, repository-local Git name and verified/noreply email, private SSH identity for that account and a separate GitHub browser profile. Each member authenticates personally. Confirm their identity and remote before committing or pushing. The named author creates their actual feature commits and the assigned teammate performs a genuine review. An owner authenticating a push does not establish authorship on another member's work.

**Feature owners.** Ronnith S. Gornal owns accounts and access, reviewed by John Benedict A. Martinez. Martinez owns collection verification and EcoPoints, reviewed by Dane Jesimiell B. Rocil. Rocil owns course incentives and decisions, reviewed by Gornal. All three own their tests, evidence and narration. Agree separately which member performs the team-leader upload.

**Branches.** Start with chore/project-scaffold and docs/project-blueprint, then build/android-linux. Deliver feat/accounts-and-access, feat/bottle-verification and feat/academic-incentives in small reviewable increments. Integrate feat/state-and-undo and feat/admin-and-audit. Finish on test/release-acceptance, docs/capstone-manuscript and chore/release-1.0.0. Merge reviewed PRs with green CI into main. Record work, estimates, elapsed effort, peer notes and defects as they occur.

**Definition of done.** Validate the feature against its stated fit criterion. Review the relevant allowed and denied paths, persistence and undo. Run headless tests and Ruff, check responsive states and connect the requirement to its actual code, test and PR. Update the board and release checklist from observed results.

## 5. Milestones and acceptance evidence

**Dec 9–10 • Establish the baseline.** Freeze the five actors and course incentive rules. Verify environment, dependency pins, package entry point, three distinct Git identities, repository visibility and the ability to build one small native application. Check laptop/LAN routing with synthetic fixtures. The team reports no midterm SRS or LT5–7 records. Ask the instructor how to document the gap and keep new evidence from its actual date. Book three representative UAT participants and a peer team.

**Dec 10–11 • Integrate a complete use case.** Build protected access and linked CRUD first. Connect verification, credit, reservation, decision and external-application status. Exercise correct and incorrect quantities, insufficient points, a stale decision, instructor ownership and duplicate submissions. Finish persistent undo, shared state, preferences, the summary table and responsive views. Check the team's security gate early enough to fix findings.

**Dec 11–12 • Verify the release candidate.** Run at least 15 headless pytest tests and collect coverage and clean Ruff/CI results. The CS 3110 template targets at least 80% branch coverage in viewmodels/services. Record actual manual results, elapsed estimates, UAT tasks and comments from three representative users and the peer exchange. Verify real clean Linux and Android installs, same-network browser access, persistence, logs, secure failure and recovery. Inspect every release document on export.

**Dec 12 • Package and submit.** Work toward the team's reported deadline of Dec 12 at 11:59 PM Philippine time. The supplied LMS exports show Dec 10 with a Dec 11 hard cutoff. Check that the revised deadline and an open submission channel are visible to the team. Prioritize the end-to-end workflow and evidence on the critical path. Record unfinished checks by name.

## 6. Course deliverables at the final tag

**CCCS 106.** Evidence for R1–R15 and ST1–ST5 includes phone and desktop screenshots, two related CRUD/search types, a computed summary, errors/log location, 15+ headless tests, coverage, clean Ruff and green CI. Build distributable packages, smoke-test on clean targets and publish SHA256SUMS.txt, installation instructions, licenses and known limitations. Keep setup, diagrams, ownership, credits and AI disclosure in the README.

**CS 319.** The team owns the eight IAS documents, the security demonstration and its personal development records. From the tagged source, collect the RBAC matrix results, required scans, peer review, restore results and the evidence required by the guide. The combined guide uses one archive for CCCS 106 and CS 319, and v1.0.0 and ias-final must point to the same commit.

**CS 3110.** Fill the official Word manuscript template. Part I contains at least 20 functional requirements, four full use cases, measurable NFRs including accessibility and security, the linked UML suite and full traceability. Part II covers architecture, decisions, contracts, and at least three real GoF patterns. Part III includes final tests, coverage, manual checks, defects and UAT. Part IV records release/rollback, estimate versus actual, risks and the LT7 change-control and debt records required by the guide. Disclose the missing historical records. Complete the front matter, Impact/Ethics/Learning, references and real self-review issues.

**Evidence before tagging.** Commit the verified manuscript PDF in docs/, working SE materials, tools and the four prescribed files in docs/evidence/ (pytest.txt, coverage.txt, check_layers.txt, trace_check.txt). Use genuine command output from the release candidate. Keep the tagged source ZIP under the 50 MB limit. Exclude installed environments, secrets, build outputs, database, log files and recorded videos. Verify both archives by restoring them into fresh folders. Publish the packages and their hashes on the GitHub Release.

**Recordings and uploads.** Make a 10–15 minute App Dev walkthrough from the standalone package, the approximately 25-minute IAS recording from the extracted submitted archive using the instructor's directions, and a distinct 10–15 minute SE engineering video. In SE each member speaks for at least three minutes. Up to four minutes of the application demonstration may be reused with use-case and requirement captions. Upload as Unlisted and check signed-out playback. Add links in a README-only post-tag commit, then submit the shared combined archive and separately named CS3110_Team2_FP.zip to the correct HabiCode tasks. Verify submission receipts and instructor access.

**Source basis.** Team 2's project proposal, the initial project blueprint, the CCCS 106, CS 3110 and CS 319 assignment specifications, the combined guide, the official CS 3110 manuscript template and the team's planning decisions. Earlier documents use LOOPY. LOOPLY is the team's confirmed submission spelling.
