from jarvis.router import Route, route


def test_all_turns_use_agent():
    assert route("git status") == Route(kind="agent", provider="groq")


def test_lsfoobar_is_also_agent():
    assert route("lsfoobar") == Route(kind="agent", provider="groq")


def test_ordinary_turn_uses_agent():
    assert route("Open GitHub and check my notifications") == Route(
        kind="agent",
        provider="groq",
    )


def test_explicit_plan_stays_on_unified_agent_loop():
    assert route("plan organise my project migration") == Route(
        kind="agent",
        provider="groq",
        needs_plan=False,
    )


def test_short_factual_question_uses_agent():
    assert route("What is the capital of France?") == Route(
        kind="agent",
        provider="groq",
    )


def test_task_like_request_uses_agent():
    assert route("What files are in this directory?") == Route(
        kind="agent",
        provider="groq",
    )
