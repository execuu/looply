# ADR-002 | Layer boundaries and replacement SE tools

**Decision.** Apply the CS 3110 import check to the combined course layout. Presentation views call Flet-free ViewModels. ViewModels call service contracts or the client adapter. Protected operations reach the trusted service, which uses the member-owned security layer and the data repositories. A security module may read enforcement data through a repository. The data layer has no outgoing application-layer dependencies. Same-layer helpers and shared application metadata are permitted.

The template's sample permits ViewModels to call data and gives services no outgoing dependencies. The combined guide places authorization before protected persistence. Allowing services to reach security and data, and routing ViewModel calls through services, keeps that boundary explicit. The security gateway is the composition point for protected commands: it may call the business dispatcher in `services.business` and the repositories in `data`. The checker therefore permits `security -> services` and `security -> data`; this is a deliberate service-layer dependency, never a view or ViewModel dependency. The top-level startup modules assemble the layers. A layer cannot import a startup module. PostgreSQL imports belong in data and Flet imports belong in views or startup.

**Verification.** Run the following from the repository root.

```bash
python tools/check_layers.py src
python tools/trace_check.py docs/testing/requirements.csv docs/testing/test_cases.csv
```

The layer checker parses static Python imports, including relative and package-qualified imports. Dynamic dependency injection and service-level authorization require independent inspection and tests. The trace checker validates the two directions of each requirement–case link, source file references, named supporting tests and verification methods. It reports the recorded implementation and pass counts independently of link consistency. Add `--release` for a final review that requires completed requirements to have implementation paths and passing cases; record a reason for each deferred requirement.

**Provenance.** The team reported that the prior LT5–7 artifacts are unavailable. These replacement tools are new project work. Their output can support current engineering decisions. They cannot reconstruct earlier estimates, reviews, defects or approvals.

**Project management.** `pm_toolkit.py pert OPTIMISTIC LIKELY PESSIMISTIC` returns a weighted duration and its estimated standard deviation in the input unit. `pm_toolkit.py risk LIKELIHOOD IMPACT` multiplies the SE register’s two 1–5 ratings. `pm_toolkit.py fp --entry CATEGORY COMPLEXITY COUNT` sums unadjusted function points across repeated entries. Supply actual team estimates and component counts, then retain the dated inputs with the result. None of these commands publishes or alters project records.
