# ServiceNow AI ITSM workflow

[Project](../../README.md) · [Technical workflows](../WORKFLOWS.md) · [Setup](../SETUP_GUIDE.md)

Download [index.html](index.html) and open the saved file in a browser. Select **Fit** for the full graph or **Follow** to track the current node. Drag to pan and scroll to zoom. Select a node or choose **Details** to pause and inspect the underlying modules. Selecting a node outside the current path switches to a scenario that reaches it.

The canvas combines 100 underlying steps into 51 visible nodes. The seven main and four additional test paths use sample data. The animated README image shows the primary path and alternate connections.

For n8n, import [ITSM-Canvas.json](ITSM-Canvas.json) from a file into a new empty workflow. Keep it unpublished. Set the Scenario node’s scenario field to one exact value below and execute from the manual trigger. Unrecognized values follow the approval path.

These are educational simulations. n8n uses Edit Fields and IF nodes, not live service integrations. The scripts, credentials, PDI records and email addresses are not packaged. The browser follows the equivalent paths without connecting to n8n. Independent analytics and event handling are illustrated in sequence for readability. The VPN and historical DNS examples are separate.

## Local n8n checks

| Scenario | Executed nodes | Last node |
| --- | ---: | --- |
| `success` | 83 | Sign out |
| `denied` | 48 | No access |
| `bad-key` | 34 | Hook failed |
| `replay` | 37 | Replay blocked |
| `mail-failed` | 83 | Sign out |
| `fallback` | 84 | Sign out |
| `rules` | 84 | Sign out |
| `duplicate` | 64 | Already notified |
| `dry-run` | 72 | Dry run only |
| `rejected` | 75 | Review rejected |
| `recovery` | 84 | Sign out |


## Key distinctions

- Dashboard API requires a reason when rejecting. The inbound platform callback has a separate request contract.
- ApprovalManager sends the approved callback directly. The asynchronous Process Approval Callback rule handles rejected records with a pending callback status.
- The decision commits before email delivery. A failed email does not undo the decision.
- The exported incident rule triggers on state changing to 6 and checks current state 6 or 7. The exported 75% SLA warning flow is inactive.
- The module names refer to the inspected update set and backend source snapshot. Execution is illustrative, not a live trace.

## Reference by subsystem

### Workspace & transport

- **Start demo** · `n8n Manual Trigger` — Trigger a sample execution. No network, credentials, email deliveries or writes to the PDI.
- **Scenario** · `Edit Fields` — Choose a scenario. The n8n workflow uses the same branches as this viewer.
- **VS Code** · `Repository root` — Configure local secrets privately. Apply migrations before launching the three processes.
- **ngrok** · `HTTPS callback transport` — Terminal 2 runs ngrok http 8000. Restrict ingress to the intended callbacks and configure the outbound URL in the PDI.
- **Workspace** · `frontend/server.mjs` — Terminal 3 runs node frontend/server.mjs. Open 127.0.0.1:5177. The bridge reads /openapi.json to build the API forms.
- **Request access** · `Workspace · Access` — Provide a business justification for incident access. The requester can submit only for their own account.
- **Review request** · `Identity Management Dashboard` — The authorized reviewer examines the business reason and chooses approve or reject. The dashboard requires a reason for a rejection.
- **HTTPS tunnel** · `ngrok → FastAPI` — The developer instance reaches the backend through the configured public HTTPS route. The browser is not the callback sender.
- **Report VPN** · `POST /api/v1/incidents` — Example INC0010081 starts with a laptop unable to connect to the corporate VPN. The request contains a natural-language issue.
- **Peer review** · `GET /candidates/pending` — An authorized second person inspects the exact snapshot and any residual duplicate evidence.
- **Sign out** · `POST /api/v1/auth/logout` — Revoke the session family and clear tokens and local response history.
- **No access** · `Workspace` — Rejection is committed and reported. Incident intake remains unavailable.

### FastAPI

