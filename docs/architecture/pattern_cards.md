# Design pattern cards

| Pattern | Problem and implementation | Trade-off | Verification |
| --- | --- | --- | --- |
| Observer · behavioral | Dashboard, history and incentives depend on the same snapshot. Workspace.subscribe registers callbacks and Workspace.publish invokes them. Shell subscribes its view builders and render callback. | Each publication can redraw several views. Listeners must share the workspace lifetime. | test_workspace_ui.py · test_service_command_refreshes_all_observers_and_exposes_undo |
| Command · behavioral | A later session needs enough information to reverse a transaction. The repository records the actor, action, prior state and version in undo_changes. The change.undo command dispatches to the repository's undo method. | An intervening operation may invalidate the inverse. Undoing an applied incentive also requires confirmation of the external correction. | test_business_repository.py · test_request_workflow_and_manual_application_undo |
| Adapter · structural | Workspace needs application operations and receipts while the transport sends HTTP requests and returns response bodies. LooplyClient exposes send for login, workspace and command requests, decodes replies and translates failures into client exceptions. | A lost write response leaves completion uncertain. The create path must keep a stable request key across retries. | test_workspace_ui.py · test_service_translates_malformed_and_error_responses and test_create_retry_keeps_id_and_new_form_gets_new_intent |

[Observer roles](../srs/figures/observer.png) · [Command roles](../srs/figures/command.png) · [Repository adapter roles](../srs/figures/adapter.png)

The adapter diagram shows the persistence boundary. BusinessRepository and SQLiteBusinessRepository also adapt the common business operations to their respective storage engines. Both repository test modules exercise the same request and undo semantics.
