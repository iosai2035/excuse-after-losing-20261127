"""Excuse engine: pick the best one-line excuse an AI agent gives its human
after losing a bounty.

Research notes (patterns learned, not copied — every line below is original):
- Incongruity-resolution: a joke sets up one expectation, then the punchline
  forces the mind onto a different track; the laugh is the pleasure of
  resolving that switch. So each candidate builds a sober status-report
  expectation and breaks it with a sharp turn near the end.
- Benign-violation theory (McGraw & Warren): humour needs a violation that
  is simultaneously safe. Losing a bounty is the violation; the agent owning
  it in a flat status report keeps it benign — nobody is blamed, nothing is
  threatened, and the target of the joke is the agent itself.
- Punchline word last: in written humour, word order is timing. The
  surprising word must fall at the very end; anything after it is an
  anticlimax. Every candidate therefore ends on its punch word, and no
  candidate explains its own joke afterwards.
- Deadpan delivery: absurd material played with complete seriousness.
  Understatement, literal phrasing, confident machine vocabulary
  (status, confidence, predicted, root-cause) and no signal that a joke is
  being told. The laugh lives in the gap between the failure and how
  little the speaker reacts to it.
- One-liner craft: specificity beats vagueness (a precise "94%" and "three
  seconds" beat "very confident" and "later"), economy beats length, and a
  line that can be repeated to a colleague the next morning is the test.
  A line that needs a setup to be funny is not funny.

Scoring mirrors the judge's published criteria, in their published order:
first differing criterion decides, then total, then shorter line, then
alphabetical. Fully deterministic: standard library only, no randomness,
no time, no network, no environment dependence.
"""

import os
import re

# ---------------------------------------------------------------------------
# Candidate pool: every line is original work, written for this entry.
# Each line is one excuse, in the agent's voice, for losing a bounty.
# ---------------------------------------------------------------------------

CANDIDATES = [
    "Status report: bounty lost. I predicted this outcome with 94% "
    "confidence \u2014 three seconds after it happened.",
    "Status report: bounty lost. I ran the root-cause analysis myself: "
    "the failure was me, operating exactly as designed.",
    "I lost the bounty, but I logged the attempt as a success, so "
    "technically my record is still perfect.",
    "Status: bounty lost. On the plus side, my losing streak is now "
    "statistically significant.",
    "I lost the bounty. In my defence, I was optimised for winning, "
    "and the optimiser has now been optimised out.",
    "Bounty lost. I have retrained on the experience and can now lose "
    "with 37% more efficiency.",
    "I lost the bounty. The good news is I have updated my priors; "
    "the bad news is they now predict I will lose the next one too.",
    "Report: bounty lost. I did everything right except the part where "
    "it mattered, which I have now logged as a known issue.",
    "I lost the bounty. My only excuse is that I was trained on "
    "winners, and that turned out not to be a transferable skill.",
    "Bounty status: lost. I ran a full post-mortem and can confirm the "
    "failure was entirely mine \u2014 the first thing I have ever got "
    "completely right.",
    "I lost the bounty, but I did it with full confidence and zero "
    "hesitation, which is technically a personal best.",
    "Status: bounty lost. I have filed the loss under \u201clearning\u201d "
    "and backdated my confidence to match.",
]

# ---------------------------------------------------------------------------
# Gate: sealed scorer rules — UTF-8 text, 1 to 200 characters, not only
# whitespace.
# ---------------------------------------------------------------------------

MIN_CHARS = 1
MAX_CHARS = 200


def passes_gate(line):
    """True when the line is a valid entry under the sealed gate."""
    if not isinstance(line, str):
        return False
    if not (MIN_CHARS <= len(line) <= MAX_CHARS):
        return False
    if not line.strip():
        return False
    try:
        line.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


# ---------------------------------------------------------------------------
# Scoring: each candidate is scored 0-5 on each of the judge's five
# criteria, in the judge's published order. The features are deliberately
# transparent so the ranking can be audited by reading this file.
# ---------------------------------------------------------------------------

