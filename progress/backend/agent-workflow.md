# Repository agent workflow progress

[Plan](../../plans/backend/agent-workflow.md)

## 2026-11-30 · GUIDE-01 · Complete

- Git lists one tracked agent guide at the repository root. Reviewed it alongside the requirements, project structure, plan and progress indexes, design indexes, API handoff, and rules for publishing and deployment.
- Updated [AGENTS.md](../../AGENTS.md) with task-specific reading paths, a rule to update requirements for new requested behavior, linked plan and progress conventions, verification by change type, and a requirement to commit and push every completed change with all in-scope files.

## 2026-11-30 · GUIDE-02 · Complete

- Verified 42 relative links and heading anchors against tracked files or files included in this change. Walked the guide for a new public page, an admin regression, a shared API change, and a documentation correction. Each path identifies the resources, records, and checks to use. The guide distinguishes GitHub publishing from hosted deployment.
- `git diff --check` passed. Reviewed `.gitignore` and verified the local environment file is excluded. This update affects repository documentation.
