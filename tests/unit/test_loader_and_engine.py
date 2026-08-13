"""
Tests for label normalisation and the prevention engine.

Both encode bugs that actually occurred during development:
  * the web-attack labels are mangled in the published CSVs, and a naive
    comparison silently splits one class into two;
  * an action engine without an UNCERTAIN band converts every low-confidence
    model error directly into a dropped connection.
"""

from __future__ import annotations

import numpy as np
import pytest

from src.data.loader import normalise_label
from src.prevention.action_engine import ActionEngine


# ── label normalisation ─────────────────────────────────────────────────────
@pytest.mark.parametrize("raw,expected", [
    ("BENIGN", "BENIGN"),
    (" BENIGN ", "BENIGN"),
    ("DoS Hulk", "DoS Hulk"),
    ("DoS slowloris", "DoS slowloris"),
    ("Web Attack \x96 Brute Force", "Web Attack - Brute Force"),
    ("Web Attack � XSS", "Web Attack - XSS"),
    ("Web Attack ï¿½ Sql Injection", "Web Attack - SQL Injection"),
    ("Web Attack - SQL Injection", "Web Attack - SQL Injection"),
    ("PortScan", "PortScan"),
    ("Heartbleed", "Heartbleed"),
])
def test_label_variants_collapse_to_one_canonical_name(raw, expected):
    assert normalise_label(raw) == expected


def test_unknown_label_fails_loudly():
    """A 16th class must never be created silently."""
    with pytest.raises(KeyError):
        normalise_label("Definitely Not A CICIDS Class")


# ── prevention engine ───────────────────────────────────────────────────────
def _proba(row):
    return np.array(row, dtype=np.float64)


def test_confident_benign_is_allowed():
    eng = ActionEngine(block_threshold=0.90, allow_threshold=0.50)
    d = eng.decide_one(_proba([0.98, 0.01, 0.01] + [0.0] * 12))
    assert d.action == "ALLOW"
    assert d.severity == "INFO"


def test_confident_dos_is_blocked():
    eng = ActionEngine(block_threshold=0.90, allow_threshold=0.50)
    p = np.zeros(15)
    p[1] = 0.97          # DoS Hulk
    p[0] = 0.03
    d = eng.decide_one(p)
    assert d.action == "BLOCK"
    assert d.severity == "CRITICAL"


def test_portscan_alerts_rather_than_blocks():
    """Reconnaissance is not itself damaging — policy says alert."""
    eng = ActionEngine(block_threshold=0.90)
    p = np.zeros(15)
    p[2] = 0.95          # PortScan
    p[0] = 0.05
    assert eng.decide_one(p).action == "ALERT"


def test_low_confidence_attack_goes_to_human_review():
    """The core contribution: refuse to act on an unreliable prediction."""
    eng = ActionEngine(block_threshold=0.90)
    p = np.zeros(15)
    p[1] = 0.60          # attack, but not confidently
    p[0] = 0.40
    d = eng.decide_one(p)
    assert d.action == "UNCERTAIN"
    assert "human review" in d.reason


def test_batch_and_single_decisions_agree():
    rng = np.random.default_rng(0)
    p = rng.dirichlet(np.ones(15) * 0.3, size=500)

    eng_b = ActionEngine(block_threshold=0.90)
    batch = eng_b.decide_batch(p)

    eng_s = ActionEngine(block_threshold=0.90)
    single = np.array([eng_s.decide_one(row).action for row in p],
                      dtype=object)

    assert (batch == single).all()


def test_firewall_rule_is_simulated_only():
    """The engine returns a rule string; it must never execute anything."""
    assert ActionEngine.firewall_rule("10.0.0.5", "BLOCK") == \
        "iptables -A INPUT -s 10.0.0.5 -j DROP"
    assert ActionEngine.firewall_rule("10.0.0.5", "ALLOW") is None
    assert ActionEngine.firewall_rule("10.0.0.5", "UNCERTAIN") is None


def test_summary_reports_review_load():
    eng = ActionEngine(block_threshold=0.99)
    rng = np.random.default_rng(1)
    p = rng.dirichlet(np.ones(15), size=1000)
    eng.decide_batch(p)
    s = eng.summary()
    assert 0.0 <= s["review_load_fraction"] <= 1.0
    assert sum(s["counts"].values()) == 1000
