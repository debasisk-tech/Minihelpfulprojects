"""3 multi-turn conversations for conversational metrics."""
from __future__ import annotations

CONVERSATIONS: list[dict] = [
    {
        "id": "c01",
        "title": "Earbuds order + shipping + return policy",
        "turns": [
            "Hi, how much are the ShopSphere Wireless Earbuds and what is their battery life?",
            "Great, since they are $79, do I get free standard shipping in the US?",
            "And if I decide to return them after 14 days just because I changed my mind, is return shipping free?",
        ],
    },
    {
        "id": "c02",
        "title": "Account reset + 2FA + order history",
        "turns": [
            "I forgot my ShopSphere password, where do I reset it?",
            "Once I'm back in, where can I check my previous orders?",
            "Can I also turn on two-factor authentication?",
        ],
    },
    {
        "id": "c03",
        "title": "Hoodie + digital download refund check",
        "turns": [
            "What material is the ShopSphere Classic Hoodie made of?",
            "What if I buy a digital ebook too and download it—can I refund the ebook later?",
            "Okay, how long would the refund for the hoodie take once you receive it?",
        ],
    },
]


def get_conversations(limit: int | None = None) -> list[dict]:
    from datasets.store import dataset_store

    items = dataset_store.get_section("conversations")
    return items[:limit] if limit else items
