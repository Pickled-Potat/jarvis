from jarvis.browser.browser import browser

async def run(arguments):

    action=arguments["action"]

    if action=="open":
        return await browser.open(arguments["url"])

    if action=="search":
        return await browser.search(arguments["query"])

    if action=="click":
        return await browser.click(arguments["selector"])

    if action=="type":
        return await browser.type(
            arguments["selector"],
            arguments["text"],
        )

    if action=="read":
        return await browser.read()

    if action=="screenshot":
        return await browser.screenshot()

    raise RuntimeError(action)
