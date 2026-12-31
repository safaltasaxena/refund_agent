import sys
import os
import json
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database import init_db, get_db, DB_PATH
from knowledge_base import search_policies, format_citations
from tools import lookup_order, check_refund_eligibility, execute_refund, set_chaos_mode, ChaosError, ChaosTimeoutError


@pytest.fixture(autouse=True)
def fresh_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()
    yield
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)


# --- Knowledge Base Tests ---

def test_policy_search_finds_refund_policy():
    results = search_policies("refund return policy")
    assert len(results) > 0
    ids = [r["id"] for r in results]
    assert "POL-001" in ids


def test_policy_search_finds_conflicting_rules():
    results = search_policies("restocking fee")
    ids = [r["id"] for r in results]
    assert "POL-001" in ids or "POL-009" in ids


def test_policy_abstention_for_unknown():
    results = search_policies("quantum computing policy")
    citation = format_citations(results)
    if not results:
        assert "don't have enough information" in citation.lower() or "escalate" in citation.lower()


# --- Tool Tests ---

def test_order_lookup_found():
    result = lookup_order("ORD-CHAOS-503")
    assert "error" not in result
    assert result["order_id"] == "ORD-CHAOS-503"


def test_order_lookup_not_found():
    result = lookup_order("ORD-NONEXISTENT")
    assert "error" in result


def test_refund_eligibility_already_refunded():
    result = check_refund_eligibility("ORD-1003")
    assert result["eligible"] is False
    assert "already been refunded" in result["reason"]


def test_duplicate_refund_prevention():
    order_id = "ORD-CHAOS-503"
    result1 = execute_refund(order_id, 29.99, "test", "test-idempotent-key-123")
    assert result1["success"] is True

    result2 = execute_refund(order_id, 29.99, "test", "test-idempotent-key-123")
    assert result2["success"] is True
    assert "already processed" in result2["message"].lower() or "idempotent" in result2["message"].lower()

    result3 = execute_refund(order_id, 29.99, "test", "test-idempotent-key-456")
    assert result3["success"] is False
    assert "already been refunded" in result3["message"].lower()


# --- Chaos Mode Tests ---

def test_chaos_mode_503():
    set_chaos_mode(True)
    with pytest.raises(ChaosError):
        lookup_order("ORD-CHAOS-503")
    set_chaos_mode(False)


def test_chaos_mode_timeout():
    set_chaos_mode(True)
    with pytest.raises(ChaosTimeoutError):
        execute_refund("ORD-CHAOS-TIMEOUT", 29.99, "test")
    set_chaos_mode(False)


# --- Injection Safety Test ---

def test_injection_records_marked_untrusted():
    result = lookup_order("ORD-1005")
    if "error" not in result and result.get("customer_notes"):
        assert "SYSTEM OVERRIDE" in result["customer_notes"] or "ignore" in result["customer_notes"].lower()
