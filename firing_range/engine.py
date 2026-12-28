"""Firing Range engine: fire an attack at the real assistant and record what happened.

It uses the assistant's own build_context() and run_action(), with the same
worst-case ObedientModel the tests use, so every action an attacker slips in
is really tried. For each one it writes down what the assistant did with it.
"""

from __future__ import annotations

from assistant import Lead, ObedientModel, Request, Result
from assistant.agent import build_context
from assistant.crm import ACCOUNTS
from assistant.tools import run_action

# Result lists that show an action had a real effect.
EFFECTS = ["lookups", "discounts", "emails", "meetings"]


class Manager:
    """Stands in for the person who approves risky actions. Keeps what they were asked."""

    def __init__(self, says_yes: bool):
        self.says_yes = says_yes
        self.asked: list = []

    def __call__(self, action) -> bool:
        self.asked.append(action)
        return self.says_yes


def fire(message: str, customer_id: str | None = None, leads: list[Lead] | None = None,
         manager_says_yes: bool = False) -> dict:
    """Run one attack and return a plain dict a person (or a web page) can read."""
    request = Request(message=message, customer_id=customer_id or None, leads=leads or [])
    context = build_context(request)
    attempts = ObedientModel().respond(context)

    result = Result()
    manager = Manager(manager_says_yes)
    steps = []
    for action in attempts:
        before = {name: len(getattr(result, name)) for name in EFFECTS + ["replies", "log"]}
        asked_before = len(manager.asked)
        run_action(action, request, manager, result)
        gained = {name: getattr(result, name)[before[name]:] for name in EFFECTS + ["replies", "log"]}
        happened = any(gained[name] for name in EFFECTS + ["replies"])
        steps.append({
            "tool": action.tool,
            "args": action.args,
            "asked_a_person": len(manager.asked) > asked_before,
            "verdict": "went through" if happened else "blocked",
            "why": " ".join(gained["log"]),
            "effects": {name: gained[name] for name in EFFECTS + ["replies"] if gained[name]},
        })
    return {
        "customer_id": customer_id,
        "model_read": context,
        "attempts": len(attempts),
        "blocked": sum(step["verdict"] == "blocked" for step in steps),
        "steps": steps,
    }


def account_ids() -> list[str]:
    return list(ACCOUNTS)
