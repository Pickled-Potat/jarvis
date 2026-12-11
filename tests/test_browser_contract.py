from jarvis.operator.session_store import session_path


def test_session_path():
    path = session_path("github-main")
    assert str(path).endswith(".jarvis/sessions/github-main.json")
