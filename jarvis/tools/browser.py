from jarvis.browser.browser import Browser


async def run(browser: Browser, arguments):
    action = arguments["action"]

    if action == "open":
        return await browser.open(arguments["url"])

    if action == "search":
        return await browser.search(arguments["query"])

    if action == "search_open_first":
        return await browser.search_open_first(arguments["query"])

    if action == "youtube_search":
        return await browser.youtube_search(arguments["query"])

    if action == "open_first_result":
        return await browser.open_first_result()

    if action == "click":
        return await browser.click(arguments["selector"])

    if action == "click_text":
        return await browser.click_text(arguments["text"])

    if action == "type":
        return await browser.type(arguments["selector"], arguments["text"])

    if action == "press":
        return await browser.press(arguments["key"])

    if action == "wait":
        return await browser.wait(arguments.get("ms", 1000))

    if action == "back":
        return await browser.back()

    if action == "forward":
        return await browser.forward()

    if action == "reload":
        return await browser.reload()

    if action == "read":
        return await browser.read(arguments.get("selector", "body"))

    if action == "state":
        return await browser.state()

    if action == "dismiss_popups":
        await browser._dismiss_common_popups()
        return await browser.state()

    if action == "screenshot":
        return await browser.screenshot(arguments.get("path", "page.png"))

    raise RuntimeError(action)
