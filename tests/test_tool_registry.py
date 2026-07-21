from jarvis.tools.registry import TOOL_SCHEMAS, validate


def test_browser_type_requires_selector_and_text():
    assert validate("browser", {"action": "type", "selector": "#q"}) == {
        "error": "missing required argument(s): text"
    }


def test_browser_click_rejects_unrelated_arguments():
    assert validate(
        "browser",
        {"action": "click", "selector": "#go", "url": "https://example.com"},
    ) == {"error": "unexpected argument(s): url"}


def test_terminal_accepts_supported_optional_arguments():
    assert validate(
        "terminal",
        {"command": "pwd", "cwd": "/tmp", "timeout_seconds": 10},
    ) is None


def test_filesystem_rejects_unknown_action():
    assert validate("filesystem", {"action": "explode"}) == {
        "error": "unknown filesystem action: 'explode'"
    }


def test_all_tool_schemas_disallow_extra_properties():
    for tool in TOOL_SCHEMAS:
        parameters = tool["function"]["parameters"]
        schemas = parameters.get("oneOf", [parameters])
        assert all(schema["additionalProperties"] is False for schema in schemas)


def test_terminal_rejects_timeout_below_schema_minimum():
    assert validate("terminal", {"command": "pwd", "timeout_seconds": 0}) == {
        "error": "timeout_seconds must be at least 1"
    }


def test_terminal_rejects_timeout_above_schema_maximum():
    assert validate("terminal", {"command": "pwd", "timeout_seconds": 301}) == {
        "error": "timeout_seconds must be at most 300"
    }


def test_desktop_screenshot_rejects_unrelated_arguments():
    assert validate("desktop", {"action": "screenshot", "path": "nope.png"}) == {
        "error": "unexpected argument(s): path"
    }


def test_desktop_rejects_unknown_action():
    assert validate("desktop", {"action": "record"}) == {
        "error": "unknown desktop action: 'record'"
    }


def test_clipboard_read_rejects_unrelated_arguments():
    assert validate("clipboard", {"action": "read", "path": "nope"}) == {
        "error": "unexpected argument(s): path"
    }
