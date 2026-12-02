
import json
from datetime import datetime, timezone
from pathlib import Path

class SupportOrchestrator:
    """Deterministic supervisory layer for NEXORE AI."""

    def __init__(self, agent=None):
        if agent is None:
            from src.agent import SupportAgent
            agent = SupportAgent()
        self.agent = agent
        self.audit_path = Path("outputs/orchestrator_audit.jsonl")
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        self.last_trace = {}

    def reset(self):
        self.agent.reset()
        self.last_trace = {}

    def classify_intent(self, message):
        m = message.lower()
        if any(x in m for x in ["damaged", "broken", "wrong item", "missing item"]):
            return "complaint"
        if any(x in m for x in ["track", "order status", "where is my order"]):
            return "order_support"
        if any(x in m for x in ["refund", "return", "cancel"]):
            return "policy_support"
        if any(x in m for x in ["show me", "find", "under ", "products", "earbuds", "laptop"]):
            return "product_search"
        if any(x in m for x in ["human", "agent", "representative", "escalate"]):
            return "human_handover"
        return "general_support"

    def build_plan(self, intent):
        return ["analyze_request", "delegate_to_support_agent", "validate_execution", "record_audit"]

    def respond(self, message):
        intent = self.classify_intent(message)
        response = self.agent.respond(message)
        valid = isinstance(response, str) and bool(response.strip())
        self.last_trace = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "intent": intent,
            "execution_plan": self.build_plan(intent),
            "response_valid": valid,
            "agent_verified": bool(getattr(self.agent, "state", {}).get("verified", False)),
        }
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        with self.audit_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(self.last_trace) + "\\n")
        return response if valid else "I couldn't complete that request. Please try again."

    def get_last_trace(self):
        return self.last_trace

    def get_audit_path(self):
        return str(self.audit_path)
