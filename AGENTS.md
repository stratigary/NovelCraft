# NovelCraft — Agent Instructions

NovelCraft is a clone-per-novel template: **one repo = one novel**. Clone
the template, run `/start`, and this repo becomes the book. Every stage
is a collaboration — the AI proposes with craft rationale, the user
approves or redirects, and only then does the pipeline advance. There is
no autopilot.

## Layout

```
book_brief.md            # /start output — premise, characters, targets
style_guide.md           # anti-AI rules + genre preset + per-character voice notes
continuity_tracker.md    # compact continuity reference — THE file to load, never the master outline
wc_log.md                # per-chapter word-count log with adjusted targets
world/
  lore.md                # world bible (~1500 words max)
  characters.md          # full character profiles + voice signatures
outline/
  overview.md            # act breaks, dramatic question, one hook per chapter
  master_outline.md      # author reference ONLY — never loaded by any command or agent
  chapters/chNN.md       # per-chapter stub, expanded to scene outline by /chapter
drafts/chNN.md           # finished chapter prose, with phase_state marker
templates/               # style guide base + genre presets (template infrastructure)
tools/                   # mechanical checks (see below)
.claude/commands/        # the workflow
.claude/agents/          # persistent generation subagents with pinned models
```

## The flow

| Command | Stage | Checkpoint |
|---|---|---|
| `/start` | Spark → premise, characters, targets | Brief confirmed before writing |
| `/plan` | World & cast, then act structure & chapter stubs | Two approvals, nothing drafts before the second |
| `/chapter [ch##]` | One chapter: outline → draft → triage-gated polish → tracker | Outline approved before any prose |
| `/polish ch##` | Standalone re-run of the combined polish pass | Triage gate |
| `/audit [ch##\|full]` | Ruthless developmental/continuity stress-test | Findings discussed, user picks fixes |
| `/voice-sweep` | Cross-chapter voice drift check, once all chapters directed | Flags for partial drift |
| `/interview <name> [ch##]` | Embody a character for consultation | — |
| `/status` | Cold-start orientation: where the book stands, next command | — |

## Delegation model

Commands are thin orchestrators. Generation runs in the persistent
agents under `.claude/agents/`, each with a pinned model:

- **Prose** (`drafter`, `polisher`, `character-improv`): **Fable or
  Opus 4.6 — never anything smaller; prose quality is the product.**
  `/chapter` and `/polish` ask the user which one to use before every
  drafting or polishing pass (Fable costs significantly more per
  token). Fable runs at **medium reasoning effort** by default when
  chosen — that's the cost lever; Opus 4.6 runs at normal effort. The
  choice made for a chapter's draft also governs its character-improv
  sub-passes and its polish pass.
- **Structured generation** (`outliner`, `world-builder`,
  `continuity-keeper`): Opus.
- **Mechanical** (`mechanic` — lint/rhythm/triage runs, word counts,
  wc_log rows): Haiku.

Orchestration is model-agnostic: commands name agent roles; models live
only in the agent files, so the set can be lifted onto the API later by
swapping frontmatter.

## Global rules

- **Always** load `style_guide.md` before generating any prose into
  `drafts/`.
- Load `continuity_tracker.md`, **never** `outline/master_outline.md`,
  when working on a chapter. The tracker is compact by design; keep it
  that way (see `continuity-keeper`'s compact rule).
- From `world/characters.md`, read only the POV character and the
  characters on stage in the current chapter (check the outline's cast
  first), never the full roster.
- **Never** load a full-manuscript file into context. To rebuild
  `manuscript.md`, run `python3 compile_manuscript.py` — concatenate
  with a shell command, not through the model.
- After a chapter outline is approved or a chapter reaches
  `phase_state: directed`, the `continuity-keeper` agent updates the
  tracker (`planned` / `final` tags respectively).

## Token & session discipline

- **Triage before polishing.** Run `python3 tools/triage.py` before any
  polish work. Chapters in the REDRAFT bucket (outside 70–130% of
  target) must not be polished — resolve the length problem first.
- **One session per chapter.** Each `/chapter` invocation is designed
  for a cold start: its inputs are small and its state lives in files.
  Long multi-chapter sessions accumulate context and lose fidelity.
- **Use the tools, don't read for violations:**
  - `python3 tools/style_lint.py drafts/ch##.md` — regex-detectable
    style violations with line numbers (`--counts drafts` for a table)
  - `python3 tools/rhythm_metrics.py drafts/ch##.md` — sentence B-score,
    paragraph P-B, MTR, flat zones (`--all drafts` for a summary)
  - `python3 tools/echoes.py drafts/ch##.md` — repeated-phrase detector
    for the model's pet constructions (`drafts` dir arg for the
    cross-chapter sweep)
  - `python3 tools/triage.py` — pipeline status + action buckets
- **Do not re-read a full chapter mid-pass.** One read drives a pass;
  targeted Reads only to get exact text for an Edit.

## State conventions

- Each draft carries exactly one `<!-- phase_state: ... -->` marker as
  its last line (plus one `<!-- rhythm_state: ... -->` after polish).
  Values: `drafted` → `directed` (the polisher sets `directed`).
  Markers are **replaced**, never stacked.
- A chapter outline is complete iff it contains a
  `## Chapter exit state` section; a partial outline is a failed
  attempt and is always regenerated whole.
- `continuity_tracker.md` tags: `(planned, ch##)` after outlining —
  preliminary; `(final, ch##)` after polish — locked, never altered.

## Sequels

One repo is one book. For a sequel: clone the template again, copy the
finished book's `continuity_tracker.md` into the new clone (e.g. as
`world/prior_book_tracker.md`), and tell `/plan` about it — its
`(final, ...)` entries are locked continuity for the new book.
