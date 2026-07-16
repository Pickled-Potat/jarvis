import asyncio

from jarvis.browser.browser import Browser


async def main():

    browser = Browser()

    r = await browser.open("https://example.com")

    print(r)

asyncio.run(main())
