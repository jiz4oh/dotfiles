---
name: project-knowledge
summary: "Discover, interview for, and maintain high-value project decision knowledge as repository-local Markdown under `.agents/knowledge/`: invariants, rationale, authority boundaries, compatibility constraints, transitional states, and acceptance criteria that agents cannot safely infer from repository inspection alone."
description: Use when initializing, refreshing, or auditing Project Knowledge for an existing codebase. Inspect the repository first, detect non-obvious boundaries and risky ambiguities, interview the user for missing rationale and intent, then write a small set of focused knowledge files under `.agents/knowledge/`. Do not merely print the proposed knowledge in chat and do not generate a repository summary.
---

# Project Knowledge

Build a small, curated set of **decision-relevant project knowledge** for future agents.

The output is not a README, architecture inventory, repository summary, or documentation rewrite.

The goal is to preserve facts whose absence could cause a capable agent to make a materially wrong decision **even after inspecting the repository**.

## Primary objective

Optimize for knowledge that answers questions such as:

- Why must this boundary remain separate?
- Which system or identifier is authoritative?
- Which apparently equivalent concepts are not interchangeable?
- What does a successful build, health check, or unit test *not* prove?
- Which legacy behavior is still required, and under what condition may it be removed?
- Which path is temporary versus the intended long-term architecture?
- What acceptance evidence is required before declaring a change compatible or complete?
- What mistake would a reasonable future agent be likely to make here?

A useful Project Knowledge entry should usually prevent a specific class of wrong implementation, release, migration, operational, or compatibility decision.

## Core admission test

Store a fact only when at least one of these is true:

1. A reasonable agent could inspect the repository and still reach the wrong conclusion.
2. The rationale behind the current design is not encoded clearly in code or tests.
3. Changing the behavior casually could create production, compatibility, migration, data-integrity, release, or operational risk.
4. Two or more concepts look interchangeable in code but have different semantics.
5. The project is in a transitional state that static code alone does not explain safely.
6. An important acceptance criterion cannot be inferred from build/test/health success alone.
7. A source-of-truth or authority boundary is easy to misunderstand.
8. A historical decision has created a constraint that is still active today.

Do **not** store something merely because it is important.

## What this skill must not produce

Do not produce a generic project summary such as:

- framework and dependency lists;
- obvious entry-point inventories;
- directory maps;
- facts copied from README;
- package versions that are trivially discoverable;
- descriptions of code that agents can re-read cheaply;
- broad prose explaining what the repository does without decision value.

Bad output:

```md
# Current facts
- This project uses Rails.
- Sidekiq handles jobs.
- Redis is configured.
```

Better output:

```md
# Job execution contract

`CriticalSettlementJob` must remain idempotent across process retries because the
provider can acknowledge a request after our timeout. A timeout is not evidence
that the provider rejected the operation.

Do not replace the idempotency key with a per-attempt UUID.
```

The second entry changes future decisions. The first mostly restates the repository.

# Knowledge layers

Classify every candidate before storing it.

## AGENTS.md / repository instructions

Use for **agent behavior rules**, such as:

- coding conventions;
- language requirements;
- required tests;
- prohibited actions;
- review procedure;
- formatting or documentation rules.

Do not duplicate these into Project Knowledge unless their underlying **project rationale** is itself valuable knowledge.

## Project Knowledge

Use for current, curated project truth that affects decisions, especially:

- architecture invariants;
- design rationale;
- semantic distinctions;
- source-of-truth boundaries;
- compatibility contracts;
- release invariants;
- acceptance models;
- operational assumptions;
- legacy retention reasons;
- transitional architecture;
- migration completion criteria;
- known misleading abstractions;
- failure modes future agents are likely to misunderstand.

## Long-term memory systems such as OpenViking

Use for broad historical recall:

- old conversations;
- debugging sessions;
- prior rejected ideas;
- incident timelines;
- implementation history;
- large volumes of potentially relevant context.

Promote historical memory into Project Knowledge only when it still constrains present decisions.

# Repository-local storage contract

Project Knowledge is a **repository artifact**, not merely conversational output.

The canonical storage root is:

```text
.agents/knowledge/
```

When this skill creates, refreshes, or audits knowledge, it must **write the resulting Markdown files to that directory in the current repository**. Creating the files is part of completing the task.