- **FastAPI** · `app/main.py` — Terminal 1 starts python -m uvicorn app.main:app on 127.0.0.1:8000.
- **Register** · `api/v1/endpoints/auth.py` — Validate the registration request, apply abuse controls and hash the password in the authentication service.
- **Check OTP** · `application/auth/service.py` — Verify the submitted code. A verified email alone does not confer ServiceNow access.
- **Sign in** · `POST /api/v1/auth/token` — Issue the token pair for an authenticated session. Protected requests attach the access token. Refresh rotates the refresh token.
- **Create request** · `ApprovalIntegrationService` — create_manual_approval coordinates the local pending record and the remote ServiceNow request.
- **Sync request** · `ServiceNowApprovalService.create_request` — Send the approval details to the companion app. A failed sync needs recovery instead of an untracked second request.
- **Verify hook?** · `api/dependencies/webhook_auth.py` — POST /api/v1/servicenow/callback uses verify_webhook and X-API-Key. The dashboard session and employee Bearer token do not authorize this webhook.
- **Parse decision** · `api/v1/endpoints/approval.py` — ApprovalCallbackRequest validates the body. The endpoint delegates to ApprovalService.process_callback.
- **Still pending?** · `ApprovalService._validate_callback` — Accept only a valid pending request. A replay must stop before a new commit or notification.
- **Grant access?** · `application/approval/service.py` — Choose the approved or rejected handler. Approval requires the provisioned ServiceNow user reference.
- **Load recipient** · `ApprovalService._send_decision_email` — Retrieve the persisted recipient after commit. Choose the template from the accepted action, not a client-supplied recipient.
- **Log mail error** · `ApprovalService._send_decision_email` — The decision remains committed even if notification fails. An email failure is not a reason to replay the approval.
- **Return 2xx** · `Approval callback response` — An accepted callback returns success independently of the post-commit notification outcome.
- **Authorized?** · `api/dependencies/incident.py` — Only the approved and linked user can enter the protected incident workflow. A rejected request ends here.
- **Check caller** · `application/incident/service.py` — Verify eligibility and derive the ServiceNow caller from the mapped identity rather than trusting a supplied caller ID.
- **Validate fields** · `application/incident/mappers/servicenow.py` — Check network and VPN fields. Validate impact and urgency before creating the incident.
- **Check member** · `infrastructure/servicenow/assignment_service.py` — Validate the group and direct assignment only when a unique active member is eligible.
- **Resolution API** · `api/v1/endpoints/resolution.py` — The authenticated /api/v1/servicenow/incident/resolution/callback endpoint delegates to IncidentResolutionService.
- **Match caller** · `application/incident/resolution_service.py` — Resolve the platform user by ServiceNow caller sys_id. Unknown or ineligible recipients do not receive the update.
- **Deduplicate** · `application/problem/service.py` — Merge by sys_id. The five DNS tickets are the evidence subset, not the full later dry-run dataset.
- **Compare cases** · `application/problem/duplicate_detector.py` — Check existing links, cause and infrastructure. Blocking conflicts prevent creation. Preserve residual evidence when human confirmation is needed.
- **Submit eligible?** · `application/problem/creation_contract.py` — The later dry run yields no writes. In the original approved case a qualified candidate may proceed to submission.
- **Approve run?** · `application/problem/access_policy.py` — Enforce role checks and no self-review. Rejection ends the path before any Problem write.
- **Preflight** · `application/problem/execution_service.py` — Revalidate current evidence and duplicate inventory immediately before execution.
- **Reply received?** · `Candidate execution` — When the outcome is uncertain, reconcile instead of blindly issuing a second create.
- **Cause routing** · `application/problem/routing_service.py` — The DNS cause indicates Network Support. One eligible member receives assignment. A retry returns already_assigned.
- **Replay blocked** · `ApprovalService` — Do not rewrite an already processed decision or send another notification.
- **Already notified** · `Resolution service` — An event previously sent ends this branch without sending another resolution email.

### PostgreSQL

