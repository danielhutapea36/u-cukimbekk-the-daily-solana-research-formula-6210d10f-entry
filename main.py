"""Daily Solana research formula entry.

Writes one practical daily Solana research + alerting formula to
``/output/entry.txt`` (or ``$MAKEFUN_OUTPUT_DIR/entry.txt``).

Gate, from the kit RULES.txt: the sealed scorer checks that
``/output/entry.txt`` is UTF-8 text of 1 to 600 characters, not only
white space. Only a valid entry goes before the judge.
"""

import hashlib
import os
import sys

FORMULA = (
    "14:20 UTC daily, after the US open. 1) Read Jupiter quote depth, "
    "Meteora DLMM pool APR and TVL, Solscan whale-wallet moves, RugCheck "
    "scores on 10 mints, Jito bundle tips. 2) Z-score them against a "
    "14-day mean: SOL depth imbalance over 2, pool APR swing over 25%, "
    "holder dump over $100k, RugCheck below 30. 3) Two signals must agree "
    "and z must top 2, otherwise the day files to Notion. 4) Discord "
    "#sol-alerts with a trade ticket, Redis key TTL 8h kills repeats, "
    "Sunday email. 5) Dead-man switch pings Healthchecks.io; 3 feed "
    "misses halt alerts, log to S3, LLM budget $1/day (Claude Haiku)."
)

MIN_CHARS = 1
MAX_CHARS = 600


def validate(text):
    """Return a list of gate failures; empty means the text passes."""
    failures = []
    if not isinstance(text, str):
        return ["not a string"]
    if len(text) < MIN_CHARS:
        failures.append("too short: %d chars" % len(text))
    if len(text) > MAX_CHARS:
        failures.append("too long: %d chars" % len(text))
    if text.strip() == "":
        failures.append("only whitespace")
    if text != text.strip():
        failures.append("leading or trailing whitespace")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        failures.append("control character present")
    if not any(ch.isalpha() for ch in text):
        failures.append("no letters")
    if text and text[-1] not in ".!?":
        failures.append("no terminal punctuation")
    return failures


def entry_bytes():
    """Encode the formula exactly as the entry file must hold it."""
    return FORMULA.encode("utf-8")


def write_entry(out_dir):
    """Write entry.txt, then read it back byte for byte."""
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.txt")
    data = entry_bytes()
    with open(path, "wb") as fh:
        fh.write(data)
    with open(path, "rb") as fh:
        back = fh.read()
    if back != data:
        raise SystemExit("read-back mismatch: wrote %d bytes, read %d"
                         % (len(data), len(back)))
    return path, data


def main():
    failures = validate(FORMULA)
    if failures:
        for failure in failures:
            print("gate FAIL: " + failure, file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    path, data = write_entry(out_dir)
    print("wrote %s (%d chars, %d bytes, sha256 %s)"
          % (path, len(FORMULA), len(data),
             hashlib.sha256(data).hexdigest()))
    return 0


def self_test():
    """Exercise validate() against known good and bad inputs."""
    cases = [
        ("", ["too short", "only whitespace", "no letters"]),
        ("   ", ["only whitespace", "no letters"]),
        ("x" * 601, ["too long", "no terminal punctuation"]),
        ("x" * 600, ["no terminal punctuation"]),
        ("bad\x01text.", ["control character present"]),
        ("  padded.", ["leading or trailing whitespace"]),
        ("no stop", ["no terminal punctuation"]),
        ("12345.", ["no letters"]),
        ("z.", []),
        ("a" * 599 + ".", []),
        (FORMULA, []),
    ]
    passed = 0
    for text, expected_substrings in cases:
        got = validate(text)
        ok = all(any(exp in g for g in got) for exp in expected_substrings)
        ok = ok and (not expected_substrings) == (not got)
        if not ok:
            print("self-test FAIL for %r: got %r" % (text[:40], got))
            return 1
        passed += 1
    print("self-test: %d/%d cases as expected" % (passed, len(cases)))
    return 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        raise SystemExit(self_test())
    raise SystemExit(main())
