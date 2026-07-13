# Working on TOKSO BOT

Before changing code, read these sources in order:

1. `docs/superpowers/specs/2026-07-13-tokso-bot-design.md` (approved product design).
2. `docs/superpowers/plans/2026-07-13-foundation-device-fleet.md` (completed milestone 1 plan).
3. `docs/superpowers/plans/2026-07-13-workflow-engine.md` (completed milestone 2 plan; current reference until the next plan).
4. `docs/PROJECT_STATUS.md` (verified current state and blockers).
5. `docs/WORK_LOG.md` (implementation and verification history).

Preserve user-authored and unrelated working-tree changes. Work on the assigned branch/worktree,
inspect `git status` before editing, commit only intentional scope, and never push, merge, rebase, or
delete a worktree unless the task explicitly authorizes it.

Use test-driven development: add a focused failing test, confirm the expected RED failure, implement
the minimum change, and confirm GREEN. Before a handoff run the full offscreen `python -m pytest`
suite,
`python -m ruff check .`, `python -m mypy src`, and `git diff --check`. Review the final diff and
update `docs/PROJECT_STATUS.md` and `docs/WORK_LOG.md` with fresh, exact evidence.

Keep verified behavior separate from approved or planned behavior. Do not describe roadmap items as
implemented. Maintain the boundaries in `docs/ARCHITECTURE.md`: UI code does not invoke subprocesses,
and domain code does not import Qt.

Never store credentials, tokens, cookies, private keys, device secrets, or personal data in source,
fixtures, documentation, logs, or screenshots. Treat a device serial, device model, product
identifier, transport identifier, and device fingerprint as sensitive unless the user explicitly
authorizes publication. Never implement CAPTCHA, OTP, MFA, platform-security, or account-verification
bypasses. A workflow may pause for legitimate manual operator intervention.
