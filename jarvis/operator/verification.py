from __future__ import annotations


VALID_STATUSES = {"success", "failure", "ambiguous"}


def make_verdict(
    status: str,
    evidence_text: str,
    screenshot_paths: list[str] | None = None,
    notes: str = "",
) -> dict:
    status = status.strip().lower()
    if status not in VALID_STATUSES:
        raise ValueError(f"invalid verification status: {status}")

    return {
        "status": status,
        "evidence_text": evidence_text.strip(),
        "screenshot_paths": list(screenshot_paths or []),
        "notes": notes.strip(),
    }


def validate_verdict(verdict: dict) -> dict:
    required = {"status", "evidence_text", "screenshot_paths", "notes"}
    missing = required - set(verdict)
    if missing:
        raise ValueError(f"missing verdict fields: {sorted(missing)}")

    return make_verdict(
        verdict["status"],
        verdict["evidence_text"],
        verdict["screenshot_paths"],
        verdict["notes"],
    )
