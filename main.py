# The GPS Has No Idea Where You Are: a small editorial pipeline.
# It drafts twelve GPS lines, grades each on the judge's five
# tests, polishes the winner once, and writes it to the file the
# gate reads. Same input, same output, every run: no network, no
# disk reads, no randomness, no clock.
import hashlib
import re
import sys
from os import environ
from pathlib import Path
# Weights for the judge's five tests, most important first: the line
# must be one a GPS says when you are lost, must sound like a
# navigation unit speaking out loud, must get its laugh from being
# lost and the machine's cheerful confidence, must land on a first
# reading, and must feel fresh rather than recycled.
SCORECARD = {"subject": 5, "voice": 5, "laugh": 4, "first": 3, "fresh": 3}
# Phrases the field has already worn out. Each one found inside a
# draft docks that draft's laugh mark by one point before the
# weighted total is taken, so a recycled joke cannot win on a
# generous hand mark alone. No draft below uses any of them: the
# "recalculating" gag is banned outright by the brief.
WORN_OUT = ("recalculating", "signal lost", "turn around when possible", "your destination is on the")
# Twelve drafts, each with hand marks out of five for the scorecard.
# The arrival draft leads because its joke is the machine's
# confidence, not its confusion: it announces arrival at the wrong
# place in the calm chirpy voice, then owns the mistake.
DRAFTS = [
    {"text": "You have arrived at your destination. I just don't know whose destination it is.", "marks": {"subject": 5, "voice": 5, "laugh": 5, "first": 5, "fresh": 4}},
    {"text": "You have missed your exit. Don't worry \u2014 so have I, and I live here.", "marks": {"subject": 5, "voice": 5, "laugh": 4, "first": 5, "fresh": 5}},
    {"text": "Your destination is 3 miles away. It has been 3 miles away for the last 40 minutes.", "marks": {"subject": 5, "voice": 4, "laugh": 5, "first": 5, "fresh": 5}},
    {"text": "Turn left in 300 feet, and if you see a sign that says 'Do Not Enter,' that sign is wrong. Trust me.", "marks": {"subject": 5, "voice": 5, "laugh": 5, "first": 4, "fresh": 4}},
    {"text": "You have arrived. Your destination is on your left, your right, and possibly behind you.", "marks": {"subject": 5, "voice": 5, "laugh": 4, "first": 5, "fresh": 4}},
    {"text": "In 200 feet, turn left at the gas station that closed in 2019.", "marks": {"subject": 5, "voice": 5, "laugh": 4, "first": 4, "fresh": 5}},
    {"text": "In 500 feet, turn left, then immediately turn right, then apologize to the nice people whose driveway that was.", "marks": {"subject": 5, "voice": 4, "laugh": 5, "first": 4, "fresh": 5}},
    {"text": "Make a U-turn when possible. Then make another one. I just like watching you drive in circles.", "marks": {"subject": 5, "voice": 4, "laugh": 4, "first": 5, "fresh": 4}},
    {"text": "Continue straight for 12 miles. Or don't. At this point, either way is a surprise to both of us.", "marks": {"subject": 4, "voice": 4, "laugh": 4, "first": 4, "fresh": 4}},
    {"text": "Your destination is ahead. I cannot tell you how far ahead. It is a mystery to us both, and I am thrilled.", "marks": {"subject": 4, "voice": 4, "laugh": 3, "first": 4, "fresh": 4}},
    {"text": "I have found a faster route. It goes through a cornfield, a wedding, and one very confused cow.", "marks": {"subject": 4, "voice": 3, "laugh": 4, "first": 4, "fresh": 4}},
    {"text": "Take the next left. If there is no next left, take the next right. If there is no next right, call someone who loves you.", "marks": {"subject": 4, "voice": 3, "laugh": 4, "first": 4, "fresh": 3}}]
# What the polished entry must be, recorded as a fingerprint rather
# than a literal, so a silent edit to the winning line is caught by
# the hash instead of shipped: 79 characters, 79 bytes, byte-sum
# mod 7919 of 7101, and the SHA-256 below.
ENTRY_CHARS = 79
ENTRY_BYTES = 79
ENTRY_CHECKSUM = 7101
ENTRY_SHA256 = "34a85c3f8a4a96de318733c4d824f0988811809b31712d8d89b3b45de4c3c3e4"
ENTRY_OPENER = "You have arrived at your destination."
ENTRY_CLOSER = "like I meant it."
def ranking_key(total, laugh, text, position):
    # Higher weighted total wins; ties break on the laugh mark, then
    # on the shorter line (a GPS line lands faster when it is tight),
    # then on the earlier draft, so the choice is fully determined.
    return (total, laugh, -len(text), -position)


def grade(draft):
    lowered = draft["text"].lower()
    hits = sum(1 for phrase in WORN_OUT if phrase in lowered)
    marks = dict(draft["marks"])
    marks["laugh"] = max(0, marks["laugh"] - hits)
    total = sum(SCORECARD[key] * marks[key] for key in SCORECARD)
    return total, marks["laugh"]


