from __future__ import annotations

from urllib.parse import quote_plus, urljoin

from playwright.async_api import async_playwright

from jarvis.debug import get_logger

logger = get_logger(__name__)


class Browser:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    def _site(self) -> str:
        if not self.page or self.page.is_closed():
            return "closed"

        url = (self.page.url or "").lower()

        if "youtube.com" in url:
            return "youtube"
        if "duckduckgo.com" in url:
            return "duckduckgo"
        if "google.com" in url:
            return "google"
        if "github.com" in url:
            return "github"
        if "isaacphysics" in url:
            return "isaacphysics"
        return "generic"

    def _hints(self) -> list[str]:
        site = self._site()

        if site == "youtube":
            return ["search_box", "video_results", "click_text", "press", "read", "state"]
        if site in {"duckduckgo", "google"}:
            return ["search_box", "results", "click_text", "press", "read", "state"]
        if site == "github":
            return ["links", "click_text", "read", "press", "state"]
        if site == "isaacphysics":
            return ["forms", "buttons", "inputs", "read", "state"]
        return ["click_text", "press", "read", "state"]

    async def _page_text(self, limit: int = 3000) -> str:
        if not self.page or self.page.is_closed():
            return ""

        try:
            text = await self.page.locator("body").inner_text(timeout=3000)
            return text[:limit]
        except Exception:
            return ""

    async def _dismiss_common_popups(self) -> bool:
        if not self.page or self.page.is_closed():
            return False

        selectors = [
            "button:has-text('Accept all')",
            "button:has-text('Accept')",
            "button:has-text('I agree')",
            "button:has-text('Agree')",
            "button:has-text('Reject all')",
            "button:has-text('Got it')",
            "button:has-text('No thanks')",
            "button:has-text('Close')",
            "tp-yt-paper-button:has-text('Accept all')",
            "tp-yt-paper-button:has-text('I agree')",
        ]

        for selector in selectors:
            try:
                loc = self.page.locator(selector)
                if await loc.count() > 0:
                    logger.info("dismiss popup via %s", selector)
                    await loc.first.click(timeout=1500, force=True)
                    await self.page.wait_for_timeout(400)
                    return True
            except Exception:
                pass

        return False

    async def state(self) -> dict:
        await self.start()

        try:
            title = await self.page.title()
        except Exception:
            title = ""

        try:
            url = self.page.url
        except Exception:
            url = ""

        return {
            "title": title,
            "url": url,
            "site": self._site(),
            "hints": self._hints(),
            "text": await self._page_text(),
        }

    async def start(self):
        healthy = (
            self.browser
            and self.context
            and self.page
            and not self.page.is_closed()
        )
        if healthy:
            return

        logger.info("starting browser")

        try:
            if self.context:
                await self.context.close()
        except Exception:
            pass

        try:
            if self.browser:
                await self.browser.close()
        except Exception:
            pass

        try:
            if self.playwright:
                await self.playwright.stop()
        except Exception:
            pass

        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=False)
        self.context = await self.browser.new_context()
        self.page = await self.context.new_page()

        logger.info("browser ready")

    async def open(self, url: str):
        await self.start()

        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        logger.info("goto %s", url)
        await self.page.goto(url, wait_until="domcontentloaded")
        await self.page.wait_for_timeout(300)
        await self._dismiss_common_popups()
        return await self.state()

    async def search(self, query: str):
        return await self.open("https://duckduckgo.com/?q=" + quote_plus(query))

    async def _open_first_result(self, selectors: list[str]):
        await self.start()
        await self._dismiss_common_popups()

        for selector in selectors:
            try:
                loc = self.page.locator(selector)
                count = await loc.count()
                if count == 0:
                    continue

                first = loc.first
                href = await first.get_attribute("href")

                if href:
                    href = urljoin(self.page.url, href)
                    logger.info("open first href selector=%s href=%s", selector, href)
                    await self.page.goto(href, wait_until="domcontentloaded")
                    await self.page.wait_for_timeout(500)
                    await self._dismiss_common_popups()
                    return await self.state()

                logger.info("click first result selector=%s", selector)
                await first.click(timeout=2000, force=True)
                await self.page.wait_for_timeout(500)
                await self._dismiss_common_popups()
                return await self.state()

            except Exception as e:
                logger.exception("open first result failed selector=%s", selector)

        return await self.state()

    async def open_first_result(self):
        selectors = [
            "a[data-testid='result-title-a']",
            "article a[href]",
            "main a[href]",
            "a#video-title",
            "ytd-video-renderer a#video-title",
            "ytd-video-renderer a#thumbnail",
        ]
        return await self._open_first_result(selectors)

    async def search_open_first(self, query: str):
        await self.search(query)
        await self.page.wait_for_timeout(700)
        return await self.open_first_result()

    async def youtube_search(self, query: str):
        await self.open("https://www.youtube.com/results?search_query=" + quote_plus(query))
        await self.page.wait_for_timeout(1000)

        selectors = [
            "a#video-title",
            "ytd-video-renderer a#video-title",
            "ytd-video-renderer a#thumbnail",
        ]
        return await self._open_first_result(selectors)

    async def click(self, selector: str):
        await self.start()
        await self._dismiss_common_popups()
        logger.info("click %s", selector)
        await self.page.click(selector, timeout=5000, force=True)
        return await self.state()

    async def click_text(self, text: str):
        await self.start()
        await self._dismiss_common_popups()
        logger.info("click_text %s", text)
        loc = self.page.get_by_text(text, exact=False).first
        await loc.click(timeout=5000, force=True)
        return await self.state()

    async def type(self, selector: str, text: str):
        await self.start()
        await self._dismiss_common_popups()
        logger.info("type selector=%s text=%r", selector, text)
        await self.page.fill(selector, text)
        return await self.state()

    async def press(self, key: str):
        await self.start()
        logger.info("press %s", key)
        await self.page.keyboard.press(key)
        return await self.state()

    async def wait(self, ms: int = 1000):
        await self.start()
        logger.info("wait %sms", ms)
        await self.page.wait_for_timeout(ms)
        return await self.state()

    async def back(self):
        await self.start()
        logger.info("back")
        await self.page.go_back()
        await self.page.wait_for_timeout(300)
        return await self.state()

    async def forward(self):
        await self.start()
        logger.info("forward")
        await self.page.go_forward()
        await self.page.wait_for_timeout(300)
        return await self.state()

    async def reload(self):
        await self.start()
        logger.info("reload")
        await self.page.reload()
        await self.page.wait_for_timeout(300)
        return await self.state()

    async def read(self, selector: str = "body"):
        await self.start()
        await self._dismiss_common_popups()
        logger.info("read %s", selector)

        try:
            text = await self.page.locator(selector).first.inner_text(timeout=5000)
        except Exception:
            text = await self.page.locator("body").inner_text(timeout=5000)

        return {
            "title": await self.page.title(),
            "url": self.page.url,
            "site": self._site(),
            "hints": self._hints(),
            "text": text[:6000],
        }

    async def screenshot(self, path: str = "page.png"):
        await self.start()
        await self._dismiss_common_popups()
        logger.info("screenshot %s", path)
        image_bytes = await self.page.screenshot(path=path)
        return {
            "file": path,
            "image_bytes": image_bytes,
            "title": await self.page.title(),
            "url": self.page.url,
            "site": self._site(),
            "hints": self._hints(),
        }

    async def close(self):
        """Close all Playwright resources owned by this Browser instance."""
        for resource, method in (
            (self.context, "close"),
            (self.browser, "close"),
            (self.playwright, "stop"),
        ):
            if resource is not None:
                try:
                    await getattr(resource, method)()
                except Exception:
                    logger.exception("failed to close browser resource")

        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