- **Migrate** · `Alembic · PostgreSQL` — python -m alembic upgrade head prepares the database schema.
- **Account** · `PostgreSQL · users` — Store the account and verification state. This simulation never generates or retains a password.
- **Save pending** · `UserApprovalRepository` — Create the manual approval in PostgreSQL before synchronizing it with ServiceNow.
- **Save reference** · `ApprovalService.update_servicenow_reference` — Associate the returned ServiceNow reference with the local approval. The callback later checks both IDs.
- **Lock approval** · `repositories/user_approval.py` — Look up and lock the target by platform user ID plus ServiceNow request number. A processed record must not trigger another decision email.
- **Link identity** · `_process_approved_callback` — Update the user mapping and the approved record in the same transaction.
- **Save rejection** · `_process_rejected_callback` — Persist the negative decision and reason without granting access.
- **Commit** · `AsyncSession.commit` — Commit the decision first. A database failure rolls back the transaction and prevents the notification attempt.
- **New event?** · `IncidentResolutionRepository.register_event` — Reserve the event ID. A duplicate already sent does not trigger another email.
- **Persist event** · `IncidentResolutionEvent` — Commit the new resolution event before notification. Track the result separately.
- **Snapshot** · `POST /candidates/submit` — Store the evidence IDs and immutable snapshot digest for an eligible candidate.
- **Checkpoint** · `PostgreSQL · creating` — Persist the execution state and correlation reference before attempting the remote create.
- **Verify record** · `PostgreSQL · created` — The separate DNS exercise returned PRB0040003. Retain its identity before linking the evidence.
- **Review rejected** · `Candidate decision` — Persist rejection and stop before the native Problem write.

### ServiceNow

- **User lookup** · `sys_user` — A unique eligible existing identity can be linked automatically. This tour follows a verified requester with no eligible match.
- **Insert request** · `Approval request table` — The new record gets a ServiceNow request number. This is a different identifier from the platform user ID.
- **Queue event** · `BR · Approval Request Events` — After insert, queue approval_created and process creation analytics. Approval Created Handler logs the event. On updates this rule queues approval_changed and updates lifecycle metrics.
- **Load queue** · `Dashboard API · GET /data` — Get Dashboard Data delegates to the DashboardDataService Script Include to supply the Identity Management Dashboard.
- **POST /approval** · `Dashboard API · Update Approval` — Validate sysId and action. Reject a missing reason for reject. Use GlideRecordSecure to fetch the request under access controls.
- **Pending only** · `GlideRecordSecure.update` — The resource refuses a non-pending request with 409. An accepted decision changes the approval field and triggers server-side rules.
- **Approve?** · `BR · Process Approval Request` — This after-update rule requires a change from pending. It calls ApprovalManager.approve or .reject. AnalyticsStateService also records the decision.
- **Validate user** · `ApprovalManager.approve` — ValidationService.validateApproval checks the record and provisioning state before an approved request can proceed.
- **Map fields** · `UserProvisioningService.mapApprovalToUser` — Map the request fields into a user object. createUser checks for an existing user before inserting a new sys_user.
- **Resolve user** · `UserProvisioningService.createUser` — Reuse a matched identity or insert a new user. A successful result supplies the ServiceNow sys_id.
- **Mark approved** · `ApprovalRequestService.markApproved` — Populate approval and provisioning fields. ApprovalManager directly invokes the approval callback and saves the result afterward.
- **Approval send** · `CallbackService.sendApprovalCallback` — Build the approved payload using fastapi_user_id, approval_request_number, action and servicenow_user_sys_id.
- **Record rejection** · `ApprovalManager.reject` — ValidationService.validateRejection checks the decision. ApprovalRequestService.markRejected records the reason. No user is provisioned.
- **Async rule** · `BR · Process Approval Callback` — This asynchronous business rule exits unless the approval is rejected AND callback status is pending. It is not the approved path.
- **Claim callback** · `ApprovalRequestService.markCallbackProcessing` — Set processing and update with workflow disabled. This avoids recursively firing the same workflow for the status change.
- **Rejection send** · `CallbackService.sendRejectionCallback` — Build the rejected payload with the request reference, platform user ID and reason. No ServiceNow user ID is required for rejection.
- **REST Message** · `FastAPI Callback · sn_ws.RESTMessageV2` — CallbackService serializes the payload and executes the outbound REST message with the configured integration header. The endpoint receives approved or rejected, not the UI verbs approve or reject.
- **Record result** · `ApprovalRequestService.markCallbackSuccess` — CallbackService checks HTTP status. ApprovalManager saves the approved record. On rejection the async rule saves the callback result.
- **GET /summary** · `Analytics API · GlideAggregate` — A separate dashboard read summarizes approval and provisioning state. AnalyticsStateService maintains lifecycle data. This read does not authorize access.
- **POST /resolve** · `Incident Assignment Routing` — The Resolve Incident Assignment scripted resource invokes IncidentAssignmentResolver.resolve to determine assignment references.
- **INC0010081** · `ServiceNow · incident` — Create the native ticket with impact 2 and urgency 2. Priority and SLA are native decisions. The exported 75 percent warning flow is inactive.
- **Agent resolves** · `Service Operations Workspace` — Illustrative continuation. The agent records resolution details and changes incident state to Resolved.
- **Resolution rule** · `BR · Incident Resolution Callback` — The exported async trigger is state changes to 6. Its script also checks that the current state is 6 or 7 before sending.
- **Send resolution** · `IncidentResolutionCallbackService` — sendResolutionCallback dispatches the event with incident reference, caller, time and close notes.
- **Read history** · `infrastructure/servicenow/problem_service.py` — Switch to the separate inventory case. Read bounded platform-created records in state 6 or 7, filtered by resolution and closure dates.
- **Create Problem** · `ServiceNow · problem` — The native write may succeed even if its response never reaches the client.
- **Reconcile** · `Correlation lookup` — This branch finds one verified match by correlation ID. Ambiguous results would remain unresolved.
- **Link incidents** · `infrastructure/servicenow/incident_link_service.py` — Read back each association and checkpoint it. Resume only eligible remaining links after a partial failure.
- **Close Problem** · `PRB0040003 · ServiceNow` — Priority 3 followed from impact 2 and urgency 2. The agent documented remediation and closed the PDI exercise.
- **Hook failed** · `ApprovalRequestService.markCallbackFailed` — A failed webhook check prevents a committed approval and decision email. The outbound error is recorded separately from user provisioning.

