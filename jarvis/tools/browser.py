from jarvis.browser.browser import browser


async def run(arguments):

    query = arguments.get("query", "").lower()

    if "youtube" in query:
        return await browser.open("youtube.com")

    if "google" in query:
        return await browser.open("google.com")

    if "github" in query:
        return await browser.open("github.com")

    return await browser.open(query)
