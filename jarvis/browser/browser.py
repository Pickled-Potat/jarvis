from urllib.parse import quote_plus
from playwright.async_api import async_playwright

class Browser:

    def __init__(self):
        self.playwright=None
        self.browser=None
        self.context=None
        self.page=None

    async def start(self):
        if self.page:
            return

        self.playwright=await async_playwright().start()

        self.browser=await self.playwright.chromium.launch(
            headless=False,
        )

        self.context=await self.browser.new_context()

        self.page=await self.context.new_page()

        print("[Browser] Started")

    async def open(self,url):

        await self.start()

        if not url.startswith(("http://","https://")):
            url="https://"+url

        await self.page.goto(url)

        return {
            "title":await self.page.title(),
            "url":self.page.url,
        }

    async def search(self,query):

        return await self.open(
            "https://www.google.com/search?q="+quote_plus(query)
        )

    async def click(self,selector):

        await self.page.click(selector)

        return {"clicked":selector}

    async def type(self,selector,text):

        await self.page.fill(selector,text)

        return {"typed":selector}

    async def read(self):

        text=await self.page.locator("body").inner_text()

        return {
            "title":await self.page.title(),
            "url":self.page.url,
            "text":text[:6000],
        }

    async def screenshot(self,path="page.png"):

        await self.page.screenshot(path=path)

        return {"file":path}

browser=Browser()
