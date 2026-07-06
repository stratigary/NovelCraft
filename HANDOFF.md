# HANDOFF — NovelCraft v2 rebuild

Single source of truth for the v2 rebuild. On "resume": read this file, continue
from **Next action**. Do not re-audit items marked `[x]`.

## Goal

Rebuild NovelCraft from a multi-book (`books/<slug>/`) autonomous pipeline into a
**clone-per-novel, collaboration-first template**: one repo = one novel, all book
files at root-level paths, no autonomy modes. Every stage is a conversation — the
AI proposes with craft rationale (structure, arcs, POV, pacing), the user approves
or redirects, then the pipeline advances. Heavy generation is delegated to
persistent `.claude/agents/*.md` subagents with pinned model assignments (prose =
Fable if available else Opus 4.6, never smaller; structured = Opus; mechanical =
Haiku). Token-optimized: compact state files (continuity tracker, phase markers,
wc_log) over re-reading drafts; orchestration model-agnostic for a future Fable-API
port.

## Decisions locked

1. **One repo = one novel.** `books/<slug>/` layer and all slug resolution deleted.
2. **No autonomy modes.** `full_auto` / `outline_checkpoint` / `per_chapter` and the
   `write_book` orchestrator + its resumability state machine are gone. `/status`
   (triage + markers) is the cold-start recovery path.
3. **Root layout:** `book_brief.md`, `style_guide.md`, `continuity_tracker.md`,
   `wc_log.md` at root; `world/lore.md`, `world/characters.md`;
   `outline/overview.md`, `outline/master_outline.md`, `outline/chapters/chNN.md`;
   `drafts/chNN.md`. `templates/`, `tools/`, `.claude/` stay.
4. **Command set (8):**
   - `/start` — fresh-clone greeting + intake Q&A (no autonomy stage; offers to
     rename/label project after the title). Writes brief + style guide.
   - `/plan` — collaborative world/characters (checkpoint) then act structure +
     chapter stubs (checkpoint). Replaces `phase1_architect`.
   - `/chapter [ch##]` — full per-chapter cycle: outline proposal → user approval →
     drafter agent (with improv pre-pass) → triage-gated polish agent → tracker
     update → summary. Replaces phase2/3/4/5/7 + update_tracker in main flow.
   - `/polish ch##` — standalone re-run of the combined polish pass.
   - `/audit [ch##|full]` — ported `architect_audit`.
   - `/voice-sweep` — ported `phase6_voice_sweep`.
   - `/interview <name> [ch##]` — ported `character_interview`.
   - `/status` — triage + "where the book stands, next step" summary.
5. **Agents (`.claude/agents/*.md`), model policy encoded in each file:**
   - `drafter`, `polisher`, `character-improv` — **prose: Fable if available,
     else Opus 4.6. Pinned; never route prose to a smaller model.**
   - `outliner`, `world-builder`, `continuity-keeper` — Opus.
   - `mechanic` (lint/rhythm/triage runs, word counts, wc_log) — Haiku.
6. **Preserved from v1:** continuity tracker + (planned/final) tagging;
   triage-before-polish gate (REDRAFT bucket never polished); `tools/*.py`
   (paths updated only); anti-AI style guide + genre presets; per-chapter cold
   starts; per-character improv subagent pattern; single combined polish read
   (phase_polish pattern) as the only main-flow polish path.
7. **Archive before deletion:** branch `archive/pre-v2-books` pushed and verified
   before stripping `books/`, `pdf_text.txt`, one-off scripts. No manuscript
   content edited — archive and remove only.

## Work items

- [x] 1. Archive branch `archive/pre-v2-books` (push, verify remote), then remove
       `books/`, `pdf_text.txt`, `fix_ch09.py`, `format_ch09.py`, `extract_pdf.py`.
       Verified: `git ls-remote` shows `archive/pre-v2-books` at 30686ba; files
       removed on working branch. Human approved plan + keep `compile_manuscript.py`
       (update paths) + keep `master_outline.md`.
