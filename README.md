# NovelCraft

A clone-per-novel writing template for Claude Code. **One repo = one
novel.** Clone it, open Claude Code, and write a book collaboratively —
the AI proposes with professional craft rationale at every stage, you
approve or redirect, and nothing advances without you.

## Quick start

```
git clone <this-template> my-novel
cd my-novel
claude
/start
```

`/start` shapes your idea into a brief (premise, characters, targets)
through a short conversation. Then:

- `/plan` — build the world, cast, and chapter-by-chapter structure
  together (two checkpoints).
- `/chapter` — one chapter at a time: scene outline for your approval,
  then drafting, a triage-gated polish pass, and continuity tracking.
- `/audit`, `/voice-sweep` — whole-book stress tests when drafting is done.
- `/interview <name>` — talk to one of your characters.
- `/status` — cold-start orientation: where the book stands, what's next.

## How it's built

- Commands are thin orchestrators; generation runs in persistent
  subagents (`.claude/agents/`) with pinned models — prose on the
  strongest available model, always.
- State lives in compact files (`continuity_tracker.md`, phase markers,
  `wc_log.md`) so every chapter can start in a fresh session.
- `tools/` holds mechanical checks (style lint, rhythm metrics, triage)
  so nobody re-reads prose to hunt violations.
- `templates/` carries the anti-AI style guide and ten genre presets.

See `AGENTS.md` for the full system rules.
