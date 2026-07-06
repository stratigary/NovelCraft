#!/usr/bin/env python3
"""Rhythm metrics for NovelCraft chapters (Phase 7 support).

Usage:
    python3 tools/rhythm_metrics.py <chapter.md>            # full report, one chapter
    python3 tools/rhythm_metrics.py --summary <ch1> <ch2>…  # one-line-per-file table
    python3 tools/rhythm_metrics.py --all <drafts_dir>      # summary table for every ch*.md

The algorithm matches the inline script in .claude/commands/phase7_rhythm.md.
B-score: (sigma - mean) / (sigma + mean).  Flat zones: 3+ consecutive
sentences within mean +/- 1 sigma.
"""
import re
import statistics
import sys
from pathlib import Path


def clean_body(raw):
    """Strip markdown/markers/comments but keep paragraph breaks intact."""
    text = re.sub(r'^##.*$', '', raw, flags=re.MULTILINE)
    text = re.sub(r'^\*.*\*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
    text = re.sub(r'\*', '', text)
    text = re.sub(r'\\-', '-', text)
    return text


def clean_text(raw):
    return re.sub(r'\n+', ' ', clean_body(raw)).strip()


def paragraph_word_counts(raw):
    """Word counts of paragraphs (5+ words) split on blank lines, same cleaning."""
    body = clean_body(raw)
    counts = []
    for block in re.split(r'\n\s*\n', body):
        collapsed = re.sub(r'\n+', ' ', block).strip()
        n = len(re.findall(r"\b[\w'-]+\b", collapsed))
        if n >= 5:
            counts.append(n)
    return counts


def sentence_lengths(text):
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z“”"])', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
    return sentences, [len(s.split()) for s in sentences]


def metrics(path):
    raw = Path(path).read_text(encoding="utf-8")
    text = clean_text(raw)
    sentences, lengths = sentence_lengths(text)
    if len(lengths) < 2:
        return None

    mu = statistics.mean(lengths)
    sigma = statistics.stdev(lengths)
    burstiness = (sigma - mu) / (sigma + mu)

    all_words = re.findall(r"\b[a-zA-Z']+\b", text.lower())
    window = 50
    mttr_vals = [len(set(all_words[i:i + window])) / window
                 for i in range(0, len(all_words) - window, window)]
    mttr = statistics.mean(mttr_vals) if mttr_vals else 0.0

    short_thresh = max(3, mu - sigma)
    long_thresh = mu + sigma
    flat_runs, run_start = [], None
    for i, l in enumerate(lengths):
        if short_thresh <= l <= long_thresh:
            if run_start is None:
                run_start = i
        else:
            if run_start is not None and i - run_start >= 3:
                flat_runs.append((run_start, i - 1))
            run_start = None
    if run_start is not None and len(lengths) - run_start >= 3:
        flat_runs.append((run_start, len(lengths) - 1))

    wc = len(re.findall(r"\b[\w'-]+\b", text))

    para_counts = paragraph_word_counts(raw)
    if len(para_counts) >= 3:
        p_mu = statistics.mean(para_counts)
        p_sigma = statistics.stdev(para_counts)
        pb = (p_sigma - p_mu) / (p_sigma + p_mu)
    else:
        pb = None

    return {
        "sentences": sentences, "lengths": lengths, "mu": mu, "sigma": sigma,
        "B": burstiness, "MTR": mttr, "tokens": len(all_words), "wc": wc,
        "band": (short_thresh, long_thresh), "flat_runs": flat_runs,
        "PB": pb, "para_count": len(para_counts),
    }


def full_report(path):
    m = metrics(path)
    if m is None:
        print(f"{path}: too short to score")
        return
    lengths = m["lengths"]
    print(f"=== {path} ===")
    print(f"Sentence count : {len(lengths)}")
    print(f"Mean length    : {m['mu']:.1f} words")
    print(f"Std deviation  : {m['sigma']:.1f} words")
    print(f"Min / Max      : {min(lengths)} / {max(lengths)} words")
    print(f"Burstiness (B) : {m['B']:.3f}  (-1=flat, 0=Poisson baseline, +1=maximally varied)")
    print(f"Word count     : {m['wc']}")
    print(f"Paragraphs    : {m['para_count']}")
    pb = m["PB"]
    pb_str = f"{pb:.3f}" if pb is not None else "n/a"
    print(f"Para burstiness: {pb_str} (uniform paragraph blocks are an AI tell; > -0.15 acceptable)")
    print()
    buckets = [(1, 5), (6, 10), (11, 15), (16, 20), (21, 30), (31, 50), (51, 999)]
    print("=== LENGTH DISTRIBUTION ===")
    for lo, hi in buckets:
        count = sum(1 for l in lengths if lo <= l <= hi)
        label = f"{lo:>2}-{hi:<3}" if hi < 999 else f"{lo:>2}+    "
        print(f"  {label} words: {'X' * count} ({count})")
    print()
    print(f"Moving TTR     : {m['MTR']:.3f}  (50-word windows; >0.80 strong)")
    print()
    lo, hi = m["band"]
    print(f"=== FLAT ZONES (3+ consecutive sentences within {lo:.0f}-{hi:.0f} words) ===")
    if m["flat_runs"]:
        for start, end in m["flat_runs"]:
            print(f"  Sentences {start + 1}-{end + 1}: '{m['sentences'][start][:70]}...'")
    else:
        print("  None found.")


def summary_table(paths):
    print(f"{'file':<12} {'wc':>6} {'sents':>6} {'B':>8} {'P-B':>8} {'MTR':>6} {'zones':>6}  verdict")
    for p in paths:
        m = metrics(p)
        name = Path(p).name
        if m is None:
            print(f"{name:<12} {'--':>6}  too short to score")
            continue
        b = m["B"]
        pb = m["PB"]
        pb_str = f"{pb:>8.3f}" if pb is not None else f"{'n/a':>8}"
        verdict = "good, skip phase7" if b > 0.1 else ("borderline" if b > -0.1 else "flat, needs work")
        print(f"{name:<12} {m['wc']:>6} {len(m['lengths']):>6} {b:>8.3f} {pb_str} {m['MTR']:>6.3f} "
              f"{len(m['flat_runs']):>6}  {verdict}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args[0] == "--all":
        drafts = sorted(Path(args[1]).glob("ch*.md"))
        summary_table(drafts)
    elif args[0] == "--summary":
        summary_table(args[1:])
    else:
        for p in args:
            full_report(p)