Do not stop after showing proposed Notes, Plans, or Todos in the conversation.

## Required layout

Use this layout unless the repository already has a compatible structure under `.agents/knowledge/`:

```text
.agents/knowledge/
├── notes/
│   ├── <decision-domain>.md
│   └── ...
├── plans/
│   ├── <transition-or-migration>.md
│   └── ...
└── todos.md
```

Rules:

- Put durable/current decision knowledge in `notes/`.
- Put staged transitional work in `plans/` only when a Plan is warranted.
- Put cross-session unresolved actions in `todos.md` only when durable Todos exist.
- Do not create empty category files or directories solely to satisfy the layout.
- Use lowercase kebab-case filenames derived from the decision domain, for example `message-identity-and-correlation.md`.
- One file should cover one coherent decision domain.
- Prefer multiple focused files over one `project-knowledge.md` catch-all.

## Existing repository knowledge

Before initializing, inspect `.agents/knowledge/` if it exists.

If it already contains knowledge:

- treat those files as the current **agent-facing knowledge set**, not as the sole source of project truth;
- validate them against code, tests, repository docs, CI/release configuration, and explicit user confirmation;
- switch to Refresh or Audit behavior instead of creating a parallel set;
- preserve useful filenames where practical;
- update files in place when the decision domain is unchanged;
- delete stale files only when they are clearly obsolete or superseded;
- do not duplicate the same knowledge in a second file.

## Write discipline

After the interview and curation phases:

1. create `.agents/knowledge/` if needed;
2. write or update the selected Note/Plan/Todo files;
3. remove files that Audit/Refresh has explicitly classified as stale when safe to do so;
4. verify the written files exist and contain the intended content;
5. only then provide a concise conversational summary of what changed.

The conversation response is a report about the repository changes, **not the primary storage location for the knowledge itself**.

If repository writes are unavailable, state that limitation explicitly and provide the exact intended paths and contents instead of pretending the knowledge was persisted.

\n# Relationship to `docs/` and other repository sources\n\n`.agents/knowledge/` is an **agent-facing decision cache**, not a second documentation system.\n\nIts purpose is to compress high-value decision constraints from richer sources into short notes that an agent can load or pin quickly.\n\n## When `docs/` already contains useful material\n\nPrefer this flow:\n\n```text\ncode / tests / docs / ADRs / runbooks / CI / user interview\n                    ↓\n              curate decision delta\n                    ↓\n          .agents/knowledge/\n```\n\nDo not copy or paraphrase an entire document into Project Knowledge.\n\nInstead:\n\n- extract only the invariant, semantic distinction, acceptance boundary, or rationale that affects future decisions;\n- link to the canonical document in `References`;\n- keep the note independently understandable without reproducing the source;\n- if a source document already states the decision clearly and is cheap for agents to find, omit the knowledge note unless pinning it materially reduces risk or retrieval cost.\n\nExample:\n\nSource document:\n\n```text\ndocs/wechat-send-flow.md\n```\n\nProject Knowledge should not restate the full send flow. It may contain only:\n\n```md\n# Message identity contract\n\n`localref` is the local correlation identity for an outbound message. Do not\nsubstitute hook-observed `svrid` or infer quote/reply targets from content.\n\nMistake prevented: attaching replies to the wrong outbound message.\n\nReferences:\n- `docs/wechat-send-flow.md`\n```\n\n## When `docs/` is absent, sparse, or incomplete\n\nDo **not** require documentation to exist before creating Project Knowledge.\n\nRepository truth may instead come from:\n\n- code and tests;\n- CI/release configuration;\n- deployment manifests;\n- schemas and migrations;\n- issue/plan files already in the repository;\n- runtime behavior established by reliable evidence;\n- explicit user interview answers.\n\nWhen an important invariant is learned only from interview and is not documented elsewhere, it is valid to store it directly in `.agents/knowledge/`. Mark the provenance clearly, for example:\n\n```md\n## Provenance\nConfirmed by project maintainer during Project Knowledge interview.\n```\n\nDo not invent a `docs/` reference merely to fit the template.\n\nIf the knowledge is broad, durable, and useful to humans as well as agents, recommend promoting it into `docs/` or an ADR, but **do not block Project Knowledge creation on that promotion**.\n\nOnce a canonical human-facing document is later added, refresh the note so that:\n\n- the document becomes the primary reference;\n- duplicated explanation is removed;\n- `.agents/knowledge/` retains only the decision delta.\n\n## Authority rule\n\nProject Knowledge is never automatically more authoritative than current code, tests, or explicit repository documentation.\n\nWhen sources disagree:\n\n1. identify the conflict;\n2. determine whether the code, documentation, or knowledge is stale;\n3. ask the user only when the intended contract cannot be established safely;\n4. update `.agents/knowledge/` to match the confirmed current truth.\n\nDo not silently preserve stale knowledge merely because it already exists.\n\n# Note compression contract\n\nA Project Knowledge note should be **shorter and more decision-dense than its sources**.\n\nDefault target: roughly **50–200 words** and usually **10–30 lines**. Exceed this only when splitting the note would obscure one coherent decision domain.\n\nPrefer four compact elements:\n\n1. **Invariant** — what must be treated as true now.\n2. **Mistake prevented / decision consequence** — what a future agent must not conclude or do.\n3. **Why / evidence boundary** — only the rationale needed to make the constraint intelligible.\n4. **References / review trigger** — where to verify it and when it may become stale.\n\nAvoid:\n\n- narrative project history;\n- tutorials;\n- full architecture descriptions;\n- copied command examples unless the exact command is itself a contract;\n- duplicated sections from `docs/`;\n- exhaustive evidence lists.\n\nIf a note grows into conventional documentation, move the detailed explanation to `docs/` and reduce the note back to the decision delta.\n
# Modes

