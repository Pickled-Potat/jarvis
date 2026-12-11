# Jarvis Architecture — Canonical Spec

This document is the single source of truth for Jarvis's architecture. It replaces all prior architecture documents in full. Nothing from any previous version should be assumed to still apply unless it's restated here.

---

## 1. Executive Summary

Jarvis is a local-first Python AI assistant built around one unified agent loop. It reasons, decides, and acts through a single decision point — there is no separate planner module, no multi-agent handoff, and no hidden routing layer. Providers are Groq-first with a fallback chain.

The near-term focus of Jarvis is becoming a genuinely reliable **browser/web operator** — able to complete real multi-step tasks (like working through an Isaac Physics assignment, or eventually inbox workflows) with evidence of what it did, explicit verification of whether it succeeded, bounded retries when it didn't, and a hard stop for human approval before anything irreversible happens.

This spec locks in six concrete additions on top of the existing unified loop: a stronger browser/operator layer (adopting `browser-use`), evidence capture, explicit verification, bounded retry policy, approval gates, and a thin task-mode wrapper. All six are designed to bolt onto the existing loop without turning it into a planner or multi-agent system.

RAG, Mem0/memory migration, and sandboxing are explicitly out of scope for this iteration. They are not forgotten — they're deferred, and this document says so plainly rather than leaving them as ambiguous gaps.

---

## 2. What Changed From the Old Architecture

- The browser layer stops being a thin, disposable Playwright wrapper. It becomes a proper operator layer built on `browser-use`, wrapped behind a stable Jarvis tool interface.
- Task execution is no longer implicit ("the loop just does stuff until it stops"). Multi-step goals now run through a thin task-mode wrapper that tracks subtask state, without becoming a planner.
- Success/failure is no longer inferred silently from model output. It's now an explicit, structured verification step with a fixed verdict schema.
- Retries are no longer unbounded or ad hoc. They're capped, tracked in task state, and ambiguous outcomes route to human review instead of being guessed at.
- Irreversible actions (submit, send, delete, purchase, confirm) are now always gated, regardless of whether they trip any "dangerous command" heuristic.
- Session/auth handling is now a defined pattern (Playwright state reuse), not something rebuilt per task.
- Anything resembling a separate planner module, multi-agent handoff, or provider-specific routing branch is explicitly rejected. If a past version of this document implied otherwise, that's superseded.

---

## 3. Current Priorities

**In scope for this iteration:**
1. Browser/operator architecture (adopt `browser-use`, wrap it properly).
2. Evidence capture (screenshots + metadata, per task/step).
3. Explicit verification (structured verdicts).
4. Bounded retry policy with ambiguous-routing.
5. Approval gates for irreversible actions.
6. Session/auth persistence for logged-in sites.
7. Thin task-mode wrapper for multi-step goals.

**Explicitly deferred (not being worked on now, not forgotten):**
- RAG / retrieval over docs, repos, notes.
- Mem0 / any memory-layer migration.
- Sandboxing of terminal/filesystem execution beyond current blocklist.

---

## 4. Core Architectural Principles

1. **One loop, no planner.** A single agent loop reasons, decides, and acts. There is no separate "planning" model call, no plan object handed between subsystems, no multi-agent orchestration. If a future need seems to require a planner, the answer is to strengthen the loop's prompting and task-mode state, not to add a second decision-making layer.
2. **Commodity problems get adopted, not rebuilt.** Where a mature, well-used open-source tool solves a generic problem (browser automation, OCR, sandboxing-when-we-get-there), Jarvis wraps it rather than reimplementing it. Every adopted tool sits behind a stable Jarvis-owned interface so the rest of the system never depends on that tool's internal API.
3. **Core safety and product logic stays custom.** Approval gating, retry policy, verification semantics, and task state are Jarvis's identity. These are never outsourced to a framework.
4. **Explicit over inferred.** Success/failure, retry decisions, and approval requirements are structured outputs and explicit checks — never silently inferred from free-text model output.
5. **Minimal churn.** Every addition in this spec is designed to wrap the existing loop, not replace it. Nothing here requires rewriting the agent loop's core reasoning cycle.
6. **Local-first.** Every new component (browser-use, evidence storage, task state) runs locally with no required cloud dependency beyond the LLM provider calls Jarvis already makes.

---

## 5. Target System Overview

