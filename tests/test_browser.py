from jarvis.browser.browser import Browser


def test_browser_construction_is_lazy():
    browser = Browser()

    assert browser.browser is None
    assert browser.page is None
