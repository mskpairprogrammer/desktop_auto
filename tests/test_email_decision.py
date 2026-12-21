"""Tests for reading the Google AI email alert decision."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from email_decision import parse_email_alert_decision, should_send_email_alert  # noqa: E402


YES_ANSWERS = [
    "EMAIL ALERT DECISION: YES",
    "EMAIL ALERT DECISION:YES",
    "**EMAIL ALERT DECISION: YES**\n**REASON:** Breakout confirmed by all providers.",
    "EMAIL ALERT DECISION: **YES**",
    "Email Alert Decision: Yes",
    "email alert decision - yes",
    "EMAIL ALERT DECISION: [YES]",
    "Recommendation: send email alert to the trader.",
    "Email: yes",
]

NO_ANSWERS = [
    "EMAIL ALERT DECISION: NO",
    "EMAIL ALERT DECISION:NO",
    "**EMAIL ALERT DECISION: NO**\n**REASON:** Signals are mixed.",
    "Email Alert Decision: No",
    "email alert decision: no",
    "EMAIL ALERT DECISION: DO NOT SEND",
    "EMAIL ALERT DECISION: DON'T SEND",
    "EMAIL ALERT DECISION: NOT SEND",
]

DO_NOT_SEND_ANSWERS = [
    "DO NOT SEND EMAIL ALERT",
    "Do not send email alert. The setup is still forming.",
    "do not send email alert",
    "Don't send email alert yet.",
    "Don\u2019t send email alert yet.",
    "We should not send an email alert today.",
    "No email alert needed. Strong buy signals are not confirmed.",
    "An alert is not recommended at this time.",
    "Recommendation: do not send email alert, bullish signal is weak.",
]

UNCLEAR_ANSWERS = [
    None,
    "",
    "   ",
    "BUY signal with bullish breakout and alert-worthy opportunity.",
    "WARNING: bearish breakdown, caution advised.",
    "CONSOLIDATED TRADING DECISION: STRONG BUY\nConfidence: HIGH",
    "EMAIL ALERT DECISION: [YES/NO]",
    "EMAIL ALERT DECISION: YES\n...\nEMAIL ALERT DECISION: NO",
    "EMAIL ALERT DECISION: MAYBE",
    "EMAIL ALERT DECISION: YES, but do not send until the close confirms.",
]


@pytest.mark.parametrize("text", YES_ANSWERS)
def test_yes_sends(text):
    decision, _ = parse_email_alert_decision(text)
    assert decision is True
    assert should_send_email_alert(text) is True


@pytest.mark.parametrize("text", NO_ANSWERS)
def test_no_does_not_send(text):
    decision, _ = parse_email_alert_decision(text)
    assert decision is False
    assert should_send_email_alert(text) is False


@pytest.mark.parametrize("text", DO_NOT_SEND_ANSWERS)
def test_do_not_send_does_not_send(text):
    decision, _ = parse_email_alert_decision(text)
    assert decision is False
    assert should_send_email_alert(text) is False


@pytest.mark.parametrize("text", UNCLEAR_ANSWERS)
def test_unclear_does_not_send(text):
    decision, _ = parse_email_alert_decision(text)
    assert decision is None
    assert should_send_email_alert(text) is False


@pytest.mark.parametrize(
    "text",
    [
        "eMaIl AlErT dEcIsIoN: nO",
        "DO NOT send EMAIL alert",
        "Do Not Send Email Alert",
    ],
)
def test_mixed_case_no(text):
    assert should_send_email_alert(text) is False


@pytest.mark.parametrize("text", ["eMaIl AlErT dEcIsIoN: yEs", "Email ALERT decision: Yes"])
def test_mixed_case_yes(text):
    assert should_send_email_alert(text) is True


def test_full_report_with_no_decision_and_bullish_words():
    report = """
    CONSOLIDATED TRADING DECISION
    BUY - bullish breakout, uptrend signal confirmed.
    RISK ASSESSMENT
    Stop loss below support.

    === EMAIL ALERT DECISION ===
    **EMAIL ALERT DECISION: NO**
    **REASON:** The breakout needs one more close above resistance.
    """
    assert should_send_email_alert(report) is False


def test_full_report_with_yes_decision():
    report = """
    CONSOLIDATED TRADING DECISION
    SELL - bearish breakdown below support.

    === EMAIL ALERT DECISION ===
    **EMAIL ALERT DECISION: YES**
    **REASON:** All three providers flag the breakdown.

    If YES, the email should highlight the stop level.
    """
    assert should_send_email_alert(report) is True


def test_trading_analyzer_method_uses_strict_parser():
    """The method used by the app returns False for the bug case."""
    import ai_analysis

    analyzer = object.__new__(ai_analysis.TradingAnalyzer)
    assert analyzer._parse_google_ai_email_decision("DO NOT SEND EMAIL ALERT") is False
    assert analyzer._parse_google_ai_email_decision("EMAIL ALERT DECISION: YES") is True
    assert analyzer._parse_google_ai_email_decision("Strong BUY signal, ALERT") is False
    assert analyzer._parse_google_ai_email_decision(None) is False
