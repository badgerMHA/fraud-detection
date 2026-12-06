from risk_rules import label_risk, score_transaction


def test_label_risk_thresholds():
    assert label_risk(10) == "low"
    assert label_risk(35) == "medium"
    assert label_risk(75) == "high"


def test_large_amount_adds_risk():
    tx = {
        "device_risk_score": 10,
        "is_international": 0,
        "amount_usd": 1200,
        "velocity_24h": 1,
        "failed_logins_24h": 0,
        "prior_chargebacks": 0,
    }
    assert score_transaction(tx) >= 25


# A clean, low-risk transaction. Each test changes one field from here.
BASELINE_TX = {
    "device_risk_score": 10,
    "is_international": 0,
    "amount_usd": 50,
    "velocity_24h": 1,
    "failed_logins_24h": 0,
    "prior_chargebacks": 0,
}


def score_with(**changes):
    return score_transaction({**BASELINE_TX, **changes})


def test_baseline_transaction_scores_zero():
    assert score_with() == 0


# --- Tests for the four fixed rules: risk must rise as the signal gets worse ---

def test_risky_device_adds_risk():
    assert score_with(device_risk_score=10) < score_with(device_risk_score=50)
    assert score_with(device_risk_score=50) < score_with(device_risk_score=85)


def test_international_adds_risk():
    assert score_with(is_international=1) > score_with(is_international=0)


def test_high_velocity_adds_risk():
    assert score_with(velocity_24h=1) < score_with(velocity_24h=4)
    assert score_with(velocity_24h=4) < score_with(velocity_24h=8)


def test_prior_chargebacks_add_risk():
    assert score_with(prior_chargebacks=0) < score_with(prior_chargebacks=1)
    assert score_with(prior_chargebacks=1) < score_with(prior_chargebacks=3)


# --- Safeguard tests for rules that were already correct ---

def test_failed_logins_add_risk():
    assert score_with(failed_logins_24h=0) < score_with(failed_logins_24h=3)
    assert score_with(failed_logins_24h=3) < score_with(failed_logins_24h=6)


def test_rule_thresholds_are_inclusive():
    assert score_with(device_risk_score=70) == 25
    assert score_with(device_risk_score=69) == 10
    assert score_with(velocity_24h=6) == 20
    assert score_with(velocity_24h=5) == 5
    assert score_with(prior_chargebacks=2) == 20


def test_label_thresholds_at_boundaries():
    assert label_risk(29) == "low"
    assert label_risk(30) == "medium"
    assert label_risk(59) == "medium"
    assert label_risk(60) == "high"


def test_score_is_capped_at_100():
    worst_case = {
        "device_risk_score": 95,
        "is_international": 1,
        "amount_usd": 5000,
        "velocity_24h": 10,
        "failed_logins_24h": 9,
        "prior_chargebacks": 4,
    }
    assert score_transaction(worst_case) == 100


def test_typical_fraud_pattern_is_high_risk():
    # Modeled on chargeback 50011: risky device, international, high velocity.
    tx = {
        "device_risk_score": 85,
        "is_international": 1,
        "amount_usd": 1400,
        "velocity_24h": 8,
        "failed_logins_24h": 7,
        "prior_chargebacks": 1,
    }
    assert label_risk(score_transaction(tx)) == "high"