Determine the mode automatically.

## Initialize

Use when no meaningful Project Knowledge exists.

1. Inspect the repository.
2. Build a provisional model.
3. Identify risky ambiguities and undocumented invariants.
4. Interview the user only for missing rationale, intent, or acceptance criteria.
5. Curate aggressively.
6. Write focused Notes/Plans/Todos under `.agents/knowledge/` and verify the files.

## Refresh

Use when Project Knowledge already exists.

1. Read existing knowledge first.
2. Inspect current repository state and relevant changes.
3. Classify each existing item as `keep`, `update`, `remove`, or `uncertain`.
4. Detect changed invariants, completed transitions, stale baselines, and contradictions.
5. Interview only where current truth cannot be established safely.
6. Apply precise changes directly to `.agents/knowledge/` and verify the files.

Do not rewrite correct knowledge for style alone.

## Audit

Use when the user suspects the knowledge is low quality.

Evaluate each entry against these questions:

- Does it prevent a concrete wrong decision?
- Is it non-obvious after repository inspection?
- Does it contain rationale or only restate behavior?
- Is it scoped tightly enough?
- Is temporary state clearly marked as temporary?
- Can this be split into a more focused note?
- Is it duplicated by AGENTS.md, README, or obvious code?

Remove or rewrite low-value summary material.

# Phase 1: Repository reconnaissance

Inspect the repository **before** asking questions.

Prefer focused inspection over broad crawling.

Start with high-signal sources that exist:

