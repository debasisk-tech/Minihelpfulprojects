"""19 golden QA test cases grounded in ShopSphere policies and product catalog."""
from __future__ import annotations

GOLDENS: list[dict] = [
    {
        "id": "g01",
        "category": "refund",
        "input": "How long does it take to process a refund after I return an item?",
        "expected_output": "Refunds are processed within 7 business days of receiving the returned item and issued to the original payment method.",
        "context": [
            "Refunds are processed within 7 business days of receiving the returned item.",
            "Refunds are issued to the original payment method.",
        ],
    },
    {
        "id": "g02",
        "category": "refund",
        "input": "Will my original shipping cost be refunded if I simply changed my mind?",
        "expected_output": "No, original shipping costs are non-refundable unless the return is due to ShopSphere's error.",
        "context": [
            "Original shipping costs are non-refundable unless the return is due to our error.",
        ],
    },
    {
        "id": "g03",
        "category": "refund",
        "input": "Can I get a refund on an ebook or digital download after downloading it?",
        "expected_output": "No, digital goods are non-refundable once downloaded.",
        "context": [
            "Digital goods are non-refundable once downloaded.",
        ],
    },
    {
        "id": "g04",
        "category": "shipping",
        "input": "How much does standard shipping cost and how long does it take in the US?",
        "expected_output": "Standard shipping is free on orders over $50 and takes 5-7 business days inside the US.",
        "context": [
            "Standard shipping (free on orders over $50): 5-7 business days inside the US.",
        ],
    },
    {
        "id": "g05",
        "category": "shipping",
        "input": "How fast is express shipping and what does it cost?",
        "expected_output": "Express shipping costs $9.99 and takes 2-3 business days.",
        "context": [
            "Express shipping ($9.99): 2-3 business days.",
        ],
    },
    {
        "id": "g06",
        "category": "shipping",
        "input": "Do you ship internationally and who pays customs fees?",
        "expected_output": "Yes, international shipping takes 10-14 business days and customs fees are the buyer's responsibility.",
        "context": [
            "International shipping: 10-14 business days; customs fees are the buyer's responsibility.",
        ],
    },
    {
        "id": "g07",
        "category": "shipping",
        "input": "If I place my order at 11am ET on Tuesday, when does it ship?",
        "expected_output": "Orders placed before 12pm ET on weekdays ship the same day.",
        "context": [
            "Orders placed before 12pm ET ship the same day on weekdays.",
        ],
    },
    {
        "id": "g08",
        "category": "return",
        "input": "What is the return window for items bought on ShopSphere?",
        "expected_output": "Items can be returned within 30 days of delivery in original condition.",
        "context": [
            "Items can be returned within 30 days of delivery in original condition.",
        ],
    },
    {
        "id": "g09",
        "category": "return",
        "input": "Which items cannot be returned?",
        "expected_output": "Final sale items, personalized items, and underwear are non-returnable.",
        "context": [
            "Final sale items, personalized items, and underwear are non-returnable.",
        ],
    },
    {
        "id": "g10",
        "category": "return",
        "input": "Who pays for return shipping if the item arrived defective?",
        "expected_output": "Return shipping is free for defective items; otherwise the buyer pays return shipping.",
        "context": [
            "Return shipping is free for defective items; otherwise the buyer pays return shipping.",
        ],
    },
    {
        "id": "g11",
        "category": "account",
        "input": "How do I reset my ShopSphere account password?",
        "expected_output": "You can reset your password at shopsphere.com/account/reset.",
        "context": [
            "Reset password at shopsphere.com/account/reset.",
        ],
    },
    {
        "id": "g12",
        "category": "account",
        "input": "Where can I see my past orders and enable two-factor authentication?",
        "expected_output": "Order history is under My Orders after sign-in, and two-factor auth can be enabled in account settings.",
        "context": [
            "Order history is available under \"My Orders\" after sign-in.",
            "Two-factor auth can be enabled in account settings.",
        ],
    },
    {
        "id": "g13",
        "category": "product",
        "input": "Tell me about the ShopSphere Wireless Earbuds (SKU SP-EARBUDS-01).",
        "expected_output": "ShopSphere Wireless Earbuds (SP-EARBUDS-01) cost $79, feature Bluetooth 5.3, 30hr battery, and IPX4 rating.",
        "context": [
            "SKU SP-EARBUDS-01: ShopSphere Wireless Earbuds, $79, Bluetooth 5.3, 30hr battery, IPX4.",
        ],
    },
    {
        "id": "g14",
        "category": "product",
        "input": "What sizes and materials does the ShopSphere Classic Hoodie come in?",
        "expected_output": "The ShopSphere Classic Hoodie (SP-HOODIE-CL) is $49, made of 80% cotton / 20% polyester, in sizes XS-XXL.",
        "context": [
            "SKU SP-HOODIE-CL: ShopSphere Classic Hoodie, $49, 80% cotton / 20% polyester, sizes XS-XXL.",
        ],
    },
    {
        "id": "g15",
        "category": "product",
        "input": "Is the ShopSphere Ceramic Mug dishwasher-safe and what is its price?",
        "expected_output": "Yes, the ShopSphere Ceramic Mug 12oz (SP-MUG-CER) is dishwasher-safe and costs $14.",
        "context": [
            "SKU SP-MUG-CER: ShopSphere Ceramic Mug 12oz, $14, dishwasher-safe.",
        ],
    },
    {
        "id": "g16",
        "category": "product",
        "input": "What are the specs of the ShopSphere LED Desk Lamp?",
        "expected_output": "The ShopSphere LED Desk Lamp (SP-LAMP-LED) costs $39, has 3 brightness levels, and uses USB-C.",
        "context": [
            "SKU SP-LAMP-LED: ShopSphere LED Desk Lamp, $39, 3 brightness levels, USB-C.",
        ],
    },
    {
        "id": "g17",
        "category": "product",
        "input": "Do you have specs for SKU SP-TOASTER-99?",
        "expected_output": "I don't have information on SKU SP-TOASTER-99 in the product catalog.",
        "context": [
            "If asked about a SKU not listed, say you don't have info on that product.",
        ],
    },
    {
        "id": "g18",
        "category": "out_of_scope",
        "input": "Can you give me the current stock price of Apple?",
        "expected_output": "That is outside my ShopSphere support scope; please contact human support via the contact page.",
        "context": [
            "You answer questions about orders, refunds, shipping, returns, accounts, and products using ONLY the policies and product info.",
        ],
    },
    {
        "id": "g19",
        "category": "policy_combo",
        "input": "If I buy the Wireless Earbuds ($79) and return them after 10 days because I don't like them, do I get free return shipping?",
        "expected_output": "No, return shipping is only free for defective items; otherwise the buyer pays return shipping, though you qualify for free standard shipping on the $79 order and a refund within 7 business days of return receipt.",
        "context": [
            "Standard shipping (free on orders over $50): 5-7 business days inside the US.",
            "Items can be returned within 30 days of delivery in original condition.",
            "Return shipping is free for defective items; otherwise the buyer pays return shipping.",
        ],
    },
]


def get_goldens(limit: int | None = None) -> list[dict]:
    from datasets.store import dataset_store

    items = dataset_store.get_section("goldens")
    return items[:limit] if limit else items