```
┌────────────────────────────────────────────────────────────┐
│                      Jarvis Agent Loop                     │
│         (reason → decide → act → observe → repeat)          │
│                                                              │
│  Provider chain: Groq (primary) → fallback chain            │
└───────────────────────────┬──────────────────────────────┘
                            │
              ┌─────────────┴──────────────┐
              │        Tool Interface        │  ◄─ stable contract,
              │  (single dispatch boundary)   │     everything below
              └─────────────┬──────────────┘     can change freely
                            │
     ┌───────────┬──────────┼──────────┬────────────┬───────────┐
     ▼           ▼          ▼          ▼            ▼           ▼
 ┌────────┐ ┌─────────┐ ┌────────┐ ┌────────┐ ┌──────────┐ ┌─────────┐
 │Terminal │ │Filesystem│ │Browser │ │Screenshot│ │Clipboard/│ │(future  │
 │tool     │ │tool      │ │tool    │ │/vision   │ │Reminder  │ │tools)   │
 │         │ │          │ │(browser-│ │tool      │ │tools     │ │         │
 │         │ │          │ │use)    │ │          │ │          │ │         │
 └────────┘ └─────────┘ └────────┘ └────────┘ └──────────┘ └─────────┘
                            │
              ┌─────────────┴──────────────┐
              │   Task-Mode Wrapper (thin)  │  ◄─ only active for
              │   - subtask checklist state │     multi-step goals
              │   - retry counters           │
              └─────────────┬──────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        ▼                   ▼                   ▼
 ┌─────────────┐   ┌────────────────┐   ┌─────────────────┐
 │  Evidence    │   │  Verification   │   │  Approval Gate   │
 │  Capture     │   │  (structured     │   │  (irreversible   │
 │  (screenshots│   │   verdicts)      │   │   actions stop   │
 │   + metadata)│   │                  │   │   for human OK)  │
 └─────────────┘   └────────────────┘   └─────────────────┘
```

---

## 6. Main Runtime Flow

For a **simple, single-step request** ("what's in this directory", "check this webpage"), the flow is unchanged from today: the loop reasons, calls a tool if needed, observes the result, and responds. Task-mode, evidence capture, and verification are not invoked — they add no overhead to simple requests.

For a **multi-step task** ("complete my Isaac Physics assignment"), the flow is:

1. The loop recognizes a multi-step goal and initializes task-mode state (a checklist of subtasks — this may be as simple as "for each question: attempt, verify, advance").
2. For each subtask, the loop acts normally — deciding which tools to call, including the browser tool.
3. At defined checkpoints (see Evidence Architecture below), evidence is captured automatically by the tool layer, not by special-cased loop logic.
4. After an action with an observable outcome (e.g. submitting an answer), the loop is required to produce a structured verdict before moving on.
5. The verdict determines the next step: `success` → advance to next subtask; `failure` → retry if under the cap, else route to approval/review; `ambiguous` → always route to approval/review, never guessed.
6. Any irreversible action (submit, send, delete, purchase, confirm) triggers the approval gate before it executes, regardless of what subtask state or verdict history says.
7. At the end of the task, Jarvis can produce a summary bundle: what was attempted, what evidence was captured, and the final verdict per subtask.

This is a state machine bolted onto the existing loop — not a second reasoning system. The loop still makes every decision; task-mode just gives it somewhere to keep track of where it is.

---

## 7. Browser/Operator Architecture

**Decision: adopt `browser-use` as the browser execution engine, replacing the thin Playwright wrapper.**

### Why
The current thin wrapper handles raw Playwright calls with no resilience: no robust element grounding, no recovery from layout changes, no structured page-content extraction for the model to reason over. `browser-use` solves this well already — it's Python-native, model-agnostic (works directly over Groq), sits on top of Playwright (so nothing about your existing session/auth patterns needs to change), and has the deepest community/example base of the comparable open-source options.

### How it fits
`browser-use` is wrapped entirely behind Jarvis's existing browser tool interface. The agent loop calls the browser tool the same way it always has (`navigate`, `extract`, `click`, `submit`, etc.) — the loop has no awareness that `browser-use` is doing the work underneath. This means:
- If `browser-use`'s API changes, only the tool wrapper changes — the loop is untouched.
- If `browser-use` ever proves insufficient for a specific site pattern, custom Playwright logic can be added inside the same wrapper without touching anything upstream.

### What the browser tool must expose
- `navigate(url)`
- `extract_page_content()` — structured text/DOM summary for the model to reason over
- `act(instruction)` — the general-purpose action call (click, type, scroll) that `browser-use` resolves internally
- `submit()` — treated specially: always passes through the approval gate first
- `capture_evidence(step_label)` — screenshot + metadata, described below
- `get_session_state()` / `load_session_state()` — for auth persistence, described below

### What stays custom
Everything about *when* to call these (task logic), *what counts as success* (verification), and *what needs approval* (submit/send/delete/purchase/confirm) is Jarvis's own logic, not `browser-use`'s. `browser-use` is an execution engine, not a decision-maker.

---

## 8. Evidence and Verification Architecture

