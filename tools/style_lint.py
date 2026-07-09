#!/usr/bin/env python3
"""Mechanical style-guide lint for NovelCraft chapters (Phase 4 support).

Usage:
    python3 tools/style_lint.py <chapter.md> [<chapter.md>…]
    python3 tools/style_lint.py --counts <drafts_dir>     # violations-per-file table

Detects the regex-checkable subset of the Phase 4 checklist and prints
line numbers + matched text so the editor can jump straight to each fix.
Judgment-only checks (rule of three, fragment stacking, isolated
reaction-beat one-liners, parallel structures, passive voice, summary
conclusions, sensory grounding, scene coverage) still require reading
the chapter. The "the way [X verbs]" comparison and bare "beat" are
reported as context checks: literal uses are fine, manner-comparison /
pause-sense uses are not — verify each and rewrite every manner-comparison
"the way" (no per-chapter allowance).

Exit code is 0 always; this is a reporter, not a gate.
"""
import re
import sys
from pathlib import Path

TIER1 = [
    "testament", "underscore", "propel", "unwavering", "heartfelt", "foster",
    "empower", "amplify", "catalyst", "leverage", "epitome", "cornerstone",
    "noteworthy", "unprecedented", "profound", "pivotal", "utilize",
    "facilitate", "delve", "elucidate", "endeavor", "comprehensive", "robust",
    "seamless", "myriad", "compelling", "crucial", "cutting edge", "elevate",
    "embark", "enhance", "formidable", "game changer", "paramount",
    "resonate", "revolutionize", "stellar", "unveil", "unleash", "unlock",
]
# Tier 1 words that are only banned metaphorically get flagged, not auto-fail
TIER1_CONTEXTUAL = ["ignite", "harness", "journey", "realm", "symphony", "tapestry"]

TIER2 = ["capture", "captured", "critical", "dive", "diving", "embrace",
         "navigate", "surge", "tap into", "void"]

MICRO_EXPRESSIONS = [
    r"breath hitched", r"something shifted in \w+ eyes", r"muscle in \w+ jaw",
]

WEASEL = [
    r"researchers believe", r"experts agree", r"it is widely considered",
    r"some say", r"many believe",
]

FILLERS = ["very", "really", "somewhat", "quite", "actually", "simply", "basically"]

EXPANDED = [
    r"did not", r"was not", r"were not", r"could not", r"would not",
    r"should not", r"had not", r"has not", r"is not", r"are not",
    r"do not", r"does not", r"cannot\b", r"it is\b", r"they are\b",
]

OVERHYPHENATED = [
    r"sun-drenched", r"red-faced", r"blood-soaked", r"half-hearted",
    r"wind-swept", r"stone-cold", r"slow-moving", r"age-old",
    r"gold-coated", r"short-lived",
]

FILLER_PHRASES = [
    r"in order to", r"due to the fact that", r"at this point in time",
    r"needless to say",
]


def prose_lines(path):
    """Yield (lineno, line) for prose lines: skips headers, markers, blanks."""
    for i, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("<!--"):
            continue
        yield i, line


