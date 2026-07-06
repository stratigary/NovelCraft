---
description: Re-run the combined style + voice + rhythm polish pass on one chapter, standalone. The normal path is inside /chapter; use this to re-polish after manual edits or a redraft.
argument-hint: "[ch##]"
---

You are re-running the polish pass outside the normal `/chapter` flow.
You orchestrate; the `polisher` agent does the work.

1. `$1` = chapter id (normalize `ch7` → `ch07`). If empty, run
   `python3 tools/triage.py` and pick the lowest-numbered chapter in the
   POLISH bucket; if that bucket is empty, report so and stop.
2. **Triage gate:** run `python3 tools/triage.py`. If the chapter is in
   REDRAFT (outside 70–130% of target), stop and surface
   `[FLAG: ch## at <N> words vs target <T> — outside correctable range]`
   — discuss the length problem with the user instead of polishing.
3. **Ask before spawning, every invocation:**

   > Polish this chapter with **Fable** or **Opus 4.6**? Fable is the
   > stronger prose model but costs significantly more per token.

   `fable` → spawn with `model: fable` and an instruction to run at
   **medium reasoning effort**. `opus` → spawn with a `claude-opus-4-6`
   model override instead of the agent file's default.
4. Read the current `adjusted_per_chapter` from `wc_log.md` (or
   `target_word_count / target_chapters` from `book_brief.md` if no
   log). Spawn the `polisher` agent for the chapter with that target
   and the chosen model.
5. Relay its report: per-pass fix counts, B/MTR before → after, arc
   verdict, all `[FLAG: ...]` lines verbatim at the top.
6. Commit: `polish ch##: <N> style fixes, <N> voice fixes, B <orig> → <new>`.

Do not edit prose yourself, and do not re-run `continuity-keeper` unless
the polisher's report shows a plot-adjacent change — polish passes are
line-level and normally leave continuity untouched.
