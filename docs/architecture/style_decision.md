# Architectural style decision

The decision concerns the shared classroom service. Scores range from 1 (poor fit) to 5 (strong fit). The weights and scores come from the team's earlier manuscript. Each total is the sum of weight × score.

| Criterion | Weight | Trusted host + PostgreSQL | Independent SQLite per client | Direct client-to-cloud database |
| --- | ---: | ---: | ---: | ---: |
| Shared authoritative data | 0.40 | 5 | 1 | 5 |
| Host-only credentials and enforcement | 0.40 | 5 | 4 | 1 |
| Simplicity without internet | 0.20 | 2 | 5 | 1 |
| Weighted total | 1.00 | 4.4 | 3.0 | 2.6 |

The shared-host design wins because one service can check a request and commit the point and inventory changes together. Independent installations cannot agree on remaining stock. A directly connected client would require its own database access policy. The released demo also uses SQLite **behind the gateway**, which preserves the client/service boundary while allowing a demonstration without a hosted database.

[Host and persistence decision](adr/ADR-001-trusted-host.md) · [Layer and tool decision](adr/ADR-002-layer-and-evidence-checks.md) · [Context diagram](../srs/figures/context.png) · [Container diagram](../srs/figures/containers.png) · [Layers](../srs/figures/layers.png)
