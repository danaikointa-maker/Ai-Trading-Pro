# Development Office — scoped autonomy, first implementation

Date: 2026-11-28. U12 supporting contract/prototype only. No deployed scheduler, worker or approval server is claimed.

## Existing owners and gap analysis

- Trading Pro V4 owns U00–U18 and remains the only trading work queue. U12 owns the shared Office boundary.
- `danaikointa-maker/no7_ai_dev_team_plan` already owns Office tenant/project membership, OIDC authentication (`apps/api/no7_api/auth.py`), authorization (`policy.py`), `AuditLog` and the React dashboard. Current source inspection found no durable task worker or approval workflow. Extend those modules in that repository; do not add an Office backend/database to Trading Pro.
- V4 planning branch does not contain the older local `integrations/no7_dev_team/contracts.py`; do not copy the dirty root checkout wholesale.
- New pure `packages/shared_schemas/dev_office.py` classifies development proposals only. It cannot authorize or execute an operation and is not imported into runtime. Its fingerprint binds tenant/project/task/repository/base/patch/action/environment/file scope.

## Permission profile proposed for activation

| Scope | Default |
|---|---|
| Assigned source read, code edits, local commits and sandbox tests | Autonomous in isolated worktree, within assigned paths and budgets |
| Create PR | Autonomous after checks and independent review; no merge implied |
| Security/auth/risk/execution/broker/config/persistence code changes | Human review required; preparation and tests may happen in isolation |
| Merge, deploy, service restart, DB migration, DNS/Cloudflare/firewall, permissions, installing dependencies, paid model budget or external publication | Specific human approval required |
| Broker commands including Demo/Live, reading secrets, arbitrary shell, granting own rights or unknown operations | Denied to Development Office; broker operations retain their separate trading authorization path |

This table is intended application policy, not an OS sandbox or extra Codex permission. The current tool host's permission prompts are independent; an application dialog cannot override them. Do not run the agent as administrator/root or grant global sudo to implement this workflow.

## Required enforcement before activation

The existing Office API authenticates the human using OIDC and checks active tenant/project membership on both create and approve. Only designated project owners/release approvers may approve; a worker/requester cannot approve its own request. Never accept actor, role or approval authority from browser JSON. Denial/revocation must be available.

Store a durable request scoped to tenant/project/task/host/action/base SHA/patch hash/exact arguments, acceptance receipts, rollback, cost and expiry (at most 15 minutes). The modal displays these values, diff and impact. A server-side transaction consumes one approval exactly once and enqueues a job atomically. Changed commit/scope, expired grant, revoked membership or replay rejects execution. Browser state/localStorage is never an approval receipt. An ambiguous execution result requires reconciliation, not an automatic retry.

Use an ordinary dedicated OS account and isolated worktrees/containers, explicit tool/command allowlists, no trading credentials, bounded network and filesystem access. Resolve paths on the worker, reject symlinks/reparse-point escapes, inspect actual changed paths and command effects; file-name classification alone is not enforcement. Sandbox tests must have no broker/network credentials and must not execute unreviewed test code on the host. Recheck policy at dispatch and immediately before each side effect.

Use the existing Office audit store for request/approve/reject/expire/claim/start/result/reconcile receipts. A single coordinator leases tasks with heartbeat, version/fencing and bounded attempts; independent reviewer has no deploy authority. Start with 2 development workers and 1 reviewer; keep one merge writer. Default retry limit 2, wall time 30 minutes per task, paid-model budget 0 until explicitly configured. Retain the canonical task register; do not invent a second backlog.

## Delivery sequence

1. **Delivered locally:** shared pure proposal classifier, fingerprint invariants and fail-closed unit tests. The dialog in `approval-preview.html` is a standalone mock with no network calls, persistence or execution authority. Browser visual behavior is NOT TESTED.
2. **Next, Office repository:** durable task/approval migrations integrated with existing memberships and audit, denial/replay/expiry/revocation/concurrency tests.
3. **Then:** authenticated dashboard modal plus queue/resume semantics, tested against the approval API. No UI-only approval or automatic admin role.
4. **Then:** isolated Windows/VM100 workers with bounded tools, leases/checkpoints/budgets and independent reviewer; demonstrate a docs-only job through review and a rejected/expired protected job.
5. **Finally:** separately approved staging install and identity/Cloudflare verification. No production deployment or trade is granted by this document.

## Verification and rollback

Focused test command: `.venv/Scripts/python -m pytest tests/test_dev_office_policy.py -q` (use the existing shared interpreter when working in a worktree). Results are recorded in the V4 register. Unknown actions/environments, path traversal and secret paths fail closed; protected paths require approval; changes to scope/patch change the fingerprint.

Rollback removes the shared contract/tests and this prototype/documentation. No runtime import, route, migration, service, credential, broker or deployment was changed.
