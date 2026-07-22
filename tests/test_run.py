from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

from jarvis.providers.base import ProviderError


_RUN_PATH = Path(__file__).resolve().parent.parent / "run.py"
_SPEC = spec_from_file_location("jarvis_run_script", _RUN_PATH)
run = module_from_spec(_SPEC)
assert _SPEC is not None and _SPEC.loader is not None
_SPEC.loader.exec_module(run)


@pytest.mark.asyncio
async def test_main_shows_provider_error_to_user(monkeypatch, capsys):
    inputs = iter(["hello", "exit"])

    monkeypatch.setattr("builtins.input", lambda _prompt="": next(inputs))
    monkeypatch.setattr(
        run,
        "route",
        lambda _msg: type("Decision", (), {"needs_plan": False, "provider": "groq"})(),
    )

    async def fake_respond(*args, **kwargs):
        raise ProviderError("groq failed after 2 attempt(s): down")

    monkeypatch.setattr(run, "respond", fake_respond)

    await run.main()

    out = capsys.readouterr().out
    assert "Jarvis > Model/provider error: groq failed after 2 attempt(s): down" in out