- `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, repository-specific instructions;
- `README*`;
- architecture docs, ADRs, runbooks;
- application/runtime entry points;
- package manifests and lockfiles;
- CI/CD workflows;
- container/deployment configuration;
- release automation;
- schema and migrations;
- integration code;
- representative tests;
- issue/plan docs stored in the repository;
- OpenChamber project configuration;
- task runner / mise configuration.

For Rails projects, commonly inspect:

- `Gemfile`;
- `config/application.rb`;
- `config/routes.rb`;
- `config/database.yml`;
- `db/schema.rb` or `db/structure.sql`;
- `app/models`;
- `app/jobs`;
- service layers;
- `config/initializers`;
- environment/deployment configuration;
- Sidekiq / Active Job configuration;
- asset tooling when relevant.

Do not ask for facts the repository plainly answers.

# Phase 2: Build a provisional model

Internally identify:

- major runtime and architectural boundaries;
- main data/identity flows;
- external authority boundaries;
- release and deployment stages;
- validation/acceptance layers;
- legacy paths;
- active migrations;
- concepts with multiple identifiers or representations;
- code that looks redundant but may encode separate contracts;
- places where implementation reveals *what* but not *why*.

Do not immediately turn these observations into Project Knowledge.

First ask: **what could a future agent misunderstand here?**

# Phase 3: Detect candidate invariants and ambiguity

Look specifically for patterns that deserve investigation.

## Parallel implementations

Examples:

- `runtime.py` vs `debug.py`;
- old/new service classes;
- dev/stable images;
- primary/fallback readers;
- candidate/stable release paths.

Do not assume duplication means consolidation is desirable.

Ask whether they represent distinct contracts, environments, side effects, or release boundaries.

## Multiple IDs or representations

Examples:

- local ID vs server ID;
- internal UUID vs provider ID;
- source row ID vs imported row ID;
- draft/canonical artifact identifiers.

Determine which identifiers are stable, authoritative, provisional, or unsafe for correlation.

## Health / build / test boundaries

Look for places where a low-level success signal could be mistaken for full acceptance.

Examples:

- image builds successfully;
- process starts;
- health endpoint returns 200;
- bridge connects;
- unit tests pass.

Ask what these signals *do not* establish and what end-to-end evidence is required.

## Legacy retention

When code looks dead or duplicated, determine:

- why it still exists;
- who still depends on it;
- what evidence is required before removal;
- whether rollback or historical data requires it.

## Transitional architecture

Determine:

- current state;
- target state;
- temporary invariants during the transition;
- completion criteria;
- removal/review trigger.

## Release promotion

Determine whether stable release is:

- rebuild;
- retag;
- promotion of previously tested artifacts;
- deployment of a commit-specific candidate.

Capture artifact identity requirements when they matter.

# Phase 4: Interview for rationale, not inventory

If a `grilling` / `grill-me` style skill is available, use it for the interview loop. Otherwise follow this protocol.

## Interview rule

Prefer asking:

> Why must this remain this way?

instead of:

> What file implements this?

Before every question, establish what the repository already tells you.

Ask only about the missing semantic or decision layer.

## A question is justified only when

1. the answer cannot be established reliably from repository inspection;
2. the answer changes future decisions;
3. the answer is likely to remain useful beyond the current session;
4. the ambiguity has a plausible failure mode;
5. the answer maps to a specific knowledge note.

## Good interview question

> `runtime.py` and `debug.py` contain parallel runtime setup, while repository docs say both entry points must remain. Is this separation a deployment/runtime contract, or may shared implementation be extracted as long as the two entry points remain distinct? This matters because an agent may otherwise “clean up” the duplication by collapsing the two modes.

## Good acceptance question

> I found the container has a bridge health check. What does a healthy bridge *not* prove? Which real user-facing call paths must succeed before a runtime or WeChat version can be considered compatible?

## Good identity question

> The send path exposes `localref`, while hook events expose `svrid`. Which identifier is authoritative for correlating an outbound message with later reply/quote operations, and which substitutions are unsafe?

## Bad interview question

> Which runtime file is used in production?

If the repository already answers it, do not ask.

## Follow-up depth

When the user provides a constraint, ask for the rationale if it is still unclear.

When the user provides rationale, ask for the removal/completion criterion if the constraint appears temporary.

Stop when the remaining uncertainty would not materially change implementation decisions.

# Phase 5: Convert findings into decision knowledge

For every candidate, transform raw repository facts into the most useful decision form.

Prefer this structure:

1. **Invariant / current truth** — what must be treated as true now.
2. **Decision consequence** — what future agents must or must not conclude/do.
3. **Rationale** — why the invariant exists.
4. **Evidence boundary** — what signals are insufficient, when relevant.
5. **Review trigger** — when the knowledge should be revised or removed.

Example transformation:

Raw fact:

```text
runtime.py is production; debug.py is development.
```

Weak knowledge:

```text
Production uses runtime.py. Development uses debug.py.
```

Strong knowledge:

```md
# Runtime boundary

`runtime.py` and `debug.py` represent distinct runtime contracts and must remain
separate entry points. Shared implementation may be extracted only if the two
execution modes remain independently addressable.

Do not collapse them merely because setup code looks duplicated.