### Evidence capture
- A single helper, `capture_evidence(task_id, step_index, step_label)`, wraps Playwright's screenshot call (`page.screenshot()`, available through `browser-use`).
- Screenshots are stored at `evidence/{task_id}/{step_index:03d}_{step_label}.png`.
- Every screenshot is paired with a metadata record: `{task_id, step_index, step_label, url, timestamp}`.
- Evidence is captured at **fixed checkpoints only** — not on every micro-action. Checkpoints are: page load for a new subtask, immediately after a submission, and immediately after feedback appears on the page. This keeps evidence meaningful instead of noisy.

### Verification
- Verification is a **required, explicit step** after any action with an observable outcome — never inferred silently from the model's own narrative.
- After such an action, the loop must produce a verdict conforming to this schema:

```json
{
  "status": "success | failure | ambiguous",
  "evidence_text": "what the page actually showed, in the model's own words",
  "screenshot_paths": ["evidence/{task_id}/003_after_submit.png"],
  "notes": "anything relevant for a human reviewing this later"
}
```

- `success` and `failure` require the page to have given a reasonably clear signal (e.g. an explicit "correct"/"incorrect" marker). `ambiguous` is not a failure mode to avoid — it's the correct verdict whenever the signal isn't clear, and it always routes to human review rather than being resolved by guessing.
- This same schema is designed to generalize beyond Isaac Physics — an inbox workflow would use `success = sent`, `failure = send error`, `ambiguous = unclear delivery status`, same shape.

---

## 9. Approval-Gate Architecture

- Approval gating is a single check that sits in front of a defined set of action types, independent of subtask state, retry count, or verdict history.
- **Always-gated action categories:** submit, send, delete, purchase, confirm — and any terminal/filesystem action already flagged by the existing dangerous-command classifier.
- The gate blocks execution until the human approves. There is no bypass path based on task urgency or retry exhaustion — if anything, exhausted retries or ambiguous verdicts should make the gate trigger *more* readily, not less.
- The gate is a property of the **action type**, not the tool. The same "submit" gate logic applies whether the submission happens via the browser tool or (later) an inbox tool — this is why it's implemented once, centrally, rather than per-tool.

---

## 10. Task-Mode Architecture

Task-mode is a **thin state wrapper**, not a planner or separate reasoning system. It exists to give the loop somewhere to track progress on multi-step goals — it does not make decisions on the loop's behalf.

**What task-mode holds:**
- `task_id`
- A checklist of subtasks (as simple as "list of remaining questions/steps")
- Per-subtask retry count (capped — recommended default: 2–3 attempts)
- Per-subtask verdict history
- Evidence index (which screenshots belong to which subtask)

**What task-mode does NOT do:**
- It does not decide *how* to complete a subtask — that's still the agent loop reasoning normally, calling tools as it sees fit.
- It does not pre-generate a full plan before execution starts — subtasks can be discovered incrementally (e.g. "how many questions are in this assignment" may only become clear after navigating to the page).
- It does not introduce a second model call dedicated to "planning" — if the loop needs to figure out the subtask list, it does so as part of its normal reasoning, and the result is written into task-mode state.

**Retry policy, concretely:**
- Each subtask gets a retry cap (default 2–3).
- `failure` verdict + retries remaining → loop attempts again.
- `failure` verdict + retries exhausted → route to approval/review, do not silently give up or silently keep looping.
- `ambiguous` verdict → always route to approval/review immediately, regardless of retries remaining.

This is the direct replacement for "planner-heavy" thinking: instead of a plan produced up front by a separate module, you get a checklist that fills in as you go, with hard limits that prevent infinite loops or silent failure.

---

## 11. Session/Auth Persistence

- Use Playwright's `storage_state` mechanism (cookies + localStorage snapshot), which `browser-use` already builds on — no new mechanism needed.
- On first login to a site, save the state via `get_session_state()` to a local file.
- On subsequent runs, `load_session_state()` restores the session without re-authenticating.
- State files are treated as credentials: store the file path/reference via your existing secrets approach, not committed to the repo, not left in plaintext logs.
- If a site's session expires or is rejected, that's a normal `failure`/`ambiguous` verification outcome, not a special-cased error path — the loop should recognize "login required" as page content and can prompt for re-auth through the approval gate if needed.

---

## 12. Tool Architecture and Boundaries

- **The tool interface is the one stable contract in the system.** The agent loop calls tools through this interface and never talks to underlying libraries (Playwright, `browser-use`, etc.) directly.
- Existing tools (terminal, filesystem, clipboard, reminder, screenshot/vision) keep their current shape — this rewrite does not touch them beyond the browser tool.
- New capability is added by adding new tools behind the same interface, not by giving the loop new special-cased logic per capability. Evidence capture, verification, and approval gating are cross-cutting concerns implemented once and applied uniformly across tools — not reimplemented per tool.
- Any future external tool integration (e.g. MCP-based tool servers) plugs in at this same boundary — the loop doesn't need to know or care whether a tool is local Python code or an external MCP server.

