from urllib.parse import quote_plus

from jarvis.browser.browser import browser


async def run(arguments):

    action = arguments.get("action", "open")

    if action == "open":
        return await browser.open(arguments["url"])

    if action == "search":
        engine = arguments.get("engine", "google")

        query = quote_plus(arguments["query"])

        if engine == "google":
            return await browser.open(
                f"https://www.google.com/search?q={query}"
            )

        if engine == "duckduckgo":
            return await browser.open(
                f"https://duckduckgo.com/?q={query}"
            )

    raise RuntimeError(f"Unknown browser action: {action}")