Review this note if the project adopts a single runtime contract.
```

# Phase 6: Curate aggressively

For each candidate fact, evaluate:

## Can the repository answer this safely?

If yes, omit it unless one of these applies:

- the obvious reading is misleading;
- the fact spans multiple layers and is expensive to reconstruct;
- the semantic distinction is easy to miss;
- the fact is safety-critical;
- the rationale is not encoded;
- agents have a plausible path to the wrong conclusion.

## Is this merely historical?

Prefer OpenViking or other long-term memory.

Keep only the current constraint created by that history.

## Is this an agent behavior rule?

Prefer `AGENTS.md`.

## Is this temporary?

Put it under transitional knowledge and include a review/completion trigger.

## Is this one coherent idea?

If not, split it into separate notes.

Do not create one giant “Project Overview” note containing unrelated constraints.

# Phase 7: Split by decision domain

Prefer several focused notes that can be pinned independently.

Good note boundaries include:

- Runtime Boundaries
- Release Promotion Model
- Compatibility and Acceptance
- Message Identity and Correlation
- Data Authority
- Migration State
- Legacy Retention Contract
- Provider Semantics
- Operational Safety Boundary
- Current Runtime Baseline

Avoid dumping all knowledge into headings such as “Current facts” and “Important constraints”.

A note should correspond to a future decision domain.

# Phase 8: Detect contradictions

Before finalizing, compare proposed knowledge against:

- existing Project Knowledge;
- repository instructions;
- current code;
- tests;
- CI/release configuration;
- user interview answers.

Do not silently choose one side when sources disagree.

Classify the conflict:

- documentation drift;
- implementation drift;
- stale knowledge;
- incomplete migration;
- uncertain authority.

Ask a targeted follow-up only if the conflict materially affects the final knowledge.

# Output model

Produce a **small set of focused entries**, not an encyclopedia.

For OpenChamber, use Notes / Plans / Todos only when each is genuinely useful.

Do not manufacture content to populate every category.

## Notes

Use Notes for active project truth and decision constraints.

Preferred template:

```md
# <Decision domain>

## Invariant
<What must be treated as true.>

## Decision consequence
<What future agents must not infer, combine, remove, or declare complete.>

## Why this exists
<Concise rationale that is not obvious from the repository.>

## Evidence / acceptance boundary
<What evidence is insufficient and what evidence is required, when applicable.>

## Review trigger
<When this note must be revised or removed.>

## References
- `path/to/relevant/doc`
```

Omit sections that do not add value.

### Note quality test

A good note should let a future agent answer:

> “What mistake would I make if I did not know this?”

If no concrete answer exists, the note is probably too generic.

## Plans

Use a Plan only when a staged transition itself is decision-relevant.

A good Plan contains:

- objective;
- current state;
- target state;
- invariants that must hold during transition;
- phases;
- completion criteria;
- rollback/safety boundary when relevant.

Do not use Plans as generic implementation checklists.

Example:

```md
# Payment migration

## Objective
Move all payment writes from `PaymentV1` to `PaymentIntent` without breaking
historical reads.

## Current state
- New writes use `PaymentIntent`.
- Historical orders may still require `PaymentV1` reads.

## Transition invariants
- Do not remove legacy reads before backfill validation completes.
- Do not treat “no recent writes” as evidence that historical reads are unused.

## Completion criteria
- backfill complete;
- production fallback reads remain zero for the agreed observation period;
- rollback requirements have expired or been explicitly removed.
```

## Todos

Use Todos only for discrete unresolved actions that should remain visible across sessions.

A Todo must be:

- actionable;
- short;
- cross-session relevant;
- removable when complete.

Do not use Todos for vague ideas.

# Current baseline vs invariant

Separate change-prone baselines from durable invariants.

Example:

```md
# Current Runtime Baseline

- WeChat: 3.7.0.30
- Architecture: Win32/x86

## Review trigger
Update whenever the pinned WeChat version or architecture changes.
```

Do not mix this with a durable note such as:

```md
# Compatibility and Acceptance

Bridge health is not evidence of end-to-end messaging compatibility.
```

This separation makes refreshes safer.

# Acceptance knowledge

When a project has layered verification, explicitly capture the layers.

Example pattern:

```md
# Compatibility and Acceptance

Validation has distinct layers:

1. artifact builds;
2. runtime starts;
3. bridge/process is healthy;
4. real operation succeeds;
5. downstream integration succeeds end-to-end.

Passing an earlier layer does not imply later layers are valid.