---

## 13. Deferred Areas / Explicitly Out of Scope

These are not gaps in this document — they are deliberate exclusions for this iteration:

- **RAG / retrieval over documents, repos, notes.** Not being worked on. No retrieval layer exists yet and none is being added now.
- **Mem0 / memory migration.** The existing lightweight local memory stays as-is. No migration work happens in this iteration.
- **Sandboxing.** Terminal execution continues to rely on the existing dangerous-command blocklist. No containerized/sandboxed execution boundary is being added now.

If any of these come up as blockers during browser/operator work, the correct response is to note the dependency and stop — not to quietly start building them under a different name.

---

## 14. Migration Plan / Implementation Order

Work proceeds in this order, each step usable and testable before starting the next:

1. **Adopt `browser-use`**, wrapped behind the existing browser tool interface. Agent loop code does not change in this step.
2. **Add evidence capture** (`capture_evidence` helper + storage convention) as part of the browser tool, triggered at fixed checkpoints.
3. **Add explicit verification** — the structured verdict schema, required after any action with an observable outcome.
4. **Add retry policy** — capped retries and ambiguous-routing, tracked as simple counters (no new subsystem).
5. **Add approval-gate categories** for submit/send/delete/purchase/confirm, layered on the existing gate mechanism.
6. **Add the thin task-mode wrapper**, only after steps 1–5 are proven end-to-end on a single real task (e.g. one Isaac Physics question, start to finish, with evidence and a correct verdict).

Session/auth persistence (Section 11) is implemented alongside step 1, since it comes largely for free once `browser-use`/Playwright's `storage_state` is in use.

---

## 15. Folder/Module Structure Recommendation

```
jarvis/
  loop/
    agent_loop.py            # the unified loop — reasoning/decision cycle, untouched by this rewrite
    task_mode.py              # thin checklist/state wrapper (Section 10)
  tools/
    interface.py               # stable tool contract — the one boundary everything else respects
    terminal_tool.py
    filesystem_tool.py
    browser_tool.py            # wraps browser-use; exposes navigate/extract/act/submit/capture_evidence/session
    screenshot_tool.py
    clipboard_tool.py
    reminder_tool.py
  operator/
    evidence.py                 # capture_evidence helper + storage convention (Section 8)
    verification.py             # verdict schema + validation (Section 8)
    retry_policy.py              # retry cap + ambiguous-routing logic (Section 10)
    approval_gate.py             # centralized gate for irreversible action categories (Section 9)
    session_store.py             # storage_state save/load wrapper (Section 11)
  providers/
    groq_client.py
    fallback_chain.py            # declarative provider fallback config
  evidence/                      # runtime output — screenshots + metadata per task/step
    {task_id}/
      {step_index}_{step_label}.png
      metadata.json
```

Nothing here requires restructuring existing terminal/filesystem/clipboard/reminder tools — they keep their current locations and shapes. The new structure is additive: `operator/` is new, `browser_tool.py` is rewritten internally (same external interface), `task_mode.py` is new.

---

## 16. Non-Goals / Mistakes to Avoid

- **Do not build a second model call dedicated to "planning."** Task-mode state is filled in by the loop's normal reasoning, not by a separate planning step. This is the exact complexity that was already removed once — do not reintroduce it under a new name.
- **Do not let retries become unbounded.** Every retry loop must have a hard cap and a defined "give up and ask" path. Silent infinite retrying is a failure mode, not a feature.
- **Do not infer success/failure from free-text model narration.** Always require the structured verdict. If the model says "I think that worked" without producing a verdict, that's a bug, not an acceptable output.
- **Do not skip the approval gate for irreversible actions because a task is "probably fine" or "already been approved once before."** Every submit/send/delete/purchase/confirm passes through the gate, every time, regardless of history.
- **Do not screenshot everything.** Evidence is only useful if it's tied to meaningful checkpoints. Capturing a screenshot on every micro-action produces noise, not proof.
- **Do not let `browser-use` (or any adopted library) leak into the agent loop's reasoning code.** All library-specific logic stays inside the tool wrapper. If `browser-use` is swapped out later, the loop should never need to change.
- **Do not start building RAG, Mem0 migration, or sandboxing under the guise of "supporting" the browser/operator work.** If one of those areas turns out to be a genuine blocker, stop and flag it — don't quietly absorb it into this iteration's scope.
- **Do not treat "ambiguous" as a temporary state to be resolved by guessing.** It is a terminal state for that step, and it routes to a human, full stop.