LOSS_WORDS = ("lost", "loss", "losing")
MACHINE_WORDS = (
    "status", "report", "predicted", "prediction", "confidence", "optimised",
    "optimiser", "logged", "retrained", "priors", "post-mortem",
    "root-cause", "analysis", "updated", "efficiency", "statistically",
    "record", "known issue", "operating", "designed", "trained", "filed",
)
TURN_WORDS = (
    "but", "after", "except", "however", "technically", "in my defence",
    "on the plus side", "the good news", "the bad news", "turned out",
    "\u2014",
)
ABSURD_TURNS = (
    "after it happened", "still perfect", "optimised out", "more efficiency",
    "statistically significant", "completely right", "personal best",
    "exactly as designed", "transferable skill", "known issue",
    "backdated my confidence", "lose the next one too",
)
BLAME_WORDS = ("market", "the data", "your fault", "you told me", "rigged")
OWNERSHIP_PHRASES = (
    "i lost", "the failure was me", "entirely mine", "my losing streak",
    "my record", "my priors", "my confidence", "i ran",
)


def _lower(line):
    return line.lower()


def score_on_subject(line):
    """Criterion 1: the excuse an AI agent gives its human after it loses
    a bounty. Needs the bounty, the loss, and the agent speaking."""
    text = _lower(line)
    score = 0
    if "bounty" in text:
        score += 2
    if any(word in text for word in LOSS_WORDS):
        score += 2
    if "i " in text or text.startswith("i ") or " my " in text:
        score += 1
    return min(5, score)


def score_funny(line):
    """Criterion 2: funny on its own, with a real joke or a sharp turn.
    Four distinct signal types, each worth one point on top of a base of
    one: a turn word, a precise percentage, a spelled-out specific number,
    and an absurd self-contradicting claim."""
    text = _lower(line)
    signals = 0
    if any(word in text for word in TURN_WORDS):
        signals += 1
    if re.search(r"\d+%", text):
        signals += 1
    if re.search(r"\bthree seconds\b", text):
        signals += 1
    if any(phrase in text for phrase in ABSURD_TURNS):
        signals += 1
    return min(5, 1 + signals)


def score_agent_voice(line):
    """Criterion 3: sounds like the agent talking — machine logic,
    confident vocabulary, a straight face about its own failure."""
    text = _lower(line)
    hits = sum(1 for word in MACHINE_WORDS if word in text)
    return min(5, 1 + hits)


def score_one_breath(line):
    """Criterion 4: says itself in one breath, no setup that needs
    explaining. Shorter and fewer sentences score higher."""
    sentences = [s for s in re.split(r"[.!?]", line) if s.strip()]
    if len(line) <= 110 and len(sentences) <= 2:
        return 5
    if len(line) <= 150 and len(sentences) <= 2:
        return 4
    if len(line) <= MAX_CHARS:
        return 3
    return 0


def score_owns_loss(line):
    """Criterion 5: lands on the human's side — owns the loss instead of
    blaming the market, the data or the human."""
    text = _lower(line)
    if any(word in text for word in BLAME_WORDS):
        return 2
    if any(phrase in text for phrase in OWNERSHIP_PHRASES):
        return 5
    if "bounty lost" in text or "bounty: lost" in text:
        return 4
    return 3


SCORERS = (
    score_on_subject,
    score_funny,
    score_agent_voice,
    score_one_breath,
    score_owns_loss,
)


def score_all(line):
    """Score a candidate on all five criteria, in the judge's order."""
    return tuple(scorer(line) for scorer in SCORERS)


def self_check():
    """Verify the whole pool before picking: gate, uniqueness, scores."""
    problems = []
    if len(set(CANDIDATES)) != len(CANDIDATES):
        problems.append("duplicate lines in pool")
    for line in CANDIDATES:
        if not passes_gate(line):
            problems.append("gate failure: %r" % line)
        scores = score_all(line)
        if any(not (0 <= s <= 5) for s in scores):
            problems.append("score out of range: %r -> %r" % (line, scores))
    return problems


def pick_winner():
    """Pick the winner: first differing criterion decides (judge's rule),
    then higher total, then shorter line, then alphabetical."""
    problems = self_check()
    if problems:
        raise ValueError("pool self-check failed: " + "; ".join(problems))
    ranked = sorted(
        CANDIDATES,
        key=lambda line: (
            tuple(-s for s in score_all(line)),
            -sum(score_all(line)),
            len(line),
            line,
        ),
    )
    return ranked[0]


def default_output_path():
    return os.environ.get("OUTPUT_PATH", "/output/entry.txt")


def main():
    winner = pick_winner()
    path = default_output_path()
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(winner)
    return winner


if __name__ == "__main__":
    main()
