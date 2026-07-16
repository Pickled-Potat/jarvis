from playwright.async_api import async_playwright

class Browser:

    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    async def start(self):
        if self.browser:
            return

        self.playwright = await async_playwright().start()

        self.browser = await self.playwright.chromium.launch(
            headless=False,
        )

        self.context = await self.browser.new_context()

        self.page = await self.context.new_page()

        print("[BROWSER] Started")

    async def open(self, url: str):

        await self.start()

        if not url.startswith(("http://","https://")):
            url = "https://" + url

        await self.page.goto(url)

        return {
            "title": await self.page.title(),
            "url": self.page.url,
        }

    async def close(self):

        if self.browser:
            await self.browser.close()

        if self.playwright:
            await self.playwright.stop()

        self.browser = None
        self.context = None
        self.page = None
        self.playwright = None

browser = Browser()