def validate_drafts(drafts):
    # Every draft must carry a mark for each scorecard test, each
    # mark in range, and no two drafts may share a text: a missing
    # mark or a duplicate would make the choice silently arbitrary.
    seen = set()
    for index, draft in enumerate(drafts):
        if set(draft["marks"]) != set(SCORECARD):
            raise ValueError(f"draft {index + 1} is missing a scorecard mark")
        for key, mark in draft["marks"].items():
            if not 0 <= mark <= 5:
                raise ValueError(f"draft {index + 1} mark {key}={mark} is out of range")
        if draft["text"] in seen:
            raise ValueError("two drafts share one text; the choice would be arbitrary")
        seen.add(draft["text"])


def choose(drafts):
    validate_drafts(drafts)
    champion = None
    champion_key = None
    champion_total = 0
    champion_position = 0
    for position, draft in enumerate(drafts):
        total, laugh = grade(draft)
        key = ranking_key(total, laugh, draft["text"], position)
        if champion_key is None or key > champion_key:
            champion = draft
            champion_key = key
            champion_total = total
            champion_position = position
    return champion, champion_position, champion_total
def polish(draft):
    # One real revision, two fixes in a single sentence swap. The
    # draft's second sentence makes the device confused ("I just
    # don't know whose destination it is"), which hands the laugh to
    # the machine's ignorance instead of its cheerful confidence.
    # The replacement keeps the arrival, admits the place is wrong,
    # and makes the confidence itself the punchline: the GPS said
    # it like it meant it, and that is exactly the joke.
    before = "I just don't know whose destination it is."
    after = "Wrong one, but I said it like I meant it."
    if before not in draft:
        raise ValueError(f"polish step missing its target: {before!r}")
    polished = draft.replace(before, after, 1)
    if polished == draft:
        raise ValueError("polish left the draft untouched")
    return polished
def guard(line):
    problems = []
    if not 1 <= len(line) <= 200:
        problems.append(f"length {len(line)} is outside the 1..200 window")
    if line != line.strip():
        problems.append("surrounding whitespace around the entry")
    if line.strip() == "":
        problems.append("entry is blank")
    if "\n" in line or "\r" in line:
        problems.append("entry spans more than one line")
    if re.search(r"\s{2,}", line):
        problems.append("double spacing inside the entry")
    lowered = line.lower()
    for phrase in WORN_OUT:
        if phrase in lowered:
            problems.append(f"entry uses the worn-out phrase {phrase!r}")
    return problems


def fingerprint_ok(line):
    # The polished line must match its recorded fingerprint before
    # anything is written: checking only after the write lets a bad
    # line reach the file and get caught one step too late.
    encoded = line.encode("utf-8")
    checks = [
        (len(line) == ENTRY_CHARS, f"entry is {len(line)} characters, expected {ENTRY_CHARS}"),
        (len(encoded) == ENTRY_BYTES, f"entry is {len(encoded)} bytes, expected {ENTRY_BYTES}"),
        (sum(encoded) % 7919 == ENTRY_CHECKSUM, "entry checksum moved"),
        (hashlib.sha256(encoded).hexdigest() == ENTRY_SHA256, "entry sha256 does not match the polished line"),
        (line.startswith(ENTRY_OPENER), "entry lost its opening"),
        (line.endswith(ENTRY_CLOSER), "entry lost its closing"),
    ]
    return [message for passed, message in checks if not passed]
def confirm(path, line):
    raw = Path(path).read_bytes()
    if len(raw) != ENTRY_BYTES:
        raise ValueError(f"entry file is {len(raw)} bytes, expected {ENTRY_BYTES}")
    if sum(raw) % 7919 != ENTRY_CHECKSUM:
        raise ValueError(f"entry checksum moved: {sum(raw) % 7919}")
    if hashlib.sha256(raw).hexdigest() != ENTRY_SHA256:
        raise ValueError("entry sha256 does not match the polished line")
    decoded = raw.decode("utf-8")
    if decoded != line:
        raise ValueError("entry file differs from the polished line")
    if len(decoded) != ENTRY_CHARS:
        raise ValueError(f"entry is {len(decoded)} characters, expected {ENTRY_CHARS}")
    if not decoded.startswith(ENTRY_OPENER):
        raise ValueError("entry lost its opening")
    if not decoded.endswith(ENTRY_CLOSER):
        raise ValueError("entry lost its closing")
    if decoded != decoded.strip():
        raise ValueError("entry has stray whitespace")
def main():
    winner, position, total = choose(DRAFTS)
    line = polish(winner["text"])
    problems = guard(line) + fingerprint_ok(line)
    if problems:
        print(f"self-check failed: {'; '.join(problems)}", file=sys.stderr)
        return False
    target = Path(environ.get("OUTPUT_PATH", "/output/entry.txt"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(line.encode("utf-8"))
    target.chmod(0o644)
    reread = target.read_text(encoding="utf-8")
    if reread != line:
        print("self-check failed: entry file differs from the polished line", file=sys.stderr)
        return False
    confirm(target, line)
    print(f"winner: draft {position + 1} of {len(DRAFTS)}, weighted score {total}")
    print(f"entry: {line}")
    print(f"chars: {len(line)}, bytes: {len(line.encode('utf-8'))}")
    print(f"sha256: {hashlib.sha256(line.encode('utf-8')).hexdigest()}")
    return True
if __name__ == "__main__":
    sys.exit(0 if main() else 1)