- [x] 2. Update tools for root layout. Done via Opus subagent: `triage.py` now
       defaults to `.` and reads `drafts/`; `compile_manuscript.py` reads root
       `book_brief.md` title, `drafts/`, un-hardcoded 35-ch cap (Fable review fix);
       lint + rhythm needed no changes. Verified: all four tools run clean against
       a root-layout fixture (scratchpad/fixture), including triage default-`.`.
- [x] 3. Authored `.claude/agents/` ×7 (drafter, polisher, character-improv =
       `model: fable` with pinned claude-opus-4-6 fallback comment; outliner,
       world-builder, continuity-keeper = opus; mechanic = haiku). Verified: pins
       grep-confirmed. Behavioral dry-run deferred to work item 10 (e2e).
- [x] 4. Authored `/start` (Fable). Dry-run verification deferred to item 10.
- [x] 5. Authored `/plan` (Fable). Dry-run verification deferred to item 10.
- [x] 6. Authored `/chapter` (Fable). Also authored `/polish` and `/status`
       (small, prompt-design work). Dry-run verification deferred to item 10.
- [x] 7. Ported `/audit`, `/interview`, `/voice-sweep` via Haiku subagent.
       Verified: independent grep for `books/|03_Drafts|02_Outlines|
       01_World_Bible|00_System|slug` across all new commands returns nothing.
- [x] 8. Rewrote `AGENTS.md` + `README.md` (Fable). Verified: same grep clean;
       no autonomy modes or deleted-command references.
- [x] 9. Deleted the 13 old command files. Verified: `ls .claude/commands` shows
       exactly: audit, chapter, interview, plan, polish, start, status,
       voice-sweep.
- [x] 10. End-to-end dry run (Opus subagent, scripted user, toy novella 9k/3ch,
       agent roles executed inline). Result: 22/26 mechanical checks PASS —
       intake (no autonomy stage, one-question flow), both /plan checkpoints,
       outline approval before drafting, draft at 93% of target, tracker/stubs/
       craft-rationale all correct. The 4 failing checks (phase_state directed,
       rhythm_state, (final, ch01) tracker entries, wc_log row) are the pipeline
       tail after the point where the user stopped the agent mid-polish; the
       polisher was mid lint-fix loop when killed, so the prompt was functioning.
       Two defects found and fixed by Fable: (1) /start appended genre
       conventions as a second "## 9" colliding with the template's voice-notes
       Section 9 → now "## 10"; (2) triage.py's brief fallback regex didn't match
       the v2 brief template → now parses target_word_count/target_chapters
       frontmatter (unit-verified, incl. comma numbers and default).
- [~] 11. Authenticity upgrades to the polish layer (user-requested, approved):
       (a) `tools/echoes.py` phrase-echo detector + paragraph burstiness (P-B) in
       `rhythm_metrics.py` — done via Opus subagent; Fable verified against the
       fixture (cross-chapter echo detection with per-file counts, P-B in full
       report + --all table, triage unaffected) [x];
       (b) image systems added to world-builder profiles, drafter + polisher
       enforce metaphor provenance/density [x]; (c) polisher: dialogue naturalism
       (non-answer exchange, on-the-nose test) + trust-the-reader cut + in-chapter
       echo fixes + P-B check [x]; (d) voice-sweep: structural tells sweep
       (opening/ending move variety) + cross-book echo run [x]; (e) AGENTS.md
       tool list updated [x].

## Next action

All work items complete. Optional follow-ups for the human to choose:
- Finish the dry run's interrupted tail (polisher completion → continuity-keeper
  Situation B → wc_log row) to close the 4 unverified checks.
- Decide disposition of FABLE_REDESIGN_PROMPT.md (the v2 build prompt — likely
  remove from the template before cloning novels from it).
- Merge the branch to main so fresh clones get v2.

## Open questions for the human

(none — plan approved 2026-07-06; compile_manuscript.py kept, master_outline.md
kept, command names approved)
