from jarvis.tools.browser import run


def test_browser_tool_is_importable():
    assert callable(run)
