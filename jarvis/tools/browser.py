from jarvis.browser.browser import browser

async def run(arguments):

    query = arguments.get("query","").lower()

    sites = {
        "youtube":"youtube.com",
        "google":"google.com",
        "github":"github.com",
        "chatgpt":"chatgpt.com",
        "reddit":"reddit.com",
    }

    for name,url in sites.items():
        if name in query:
            return await browser.open(url)

    return await browser.open(query)
