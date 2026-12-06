---
name: pstack-workflow
description: >
  Apply pstack engineering playbooks using the
  local agent roles, model routing, permissions,
  and repository policies.
---

# Pstack Workflow Adapter

## Source

Read upstream workflows from:

~/.agents/skill-sources/pstack/skills/

Read only the selected playbook and relevant
principles or supporting skills.

## Policy precedence

Repository instructions, global AGENTS.md,
agent permissions, and user authorization
take precedence over upstream workflows.

## Delegation

Use existing local agent roles:

- Investigation: explore
- Root-cause analysis: debugger
- Implementation: build / implementer
- Independent verification: reviewer
- Durable project knowledge: pcm

Use models configured by the harness.
Do not use upstream hardcoded model identifiers.
In T3 Code, resolve role targets with `role-payload <role>` (pass `--provider codex|antigravity` for cross-provider roles) and use `delegate_task` with `isolation:"worktree"` for isolated runs.

## Execution

- Select the smallest applicable playbook.
- Delegate only when it materially improves
  throughput or verification.
- Respect the existing Review Budget.
- Do not create redundant tests.
- Preserve the project issue tracker.
- Do not commit, push, merge, or deploy
  beyond the user's authorization.
- Use the existing handoff workflow
  for session continuation.
- In T3 Code eval/ablation audits (`no-prose`, `poteto-mode`, `arena`), verify file reads and leaks with `t3_thread_read(threadId, view:"activity")` instead of scanning local `agent-transcripts/`.

Do not invoke an unavailable agent or tool.
Adapt the workflow to the current harness.
