from __future__ import annotations


ALWAYS_GATED_ACTIONS = {"submit", "send", "delete", "purchase", "confirm"}


def requires_approval(action_type: str) -> bool:
    return action_type.strip().lower() in ALWAYS_GATED_ACTIONS


def gate_decision(action_type: str, approved: bool) -> dict:
    action_type = action_type.strip().lower()
    needed = requires_approval(action_type)
    allowed = (not needed) or approved

    return {
        "action_type": action_type,
        "requires_approval": needed,
        "approved": approved,
        "allowed": allowed,
    }
