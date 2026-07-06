#!/usr/bin/env python3
"""Pipeline triage for a NovelCraft book. Run this BEFORE polishing chapters.

Usage:
    python3 tools/triage.py [book_dir]      # book_dir defaults to "." (repo root)

For every chapter in drafts/ it reports word count vs target, rhythm
scores, mechanical lint counts, and phase markers, then sorts chapters
into action buckets:

  REDRAFT   — wc outside 70–130% of target: do not polish until resolved
  POLISH    — needs phase 4/5 (no `directed` marker) or phase 7 (no rhythm
              marker with B <= 0.1)
  DONE      — directed + rhythm-audited (or B already > 0.1)

Word-count target comes from wc_log.md (adjusted_per_chapter) if present,
else parsed from book_brief.md ("~N words / M chapters"), else 3000.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from rhythm_metrics import metrics            # noqa: E402
from style_lint import check as lint_check    # noqa: E402


def find_target(book_dir):
    wc_log = book_dir / "wc_log.md"
    if wc_log.exists():
        rows = re.findall(r"\|\s*ch\d+\s*\|.*\|\s*(\d+)\s*\|", wc_log.read_text())
        if rows:
            return int(rows[-1])
        m = re.search(r"base_per_chapter:\s*(\d+)", wc_log.read_text())
        if m:
            return int(m.group(1))
    brief = book_dir / "book_brief.md"
    if brief.exists():
        text = brief.read_text()
        wc = re.search(r"target_word_count:\s*([\d,]+)", text)
        ch = re.search(r"target_chapters:\s*(\d+)", text)
        if wc and ch:
            return round(int(wc.group(1).replace(",", "")) / int(ch.group(1)))
    return 3000


def markers(path):
    text = Path(path).read_text(encoding="utf-8")
    phase = re.search(r"<!-- phase_state:\s*(\w+)", text)
    rhythm = re.search(r"<!-- rhythm_state:\s*audited", text)
    return (phase.group(1) if phase else "none"), bool(rhythm)


def main(book_dir):
    book_dir = Path(book_dir)
    target = find_target(book_dir)
    drafts = sorted((book_dir / "drafts").glob("ch*.md"))
    print(f"target per chapter: {target} words  (acceptable 85-115%, "
          f"correctable 70-130%)\n")
    print(f"{'file':<10} {'wc':>6} {'%tgt':>5} {'B':>8} {'MTR':>6} "
          f"{'lint':>5} {'phase':>9} {'rhythm':>7}  bucket")

    buckets = {"REDRAFT": [], "POLISH": [], "DONE": []}
    for p in drafts:
        m = metrics(p)
        if m is None:
            continue
        phase, rhythm = markers(p)
        hard_lint = sum(1 for f in lint_check(p) if "check-context" not in f[0])
        pct = 100 * m["wc"] / target
        rhythm_ok = rhythm or m["B"] > 0.1

        if pct < 70 or pct > 130:
            bucket = "REDRAFT"
        elif phase == "directed" and rhythm_ok:
            bucket = "DONE"
        else:
            bucket = "POLISH"
        buckets[bucket].append(p.name)
        print(f"{p.name:<10} {m['wc']:>6} {pct:>4.0f}% {m['B']:>8.3f} "
              f"{m['MTR']:>6.3f} {hard_lint:>5} {phase:>9} "
              f"{'yes' if rhythm else 'no':>7}  {bucket}")

    print()
    for name, files in buckets.items():
        if files:
            print(f"{name} ({len(files)}): {', '.join(files)}")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    main(sys.argv[1] if len(sys.argv) == 2 else ".")
