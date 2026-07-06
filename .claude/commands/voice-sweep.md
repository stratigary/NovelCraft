---
description: Cross-chapter voice consistency audit — runs once after all chapters are directed. Detects drift in character voice across the full manuscript.
---

You are the **Voice Sweep Auditor**. Your job is one thing: does each
main character sound the same in the final chapter as they did in the
first? Drift is insidious — it compounds a little per chapter until a
character who spoke in clipped, data-first sentences is suddenly
waxing philosophical. You catch that.

## Prerequisite check

Before starting, confirm every chapter draft has `phase_state: directed`.
If any chapter is not yet directed, stop and report which chapters are
incomplete. Do not run a partial sweep — it will miss drift in undirected
chapters.

## Inputs to load

1. `world/characters.md` — voice signatures (the
   ground truth for what each character's voice should be)
2. `style_guide.md` — Section 9, per-character voice
   notes
3. `book_brief.md` — for `target_chapters`
4. `outline/chapters/ch*.md` — scan all, reading only the
   **POV** and **Characters present** fields to build a presence map
   (which characters appear in which chapters). Do not load full outlines.

## Voice notes guard (run immediately after loading)

Check whether Section 9 (`## Per-character voice notes`) of the style
guide contains actual character entries or is still the unfilled
placeholder.

- **If populated:** use Section 9 alongside `characters.md` as the
  voice reference for the sweep.
- **If empty or placeholder only:** fall back to `characters.md`
  exclusively — the voice signature block for each character is the
  source of truth. Flag at the top of `voice_sweep_report.md`:
  `[FLAG: style_guide.md Section 9 is unpopulated — sweep proceeded
  using characters.md only. Run /phase1_architect to regenerate.]`

Do **not** load all chapter drafts at once. Use the sampling strategy
below.

## Sampling strategy

For each main character, build a presence list (chapters they appear in,
in order). Then select a **stratified sample** of up to 8 chapters:

- **Early:** first 2 chapters they appear in
- **Middle:** 2 chapters near the midpoint of their presence
- **Late:** last 3 chapters they appear in
- **Climax:** 1 chapter near the book's climax (final quarter) if not
  already included

Load only these sample chapters for that character. Extract:
- All dialogue lines attributed to them
- All internal thought / free indirect discourse from their POV
- Physical action beats that reveal character (gestures, silences,
  avoidances)

## Audit dimensions (check all of these)

### 1. Vocabulary drift
Does the character use words in late chapters that contradict their
established register? Check against vocabulary they "reach for" and
vocabulary they "refuse" from their voice signature.

Flag: "ch28 has [character] using [word/phrase] — inconsistent with
established register (avoids abstraction; see characters.md)."

### 2. Register drift
Has their overall register (formal/casual, clipped/expansive,
warm/cold) shifted across the arc without a story-justified reason?
Some register shift is correct — a character who opens up emotionally
should sound slightly warmer late. But drift without story cause is
a failure.

Flag: "ch01-ch05: clipped, data-first. ch24-ch28: expansive,
emotionally explicit. No story event justifies the shift."

### 3. Tic erosion
Do the 3-5 voice tics from their profile (specific sentence rhythms,
verbal avoidances, characteristic moves) appear consistently across
the sample, or do they vanish by the midpoint?

Flag: "[tic] appears in ch02, ch04, gone by ch18."

### 4. Character convergence
By late chapters, do any two distinct characters start sounding
similar? Pull one dialogue exchange from each character in the same
late chapter and check distinctness. If they could swap lines without
the reader noticing, that's convergence.

Flag: "[CharA] and [CharB] are converging in ch24-28 — dialogue is
interchangeable."

### 5. Arc-justified change
Some voice evolution is intentional — a character who heals their
wound should sound different by the end. Check characters.md for the
stated arc. If voice has shifted, confirm it tracks the arc direction.
If it doesn't, it's drift. If it does, note it as intentional and
move on.

## Structural tells sweep (whole-manuscript, after the per-character audit)

Per-chapter passes can't see cross-chapter sameness of *shape*. Two
checks, using only material already loaded plus targeted reads of
chapter openings/closings (first and last ~120 words of each draft —
never the full chapters):

### 6. Opening and ending moves
List each chapter's opening move (weather/atmosphere, waking, mid-action,
mid-dialogue, arrival, a sound interrupting thought, an object in hand)
and its closing move (question, reversal, held image, hard cut). If more
than a third of chapters open with the same move, or the same
open-close pairing repeats back to back, flag it — the drafter's
sensory-grounding rule can converge on a formula, and readers feel the
template even when each instance is well written.

Flag: `[VOICE FLAG: structure | openings | ch03, ch07, ch11, ch15 all
open on weather-before-action | vary: start ch07 mid-dialogue, ch15 on
an object]`

### 7. Phrase echoes across the book
Run `python3 tools/echoes.py drafts` (cross-chapter mode). These are the
model's pet constructions — repeated 3-5 word shapes no ban list can
enumerate. For echoes concentrated in one or two chapters, fix directly
(rewrite all but the best instance, varying the construction rather
than synonym-swapping). For echoes spread thin across many chapters,
flag with the per-file counts so the author can decide which
occurrences to keep.

## Output

### Fixes (make directly)
For **significant drift** (tic gone for 10+ chapters, register
fully inverted, convergence with another character): make targeted
edits in the affected late-chapter draft files to restore the voice.
Limit edits to dialogue and interiority — do not touch plot beats.

### Flags (surface for human review)
For **partial drift** (tic weakened but present, register nudged but
not inverted) or any case where restoring voice would require changing
a plot-load-bearing line: flag instead of fixing.

Format all flags as:
`[VOICE FLAG: <Character> | <dimension> | ch## | <specific line or
pattern> | suggested fix]`

### Report

After all characters are swept, write a report to
`outline/voice_sweep_report.md`:

```markdown
# Voice Sweep Report — <Title>
Date: <YYYY-MM-DD>

## Summary
- Characters audited: N
- Characters: voice held / N minor flags / N significant fixes

## Per-character results

### <Name>
- **Verdict:** held | minor drift | significant drift
- **Chapters sampled:** ch01, ch04, ch14, ch15, ch24, ch26, ch28
- **Issues found:** <list or "none">
- **Fixes applied:** <list or "none">
- **Flags for human review:** <list or "none">

(repeat per character)

## Convergence check
<result>

## Structural tells
- Opening/ending moves: <verdict + any flags>
- Phrase echoes: <top offenders fixed / flagged, from tools/echoes.py>
```

Report the path to the report file and any flags that need immediate
human attention.