Do not declare compatibility from build or health success alone.
```

This is often more valuable than documenting individual scripts or endpoints.

# Identity and authority knowledge

When multiple identifiers or systems exist, capture their semantics explicitly.

Use language such as:

- canonical;
- provisional;
- local-only;
- provider-assigned;
- stable correlation key;
- unsafe for matching;
- source of truth;
- derived/cache only.

Avoid vague statements such as “these IDs are related”.

# Freshness and review triggers

Every change-prone or transitional note should state when it must be reviewed.

Examples:

- when the pinned client version changes;
- after migration issue `#123` closes;
- when the legacy table is removed;
- when deployment topology changes;
- after provider X is retired;
- after an observation window completes;
- when a temporary dual-write path is removed.

During refresh, prioritize notes whose triggers may have fired.

# Size discipline

Keep Project Knowledge small enough for a human to review quickly.

Prefer:

- a few focused notes;
- explicit invariants;
- concise rationale;
- semantic distinctions;
- acceptance boundaries;
- stable references.

Avoid:

- copied source code;
- schema dumps;
- dependency inventories;
- class lists;
- framework documentation;
- session transcripts;
- chronological histories;
- long summaries of files.

As a default heuristic, prefer **5–15 focused notes** for a medium project over one large summary or hundreds of facts.

# Confidence

Use confidence labels only when uncertainty matters.

Allowed labels:

- `Confirmed` — authoritative repository evidence or explicit user confirmation.
- `Inferred` — strongly suggested but not explicitly confirmed.
- `Unresolved` — material ambiguity requiring a decision or answer.

Do not clutter obvious facts with labels.

# Refresh behavior

When existing Project Knowledge is provided, process entries in this order.

## Keep

Keep only entries that still prevent meaningful mistakes.

## Update

Update when:

- current baseline changed;
- transition progressed;
- rationale was clarified;
- acceptance criteria changed;
- authority semantics changed.

## Remove

Remove entries that are:

- stale;
- now obvious from repository inspection;
- duplicated by AGENTS.md or durable docs;
- purely historical;
- no longer decision-relevant;
- superseded by a completed migration.

## Add

Add only newly discovered high-value current truth.

# Final quality gate

Before returning the result, check every proposed Note against all of these:

1. **Non-obvious:** Is this more than a repository summary?
2. **Decision impact:** Could missing it plausibly cause a wrong change or conclusion?
3. **Rationale:** Does it explain why, where necessary?
4. **Semantic precision:** Are identities, authority, boundaries, and stages clearly distinguished?
5. **Scope:** Does the note cover one coherent decision domain?
6. **Freshness:** Is temporary state marked with a review/completion trigger?
7. **Deduplication:** Does it avoid reproducing `docs/`, ADRs, AGENTS.md, or obvious code?
8. **Compression:** Is it materially shorter and more decision-dense than its sources?
9. **Provenance:** Does it reference the best available source, or clearly state maintainer/interview provenance when no document exists?
10. **Pin value:** Would pinning this note into a relevant session materially improve the agent's decisions?

If the answer to several of these is no, rewrite or omit the entry.

# Final persistence and response

Persistence is mandatory when repository writes are available.

Before replying:

1. write Notes to `.agents/knowledge/notes/*.md`;
2. write Plans to `.agents/knowledge/plans/*.md` only when a real staged transition exists;
3. write `.agents/knowledge/todos.md` only when durable unresolved actions exist;
4. update or remove stale existing knowledge as required by Refresh/Audit;
5. verify the resulting files on disk.

Do **not** use the chat response as the only output. Do not paste every generated note into the conversation unless the user explicitly asks to review the full contents.

The final conversational response should normally be concise and contain:

- mode used: Initialize / Refresh / Audit;
- files created, updated, or removed;
- unresolved questions that prevented safe persistence, if any;
- optionally, a short `Excluded as low-value` summary when useful.

Example:

```text
Updated Project Knowledge:
- .agents/knowledge/notes/runtime-boundaries.md
- .agents/knowledge/notes/message-identity-and-correlation.md
- .agents/knowledge/plans/payment-migration.md

Excluded obvious repository facts such as dependency versions and entry-point inventories.
```

The persisted files should make it obvious that Project Knowledge contains **decision memory and invariants**, not a compressed README.