def check(path):
    findings = []  # (category, lineno, excerpt)

    def add(cat, lineno, line, m):
        lo = max(0, m.start() - 30)
        hi = min(len(line), m.end() + 30)
        findings.append((cat, lineno, "…" + line[lo:hi].strip() + "…"))

    for lineno, line in prose_lines(path):
        for m in re.finditer("—", line):
            add("em-dash", lineno, line, m)
        for w in TIER1:
            for m in re.finditer(rf"\b{w}\w*\b", line, re.IGNORECASE):
                add(f"tier1:{w}", lineno, line, m)
        for w in TIER1_CONTEXTUAL:
            for m in re.finditer(rf"\b{w}\w*\b", line, re.IGNORECASE):
                add(f"tier1-check-context:{w}", lineno, line, m)
        for w in TIER2:
            for m in re.finditer(rf"\b{w}\b", line, re.IGNORECASE):
                add(f"tier2-check-context:{w}", lineno, line, m)
        # "Not X, but Y" and variants
        for m in re.finditer(r"\b[Nn]ot\b[^.?!;]{0,60},\s*but\b", line):
            add("not-x-but-y", lineno, line, m)
        for m in re.finditer(r"\b(?:was|is|are|were)n't just\b|\bnot just\b", line, re.IGNORECASE):
            add("not-just", lineno, line, m)
        # "Not X. Y." period-separated appositive correction (disguised not-x-but-y)
        for m in re.finditer(
            r"\bNot\s+(?:an?|the)?\s*[^.?!;]{1,40}[.?!]\s+(?:An?|The|Something|Just|Only|Worse|Colder)\b",
            line):
            add("not-x-appositive", lineno, line, m)
        for m in re.finditer(r"\bin the way that\b|\bin the \w+ way\b", line, re.IGNORECASE):
            add("in-the-way", lineno, line, m)
        # AI processing-beat tropes: hard ban
        for m in re.finditer(
            r"\b(?:sat|sit) with (?:that|it|this)\b"
            r"|\blet (?:that|it|the \w+) (?:sit|land|settle|stretch)\b"
            r"|\b(?:waited|wait) (?:a|another) beat\b"
            r"|\b(?:a|another|one|two|three|half a) beats? (?:passed|later|of silence)\b"
            r"|\bafter (?:a|another) beat\b|\bfor (?:a|another) beat\b"
            r"|\b(?:missed|skipped) a beat\b"
            r"|\bhung (?:there|in the air)\b|\bheld there\b",
            line, re.IGNORECASE):
            add("processing-beat-trope", lineno, line, m)
        # "the way [X verbs]" manner-comparison: soft, budget 1/chapter
        for m in re.finditer(r"\bthe way (?:he|she|it|they|you|a|an|the)\b", line, re.IGNORECASE):
            add("the-way-comparison-check-context:rewrite-all", lineno, line, m)
        # bare "beat" as possible pause-unit: soft context check
        for m in re.finditer(r"\bbeats?\b", line, re.IGNORECASE):
            add("beat-check-context:pause-sense-banned", lineno, line, m)
        for m in re.finditer(r"\bit was as if\b", line, re.IGNORECASE):
            add("it-was-as-if (max 1/chapter)", lineno, line, m)
        for w in FILLERS:
            for m in re.finditer(rf"\b{w}\b", line, re.IGNORECASE):
                add(f"filler:{w}", lineno, line, m)
        # "just" only as adverb-ish filler; flag for judgment
        for m in re.finditer(r"\bjust\b", line, re.IGNORECASE):
            add("filler-check-context:just", lineno, line, m)
        for pat in EXPANDED:
            for m in re.finditer(rf"\b{pat}", line):
                add("expanded-form", lineno, line, m)
        for pat in OVERHYPHENATED:
            for m in re.finditer(pat, line, re.IGNORECASE):
                add("over-hyphenation", lineno, line, m)
        for pat in MICRO_EXPRESSIONS:
            for m in re.finditer(pat, line, re.IGNORECASE):
                add("banned-micro-expression", lineno, line, m)
        for pat in WEASEL:
            for m in re.finditer(pat, line, re.IGNORECASE):
                add("weasel-words", lineno, line, m)
        for pat in FILLER_PHRASES:
            for m in re.finditer(pat, line, re.IGNORECASE):
                add("filler-phrase", lineno, line, m)
        for m in re.finditer(r"(?:^|[.!?] )(Certainly|Absolutely|Of course),", line):
            add("ai-tell-opener", lineno, line, m)
        for m in re.finditer(r'\b(said|asked|replied|answered)\s+\w+ly\b', line):
            add("adverb-dialogue-tag", lineno, line, m)

    return findings


def report(path):
    findings = check(path)
    hard = [f for f in findings if "check-context" not in f[0]]
    soft = [f for f in findings if "check-context" in f[0]]
    print(f"=== {path}: {len(hard)} violations, {len(soft)} context checks ===")
    for cat, lineno, excerpt in hard:
        print(f"  L{lineno:>4} [{cat}] {excerpt}")
    if soft:
        print("  --- context-dependent (verify literal/appropriate use, fix only if not) ---")
        for cat, lineno, excerpt in soft:
            print(f"  L{lineno:>4} [{cat}] {excerpt}")


def counts_table(drafts_dir):
    print(f"{'file':<12} {'hard':>5} {'ctx':>5}")
    for p in sorted(Path(drafts_dir).glob("ch*.md")):
        findings = check(p)
        hard = sum(1 for f in findings if "check-context" not in f[0])
        soft = len(findings) - hard
        print(f"{p.name:<12} {hard:>5} {soft:>5}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args[0] == "--counts":
        counts_table(args[1])
    else:
        for p in args:
            report(p)
