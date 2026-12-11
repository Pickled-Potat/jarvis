from jarvis.browser.browser import Browser


async def run(browser: Browser, arguments):
    action = arguments["action"]

    if action == "open":
        return await browser.open(arguments["url"])

    if action == "navigate":
        return await browser.navigate(arguments["url"])

    if action == "navigate":
        return await browser.navigate(arguments["url"])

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

    if action == "extract_page_content":
        return await browser.extract_page_content()

    if action == "act":
        return await browser.act(arguments["instruction"])

    if action == "get_session_state":
        return await browser.get_session_state(
            arguments.get("path"),
            arguments.get("name"),
        )

    if action == "load_session_state":
        return await browser.load_session_state(
            arguments.get("path"),
            arguments.get("name"),
        )

    if action == "state":
        return await browser.state()

    if action == "dismiss_popups":
        await browser._dismiss_common_popups()
        return await browser.state()

    if action == "screenshot":
        return await browser.screenshot(arguments.get("path", "page.png"))

    if action == "capture_evidence":
        return await browser.capture_evidence(
            arguments["task_id"],
            arguments["step_index"],
            arguments["step_label"],
        )

    if action == "verify":
        return await browser.verify(
            arguments["status"],
            arguments["evidence_text"],
            arguments.get("screenshot_paths"),
            arguments.get("notes", ""),
        )

    if action == "retry_status":
        return await browser.retry_status(
            arguments["status"],
            arguments["retries_used"],
            arguments.get("max_retries", 2),
        )

    if action == "submit":
        return await browser.submit(arguments.get("approved", False))

    raise RuntimeError(action)
