import sys
import re
from pathlib import Path

from src.rag import Retriever

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset" / "Capstone_Project_Dataset_FTTT_2026"
sys.path.insert(0, str(DATASET / "tools"))

from tools import lookup_order, create_ticket


class SupportAgent:
    def __init__(self):
        self.retriever = Retriever()
        self.reset()

    def reset(self):
        self.state = {
            "order_id": None,
            "verification_attempts": 0,
            "verified": False,
            "pending_verification": False,
        }

    def respond(self, message):
        text = message.strip()
        lower = text.lower()

        # Continue an existing order verification flow.
        if self.state["pending_verification"]:
            order_id = self.state["order_id"]
            digits = re.sub(r"\D", "", text)

            # Keep the verification flow open for unrelated requests.
            if len(digits) not in (4, 6):
                complaint_words = (
                    "complaint", "ticket", "damaged", "defective",
                    "wrong item", "missing item", "raise a complaint"
                )
                if any(word in text.lower() for word in complaint_words):
                    return "I can help with that complaint. For your security, please finish verifying the order first using the registered phone's last four digits or delivery pincode."
                return "Please provide only the registered phone's last four digits or the six-digit delivery pincode."

            result = lookup_order(order_id, digits)
            if result.get("verified") is True:
                self.state["verified"] = True
                self.state["pending_verification"] = False
                self.state["verification_attempts"] = 0
                self.state["order_details"] = result
                return f"Verification successful for order {order_id}. What would you like to know about it?"

            self.state["verification_attempts"] += 1
            if self.state["verification_attempts"] < 2:
                return "Those details did not match. Please try once more."
            self.state["pending_verification"] = False
            self.state["order_id"] = None
            return "I couldn't verify your details after two attempts. For your security, please contact our support team."

        # Recognize order-tracking questions before the RAG fallback.
        order_intent_words = (
            "track my order", "track order", "order status",
            "where is my order", "where's my order",
            "where is the order", "delivery status",
            "when will my order arrive", "when will it arrive",
            "order location", "order update",
        )
        is_order_question = any(
            phrase in lower for phrase in order_intent_words
        )

        if is_order_question and not re.search(
            r"(?<!\\d)\\d{8,12}(?!\\d)", text
        ):
            return (
                "Of course! I can help you track your order. "
                "Please enter your order ID so I can look it up securely."
            )

        order_match = re.search(r"(?<!\d)\d{8,12}(?!\d)", text)
        if order_match and ("order" in lower or "help" in lower or "track" in lower):
            order_id = order_match.group(0)
            result = lookup_order(order_id)

            if result.get("verification_required"):
                self.state["order_id"] = order_id
                self.state["pending_verification"] = True
                self.state["verification_attempts"] = 0
                return (
                    f"I can help with order {order_id}. "
                    "For security, please provide either the registered phone's "
                    "last four digits or the delivery pincode."
                )

        # Ticket creation requests.
        ticket_words = (
            "complaint", "raise a ticket", "create a ticket",
            "file a complaint", "escalate", "damaged", "defective",
            "wrong item", "missing item"
        )
        if any(word in lower for word in ticket_words):
            summary = (
                "Customer support request: " + text
                if len(text) < 20 else text
            )
            result = create_ticket(
                summary=summary,
                order_id=self.state["order_id"],
                reason="customer_support",
                intent="support_request",
            )

            if result.get("created") is True:
                return (
                    f"Your support ticket has been created. "
                    f"Ticket ID: {result.get('ticket_id', 'not provided')}."
                )
            return (
                "I couldn't confirm that a support ticket was created. "
                "Please contact our support team for assistance."
            )

        # Answer common refund timeline questions from the current policy.
        if any(word in lower for word in ("refund", "money back", "paise wapas")):
            if any(word in lower for word in ("wallet", "वॉलेट")):
                return "According to the current refunds policy (REF-2), ZentroMart Wallet refunds are instant, within 2 hours of initiation."
            if any(word in lower for word in ("upi",)):
                return "According to the current refunds policy (REF-2), UPI refunds take 1 to 3 business days from initiation."
            if any(word in lower for word in ("credit card", "debit card", "card")):
                return "According to the current refunds policy (REF-2), credit or debit card refunds take 5 to 7 business days from initiation."
            if "net banking" in lower:
                return "According to the current refunds policy (REF-2), net banking refunds take 3 to 5 business days from initiation."
            return "Refund timelines depend on the payment method. According to the current refunds policy (REF-2): UPI takes 1–3 business days, cards 5–7 business days, net banking 3–5 business days, and ZentroMart Wallet refunds are instant within 2 hours. Timelines start when the refund is initiated."

        # Retrieve relevant knowledge-base evidence.
        hits = self.retriever.search(text, k=3)
        if not hits:
            return (
                "Sorry, I couldn't find a reliable answer in our current "
                "knowledge base. I can help you contact our support team."
            )

        context = "\n\n".join(
            f"[{item['section_id']}] {item['text']}"
            for item in hits
        )

        # Free, deterministic evidence-based fallback; no paid LLM needed.
        top = hits[0]
        excerpt = " ".join(top["text"].split())

        if top["score"] < 0.08:
            return (
                "I couldn't find enough reliable information to answer that "
                "confidently. Could you clarify what you need help with?"
            )

        excerpt = re.sub(r"^#+\s*\[[^]]+\]\s*", "", excerpt)
        excerpt = re.sub(r"^#+\s*", "", excerpt)
        excerpt = re.sub(r"\[[^]]+\]", "", excerpt)
        excerpt = re.sub(r"\s+", " ", excerpt).strip()
        excerpt = re.sub(r"^(?:[-*•]\s*)+", "", excerpt)

        # Keep the response concise without exposing internal source IDs.
        if len(excerpt) > 420:
            excerpt = excerpt[:420].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"

        return (
            "I'd be happy to help. Here's the relevant information: "
            + excerpt
        )


if __name__ == "__main__":
    agent = SupportAgent()
    print("ZentroMart Support Agent — type 'quit' to exit.")
    while True:
        try:
            message = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if message.lower() in {"quit", "exit"}:
            break
        print("\nAgent:", agent.respond(message))
