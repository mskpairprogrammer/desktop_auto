"""
Read the email alert decision out of the Google AI consolidated decision text.

The model is asked to answer with a line like ``EMAIL ALERT DECISION: YES`` or
``EMAIL ALERT DECISION: NO``. This module turns that free text into a strict
answer:

* ``True``  - the text clearly says to send an alert
* ``False`` - the text clearly says not to send one
* ``None``  - the text is unclear (no decision, a conflicting decision, or the
  unfilled ``[YES/NO]`` template)

Callers must treat ``None`` the same as ``False``: an alert only goes out on a
clear yes.
"""
import re
from typing import Optional, Tuple

# Words that can follow "EMAIL ALERT DECISION:" and what they mean.
_DECISION_LINE = re.compile(
    r"EMAIL\s+ALERT\s+DECISION\s*[:=\-]*\s*"
    r"(?P<answer>YES|NO|SEND|DO\s+NOT|DON'T|DONT|NOT)\b(?!\s*/)"
)

# A negative anywhere in the text. Checked before any positive phrase, so
# "DO NOT SEND EMAIL ALERT" can never be read as "SEND EMAIL ALERT".
_NEGATIVE_PHRASES = [
    re.compile(p)
    for p in (
        r"\b(?:DO\s+NOT|DON'T|DONT|SHOULD\s+NOT|SHOULDN'T|WILL\s+NOT|WON'T|NOT)\s+"
        r"(?:TO\s+)?(?:BE\s+)?SEND(?:ING)?\b",
        r"\bNO\s+(?:EMAIL|ALERT)\b",
        r"\b(?:EMAIL|ALERT)\s*:\s*NO\b",
        r"\b(?:EMAIL|ALERT)S?\s+(?:IS\s+|ARE\s+)?NOT\s+(?:NEEDED|REQUIRED|RECOMMENDED|WARRANTED|NECESSARY)\b",
        r"\bNOT\s+(?:AN?\s+)?ALERT\b",
    )
]

# Clear positive phrases, only used when there is no decision line and no
# negative phrase anywhere in the text.
_POSITIVE_PHRASES = [
    re.compile(p)
    for p in (
        r"\bSEND\s+(?:AN?\s+)?EMAIL(?:\s+ALERT)?\b",
        r"\b(?:EMAIL|ALERT)\s*:\s*YES\b",
        r"\bRECOMMENDATION\s*:\s*SEND\b",
        r"\b(?:EMAIL\s+)?ALERT\s+(?:IS\s+)?RECOMMENDED\b",
    )
]


def _normalize(text: str) -> str:
    """Upper-case, drop markdown marks and straighten quotes so patterns match."""
    text = text.upper()
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = re.sub(r"[*_`#>\[\]()]", " ", text)
    return re.sub(r"\s+", " ", text)


def parse_email_alert_decision(text: Optional[str]) -> Tuple[Optional[bool], str]:
    """
    Return ``(decision, reason)`` for the model's email alert answer.

    ``decision`` is True for a clear yes, False for a clear no, and None when
    the answer is unclear. ``reason`` is a short note for the log.
    """
    if not text or not text.strip():
        return None, "empty response"

    normalized = _normalize(text)

    # 1. The explicit decision line wins when every one of them agrees.
    answers = set()
    for match in _DECISION_LINE.finditer(normalized):
        word = match.group("answer")
        answers.add(word in ("YES", "SEND"))
    if answers == {True}:
        # A negative right after the decision line still means no,
        # e.g. "EMAIL ALERT DECISION: YES, BUT DO NOT SEND UNTIL ..." is unclear.
        if any(p.search(normalized) for p in _NEGATIVE_PHRASES):
            return None, "decision line says YES but the text also says not to send"
        return True, "decision line says YES"
    if answers == {False}:
        return False, "decision line says NO"
    if answers == {True, False}:
        return None, "decision lines disagree"

    # 2. No decision line: any negative means no alert.
    for pattern in _NEGATIVE_PHRASES:
        if pattern.search(normalized):
            return False, f"negative phrase: {pattern.pattern}"

    # 3. Only a clear positive phrase sends.
    for pattern in _POSITIVE_PHRASES:
        if pattern.search(normalized):
            return True, f"positive phrase: {pattern.pattern}"

    return None, "no clear decision"


def should_send_email_alert(text: Optional[str]) -> bool:
    """True only when the text clearly says to send an alert."""
    decision, _ = parse_email_alert_decision(text)
    return decision is True
