#!/usr/bin/env python3
"""Phrase-echo detector for NovelCraft chapters (AI-tell support).

Usage:
    python3 tools/echoes.py <chapter.md>              # single-chapter echoes
    python3 tools/echoes.py <drafts_dir>              # cross-chapter mode
    python3 tools/echoes.py <path> [--min N] [--top N]

Counts repeated 3-, 4-, and 5-word constructions in the prose. Static ban
lists (see style_lint.py) can only catch words someone thought to enumerate;
this catches the other AI tell — a per-model pet phrasing that recurs far too
often within a single voice ("the kind of quiet that…", "a mix of X and Y").
No fixed list can predict which construction a given model will over-reuse, so
this measures the manuscript against itself.

--min sets the repetition threshold (default 3 for a single file, 4 for a
directory, since echoes accumulate across chapters). --top caps how many are
printed (default 25). N-grams made ENTIRELY of stopwords are ignored, and a
shorter n-gram is suppressed when a longer one containing it shares its count
(so "the kind of quiet" is not also reported as "kind of quiet").

Exit code is 0 always; this is a reporter, not a gate.
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

STOPWORDS = {
    "the", "a", "an", "and", "but", "or", "of", "to", "in", "on", "at", "for",
    "with", "from", "by", "as", "is", "was", "were", "are", "be", "been",
    "had", "has", "have", "he", "she", "it", "they", "them", "his", "her",
    "its", "their", "i", "you", "we", "me", "him", "us", "that", "this",
    "these", "those", "not", "no", "so", "up", "out", "down", "into", "over",
    "back", "then", "when", "there", "what", "all", "would", "could", "said",
}


def prose_lines(path):
    """Yield prose lines: skips headers, HTML comments, blanks (matches style_lint)."""
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("<!--"):
            continue
        yield line


def tokens(path):
    """Lowercased word tokens; punctuation stripped except apostrophes."""
    words = []
    for line in prose_lines(path):
        cleaned = re.sub(r"[^a-z0-9'\s]", " ", line.lower())
        words.extend(w for w in cleaned.split() if w.strip("'"))
    return words


def ngrams(words, n):
    for i in range(len(words) - n + 1):
        yield tuple(words[i:i + n])


def all_stopwords(gram):
    return all(w in STOPWORDS for w in gram)


def collect(paths):
    """Return {gram: total_count}, {gram: {file: count}}."""
    totals = Counter()
    per_file = defaultdict(Counter)
    for path in paths:
        words = tokens(path)
        name = Path(path).stem
        for n in (3, 4, 5):
            for gram in ngrams(words, n):
                if all_stopwords(gram):
                    continue
                totals[gram] += 1
                per_file[gram][name] += 1
    return totals, per_file


def is_subgram(short, long):
    """True if `short` is a contiguous slice of `long`."""
    n = len(short)
    return any(long[i:i + n] == short for i in range(len(long) - n + 1))


def suppress_subsumed(totals):
    """Drop a shorter n-gram when a longer one containing it has the same count."""
    by_len = {n: [g for g in totals if len(g) == n] for n in (3, 4, 5)}
    suppressed = set()
    for short_n, long_n in ((3, 4), (3, 5), (4, 5)):
        for short in by_len[short_n]:
            for long in by_len[long_n]:
                if totals[long] == totals[short] and is_subgram(short, long):
                    suppressed.add(short)
                    break
    return {g: c for g, c in totals.items() if g not in suppressed}


def report(paths, min_count, top, directory_mode):
    totals, per_file = collect(paths)
    kept = suppress_subsumed(totals)
    echoes = [(g, c) for g, c in kept.items() if c >= min_count]
    echoes.sort(key=lambda gc: (gc[1] * len(gc[0]), gc[1]), reverse=True)

    mode = "cross-chapter" if directory_mode else "single-file"
    print(f"=== echoes ({mode}) | {len(paths)} file(s) | min repeat {min_count} ===")
    if not echoes:
        print("  No echoes above threshold.")
        return

    for gram, count in echoes[:top]:
        phrase = " ".join(gram)
        line = f'  {count}x  "{phrase}"'
        if directory_mode:
            breakdown = " ".join(
                f"{f}:{n}" for f, n in sorted(per_file[gram].items())
            )
            line += f"  [{breakdown}]"
        print(line)


def parse_args(argv):
    positional, min_count, top = [], None, 25
    i = 0
    while i < len(argv):
        if argv[i] == "--min":
            min_count = int(argv[i + 1]); i += 2
        elif argv[i] == "--top":
            top = int(argv[i + 1]); i += 2
        else:
            positional.append(argv[i]); i += 1
    return positional, min_count, top


if __name__ == "__main__":
    positional, min_count, top = parse_args(sys.argv[1:])
    if not positional:
        sys.exit(__doc__)
    target = Path(positional[0])
    if target.is_dir():
        paths = sorted(target.glob("ch*.md"))
        directory_mode = True
        if min_count is None:
            min_count = 4
    else:
        paths = [target]
        directory_mode = False
        if min_count is None:
            min_count = 3
    report(paths, min_count, top, directory_mode)
    sys.exit(0)