### AI & RCA

- **Gemini ready?** · `AI orchestration` — Attempt the primary provider. If unavailable, try Ollama. The demo chooses a branch using the scenario field.
- **Gemini** · `Primary model` — Predict category, subcategory, severity and routing hints for validation.
- **Ollama ready?** · `Local AI provider` — If the local provider is unavailable too, fall back to deterministic rules.
- **Ollama** · `Secondary model` — Generate a structured prediction locally using the same output contract.
- **Rules** · `Deterministic fallback` — Apply rule-based classification when neither model is available.
- **Group symptoms** · `Recurring pattern detection` — Identify recurring inventory timeouts across workers A to E. The later run also included a payment connection-pool incident pattern.
- **Root cause** · `application/problem/rca_evidence.py` — The retired endpoint remained in local DNS caches after migration. Flushing the cache was a workaround. TTL review was a proposed fix.
- **Dry run only** · `POST /api/v1/problems/analyze` — The later 16-incident run found two patterns requiring review. No ServiceNow Problem was created.

### Email · Resend

- **Verify email** · `verification.html` — EmailTemplateRenderer combines the verification message and base template. Resend carries the one-time code.
- **Which email?** · `infrastructure/email/renderer.py` — Render the appropriate transactional template inside base.html. No user records or addresses are embedded here.
- **Access granted** · `access_approved.html` — Render the approved notification including the request number.
- **Access denied** · `access_rejected.html` — Render the rejection notification with a reason where supplied.
- **Accepted?** · `EmailService.send_email · Resend` — The Resend provider returns a send result. Provider acceptance does not prove inbox delivery.
- **Accepted** · `providers/resend.py` — Record the successful send attempt. This example does not contact Resend.
- **Ticket receipt** · `incident_created.html` — After successful creation the backend attempts confirmation. A delivery failure must not create a second incident.
- **Resolution mail** · `incident_resolution.html` — Attempt the resolution email. This differs from the ticket creation message and from native agent notifications.

Icons from [Lucide](../../frontend/LICENSE-Lucide.txt) and [Simple Icons](https://simpleicons.org/).
