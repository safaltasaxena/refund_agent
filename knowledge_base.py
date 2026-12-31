POLICIES = [
    {
        "id": "POL-001",
        "title": "Refund Policy",
        "section": "General Returns",
        "content": (
            "Customers may request a refund within 30 days of delivery. "
            "Refunds are processed to the original payment method within 5-7 business days. "
            "Items must be unused and in original packaging. "
            "A 15% restocking fee applies to all returns made after 14 days of delivery."
        ),
    },
    {
        "id": "POL-002",
        "title": "Shipping and SLA",
        "section": "Delivery Guarantees",
        "content": (
            "Standard shipping takes 5-7 business days. Express shipping takes 2-3 business days. "
            "If an order is not delivered within the SLA window, the customer is eligible for a full shipping refund. "
            "Lost packages are eligible for a full replacement or refund after 14 days of no tracking updates."
        ),
    },
    {
        "id": "POL-003",
        "title": "Fraud Escalation",
        "section": "Suspicious Activity",
        "content": (
            "Any order flagged for potential fraud must be escalated to the fraud team before processing a refund. "
            "Orders with more than 3 refund requests in 90 days are automatically flagged. "
            "Refunds over $500 require manual approval from a supervisor."
        ),
    },
    {
        "id": "POL-004",
        "title": "Warranty Policy",
        "section": "Product Warranty",
        "content": (
            "All electronics carry a 12-month warranty from the date of purchase. "
            "Warranty claims require proof of purchase and a description of the defect. "
            "Defective items are eligible for a full refund or replacement regardless of the return window. "
            "Warranty does not cover damage caused by misuse or accidents."
        ),
    },
    {
        "id": "POL-005",
        "title": "Regional Exceptions",
        "section": "EU and California",
        "content": (
            "Customers in the EU have a 14-day cooling-off period with no restocking fee, as required by consumer law. "
            "California customers are exempt from restocking fees on electronics under $100. "
            "Regional exceptions override the general refund policy when applicable."
        ),
    },
    {
        "id": "POL-006",
        "title": "Account Tier Rules",
        "section": "Tier Benefits",
        "content": (
            "Enterprise tier customers receive priority support and are exempt from restocking fees on all returns. "
            "Premium tier customers get a 60-day return window instead of the standard 30 days. "
            "Basic tier customers follow the standard refund policy with no special exceptions."
        ),
    },
    {
        "id": "POL-007",
        "title": "Partial Refund Guidelines",
        "section": "Partial Returns",
        "content": (
            "If only some items in a multi-item order are returned, the refund is calculated per item. "
            "Shipping costs are only refunded if all items in the order are returned. "
            "Bundle discounts are recalculated when partial returns are made."
        ),
    },
    {
        "id": "POL-008",
        "title": "Escalation Procedures",
        "section": "Agent Escalation",
        "content": (
            "If the agent cannot resolve a ticket within 3 interactions, it must escalate to a human supervisor. "
            "Escalation reasons must be logged with the ticket. "
            "The customer must be informed that their case has been escalated and given a reference number."
        ),
    },
    {
        "id": "POL-009",
        "title": "Restocking Fee Addendum",
        "section": "Updated Restocking Rules (Effective 2026-06-01)",
        "content": (
            "ADDENDUM to POL-001: As of June 1, 2026, the restocking fee is reduced from 15% to 10% for all tiers. "
            "Enterprise tier customers remain exempt from restocking fees. "
            "This addendum supersedes the 15% restocking fee stated in the General Returns policy (POL-001). "
            "Defective items continue to be exempt from any restocking fee regardless of tier."
        ),
    },
    {
        "id": "POL-010",
        "title": "Exchange Policy",
        "section": "Product Exchanges",
        "content": (
            "Exchanges are available within the same return window as refunds. "
            "Exchanges for a different product of equal or lesser value incur no additional charges. "
            "If the exchange item costs more, the customer pays the difference. "
            "Exchange requests do not count toward the fraud refund-request limit."
        ),
    },
]

# Conflicts:
# 1. POL-001 says 15% restocking fee after 14 days. POL-009 (addendum) reduces it to 10%.
#    POL-006 says Enterprise is exempt from restocking fees entirely.
# 2. POL-001 says 30-day return window. POL-006 says Premium gets 60 days.
#    POL-005 says EU gets 14-day cooling-off with no restocking fee.


def search_policies(query: str, top_k: int = 3) -> list[dict]:
    query_lower = query.lower()
    keywords = query_lower.split()

    scored = []
    for policy in POLICIES:
        text = f"{policy['title']} {policy['section']} {policy['content']}".lower()
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            scored.append((score, policy))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [p for _, p in scored[:top_k]]


def format_citations(policies: list[dict]) -> str:
    if not policies:
        return "I don't have enough information in our policy documents to answer that question. Let me escalate this to a human agent."

    parts = []
    for p in policies:
        parts.append(f"[{p['id']} - {p['title']}, {p['section']}]: {p['content']}")
    return "\n\n".join(parts)
