from jarvis.router import Route, route


def test_known_shell_command_bypasses_agent():
    assert route("git status") == Route(kind="terminal")


def test_shell_prefix_is_not_mistaken_for_command():
    assert route("lsfoobar") == Route(kind="agent", provider="gemini")


def test_ordinary_turn_uses_agent():
    assert route("Open GitHub and check my notifications") == Route(
        kind="agent",
        provider="gemini",
    )


def test_explicit_plan_marks_turn_for_planning():
    assert route("plan organise my project migration") == Route(
        kind="agent",
        provider="gemini",
        needs_plan=True,
    )


def test_short_factual_question_uses_groq():
    assert route("What is the capital of France?") == Route(
        kind="agent",
        provider="groq",
    )


def test_task_like_question_stays_on_gemini():
    assert route("What files are in this directory?") == Route(
        kind="agent",
        provider="gemini",
    )
