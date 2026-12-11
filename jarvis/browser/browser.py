from __future__ import annotations

from pathlib import Path
from urllib.parse import quote_plus
from playwright.async_api import async_playwright

from jarvis.debug import get_logger
from jarvis.operator.evidence import append_metadata, screenshot_path
from jarvis.operator.approval_gate import gate_decision
from jarvis.operator.retry_policy import retry_decision
from jarvis.operator.session_store import session_path
from jarvis.operator.verification import make_verdict

logger = get_logger(__name__)


def _page_alive(page) -> bool:
    try:
        return page is not None and not page.is_closed()
    except Exception:
        return False


class Browser:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self._storage_state_path = None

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
            return ["search_box", "video_results", "click_text", "press", "read", "state", "act", "extract_page_content"]
        if site in {"duckduckgo", "google"}:
            return ["search_box", "results", "click_text", "press", "read", "state", "act", "extract_page_content"]
        if site == "github":
            return ["links", "click_text", "read", "press", "state", "act", "extract_page_content"]
        if site == "isaacphysics":
            return ["forms", "buttons", "inputs", "read", "state", "act", "extract_page_content"]
        return ["click_text", "press", "read", "state", "act", "extract_page_content"]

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
            "button:has-text('Agree and continue')",
            "button:has-text('Agree & continue')",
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

    def _pick_active_page(self):
        context = getattr(self, "context", None)

        current = getattr(self, "page", None)
        current_alive = _page_alive(current)
        current_url = ""
        if current_alive:
            try:
                current_url = current.url or ""
            except Exception:
                current_url = ""

        if not context:
            return current if current_alive else None

        try:
            pages = [p for p in context.pages if _page_alive(p)]
        except Exception:
            pages = []

        if not pages:
            return current if current_alive else None

        preferred = []
        blankish = []

        for p in pages:
            try:
                url = (p.url or "").strip().lower()
            except Exception:
                url = ""
            if url and url != "about:blank":
                preferred.append(p)
            else:
                blankish.append(p)

        if current_alive and current_url and current_url.strip().lower() != "about:blank":
            self.page = current
            return self.page

        if preferred:
            self.page = preferred[-1]
            return self.page

        if current_alive:
            self.page = current
            return self.page

        self.page = pages[-1]
        return self.page

    async def _promote_newest_page(self):
        page = self._pick_active_page()
        if not page:
            return None
        self.page = page
        try:
            await self.page.wait_for_load_state()
        except Exception:
            pass
        try:
            await self.page.bring_to_front()
        except Exception:
            pass
        return self.page

    async def start(self):
        current = self._pick_active_page()
        healthy = self.browser and self.context and current and not current.is_closed()
        if healthy:
            self.page = current
            return

        import shutil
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

        context_kwargs = {}
        if self._storage_state_path and Path(self._storage_state_path).exists():
            context_kwargs["storage_state"] = self._storage_state_path

        vivaldi_path = shutil.which("vivaldi") or shutil.which("vivaldi-stable")
        launched = False

        if vivaldi_path:
            try:
                import socket
                import subprocess
                import time
                
                logger.info("Attempting to launch Vivaldi browser via CDP (%s)", vivaldi_path)
                
                existing_port = None
                try:
                    out = subprocess.check_output(["pgrep", "-a", "vivaldi"]).decode()
                    for line in out.splitlines():
                        if "--remote-debugging-port=" in line:
                            existing_port = int(line.split("--remote-debugging-port=")[1].split()[0])
                            break
                except Exception:
                    pass

                if existing_port:
                    cdp_port = existing_port
                    logger.info("Found existing Vivaldi browser on CDP port %s", cdp_port)
                else:
                    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                        s.bind(('', 0))
                        cdp_port = s.getsockname()[1]
                    
                    profile_dir = str(Path.home() / ".jarvis_vivaldi_profile")
                    self._vivaldi_proc = subprocess.Popen([
                        vivaldi_path,
                        "--no-sandbox",
                        "--disable-gpu",
                        "--disable-dev-shm-usage",
                        f"--user-data-dir={profile_dir}",
                        f"--remote-debugging-port={cdp_port}",
                        "--no-first-run"
                    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                
                self._cdp_port = cdp_port
                
                import urllib.request
                for _ in range(20):
                    try:
                        with urllib.request.urlopen(f"http://localhost:{cdp_port}/json/version", timeout=0.5) as resp:
                            if resp.status == 200:
                                break
                    except Exception:
                        time.sleep(0.25)
                
                self.browser = await self.playwright.chromium.connect_over_cdp(f"http://localhost:{cdp_port}")
                self.context = self.browser.contexts[0]
                self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
                launched = True
            except Exception as exc:
                logger.warning("Vivaldi launch failed (%s). Falling back to Playwright Chromium...", exc)
                try:
                    if self.browser:
                        await self.browser.close()
                except Exception:
                    pass
                try:
                    if hasattr(self, '_vivaldi_proc') and self._vivaldi_proc:
                        self._vivaldi_proc.kill()
                        self._vivaldi_proc = None
                except Exception:
                    pass
                self.browser = None
                self.context = None
                self.page = None

        if not launched:
            logger.info("Launching Playwright Chromium browser with CDP port")
            import socket
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('', 0))
                cdp_port = s.getsockname()[1]
            self._cdp_port = cdp_port
            self.browser = await self.playwright.chromium.launch(
                headless=False,
                args=[f"--remote-debugging-port={cdp_port}"]
            )
            self.context = await self.browser.new_context(**context_kwargs)
            self.page = await self.context.new_page()

        try:
            self.context.on("page", lambda page: setattr(self, "page", page))
        except Exception:
            pass

    async def state(self) -> dict:
        await self.start()
        self._pick_active_page()
        try:
            pages_debug = [getattr(p, "url", None) for p in self.context.pages]
        except Exception:
            pages_debug = []
        logger.info(
            "browser.state after start self=%s browser=%s context=%s page=%s current_url=%s pages=%s",
            id(self),
            id(self.browser) if self.browser else None,
            id(self.context) if self.context else None,
            id(self.page) if self.page else None,
            getattr(self.page, "url", None) if self.page else None,
            pages_debug,
        )

        try:
            title = await self.page.title()
        except Exception:
            title = ""
        try:
            url = self.page.url
        except Exception:
            url = ""

        pages = []
        try:
            for i, p in enumerate(self.context.pages):
                if not _page_alive(p):
                    continue
                try:
                    p_title = await p.title()
                except Exception:
                    p_title = ""
                try:
                    p_url = p.url
                except Exception:
                    p_url = ""
                pages.append(
                    {
                        "index": i,
                        "title": p_title,
                        "url": p_url,
                        "active": p is self.page,
                    }
                )
        except Exception:
            pass

        return {
            "title": title,
            "url": url,
            "pages": pages,
            "site": self._site(),
            "hints": self._hints(),
            "text": await self._page_text(),
        }

    async def navigate(self, url: str):
        await self.start()
        if "://" not in url:
            url = "https://" + url
        logger.info("goto %s", url)
        await self.page.goto(url, wait_until="domcontentloaded")
        await self._promote_newest_page()
        await self.page.wait_for_timeout(2500)
        await self._dismiss_common_popups()
        await self.page.wait_for_timeout(1000)
        await self._dismiss_common_popups()
        return await self.state()

    async def open(self, url: str):
        return await self.navigate(url)

    async def search(self, query: str):
        return await self.open("https://duckduckgo.com/?q=" + quote_plus(query))

    async def open_first_result(self):
        await self.start()
        selectors = [
            "a[data-testid='result-title-a']",
            "article a[href]",
            "main a[href]",
            "a#video-title",
            "ytd-video-renderer a#video-title",
            "ytd-video-renderer a#thumbnail",
        ]
        await self._dismiss_common_popups()

        for selector in selectors:
            try:
                loc = self.page.locator(selector)
                if await loc.count() == 0:
                    continue
                await loc.first.click(timeout=2500, force=True)
                await self.page.wait_for_timeout(800)
                await self._dismiss_common_popups()
                return await self.state()
            except Exception:
                continue

        return await self.state()

    async def search_open_first(self, query: str):
        await self.search(query)
        await self.page.wait_for_timeout(700)
        return await self.open_first_result()

    async def youtube_search(self, query: str):
        await self.open("https://www.youtube.com/results?search_query=" + quote_plus(query))
        await self.page.wait_for_timeout(1200)
        return await self.open_first_result()

    async def click(self, selector: str):
        await self.start()
        await self._dismiss_common_popups()
        logger.info("click %s", selector)
        
        try:
            loc = self.page.locator(selector).first
            if await loc.count() > 0:
                await loc.click(timeout=5000, force=True)
                return await self.state()
        except Exception:
            pass
            
        for frame in self.page.frames:
            try:
                loc = frame.locator(selector).first
                if await loc.count() > 0:
                    await loc.click(timeout=5000, force=True)
                    return await self.state()
            except Exception:
                continue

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
        try:
            await self.page.fill(selector, text, timeout=5000)
        except Exception as e:
            logger.warning("fill failed (%s), trying click and keyboard.type", e)
            try:
                loc = self.page.locator(selector).first
                await loc.click(force=True, timeout=5000)
                await self.page.wait_for_timeout(500)
                await self.page.keyboard.type(text)
            except Exception:
                if "search" in selector.lower():
                    logger.info("Fallback to get_by_placeholder('search')")
                    try:
                        loc = self.page.get_by_placeholder("search", exact=False).first
                        await loc.click(force=True, timeout=5000)
                        await self.page.wait_for_timeout(500)
                        await self.page.keyboard.type(text)
                    except Exception as e2:
                        raise e2
                else:
                    raise e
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
        await self.page.wait_for_timeout(500)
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

    async def extract_page_content(self):
        await self.start()
        await self._dismiss_common_popups()

        title = ""
        try:
            title = await self.page.title()
        except Exception:
            pass

        text = await self._page_text(limit=8000)

        links = []
        buttons = []
        inputs = []

        try:
            links = await self.page.locator("a").evaluate_all(
                """els => els.slice(0, 20).map(el => ({
                    text: (el.innerText || '').trim().slice(0, 120),
                    href: el.href || ''
                }))"""
            )
        except Exception:
            pass

        try:
            buttons = await self.page.locator("button").evaluate_all(
                """els => els.slice(0, 20).map(el => ({
                    text: (el.innerText || '').trim().slice(0, 120)
                }))"""
            )
        except Exception:
            pass

        try:
            inputs = await self.page.locator("input, textarea").evaluate_all(
                """els => els.slice(0, 20).map(el => ({
                    name: el.name || '',
                    type: el.type || '',
                    placeholder: el.placeholder || ''
                }))"""
            )
        except Exception:
            pass

        return {
            "title": title,
            "url": self.page.url,
            "site": self._site(),
            "hints": self._hints(),
            "text": text,
            "links": links,
            "buttons": buttons,
            "inputs": inputs,
        }

    async def act(self, instruction: str):
        await self.start()
        await self._dismiss_common_popups()
        logger.info("act %s", instruction)

        try:
            import sys
            if sys.version_info >= (3, 14):
                import asyncio.timeouts
                if not hasattr(asyncio.timeouts.Timeout, "_safe_patched"):
                    def safe_on_timeout(self):
                        if hasattr(self, "_task") and self._task and not self._task.done():
                            try:
                                self._task.cancel()
                            except RecursionError:
                                pass
                    asyncio.timeouts.Timeout._on_timeout = safe_on_timeout
                    asyncio.timeouts.Timeout._safe_patched = True
            import langchain_core.messages.utils
            if not getattr(langchain_core.messages.utils, "_bu_patched", False):
                orig_convert = langchain_core.messages.utils._convert_to_message
                def fix_content(content):
                    if isinstance(content, list):
                        fixed = []
                        for item in content:
                            if hasattr(item, "model_dump"):
                                d = item.model_dump()
                                if d.get("type") == "text":
                                    fixed.append({"type": "text", "text": d.get("text", "")})
                                elif d.get("type") == "image_url":
                                    img_data = d.get("image_url", {})
                                    url_val = img_data.get("url") if isinstance(img_data, dict) else str(img_data)
                                    fixed.append({"type": "image_url", "image_url": {"url": url_val}})
                                else:
                                    fixed.append(d)
                            else:
                                fixed.append(item)
                        return fixed
                    return content

                def patched_convert_to_message(message):
                    if not isinstance(message, (langchain_core.messages.BaseMessage, str, dict, list, tuple)):
                        role = getattr(message, "role", None) or getattr(message, "type", "user")
                        content = fix_content(getattr(message, "content", ""))
                        return langchain_core.messages.utils._create_message_from_message_type(str(role), content)
                    return orig_convert(message)

                langchain_core.messages.utils._convert_to_message = patched_convert_to_message
                langchain_core.messages.utils._bu_patched = True

            import browser_use.tokens.service
            if not getattr(browser_use.tokens.service, "_bu_patched", False):
                from browser_use.agent.views import AgentOutput
                
                def patched_register(token_service, llm):
                    instance_id = str(id(llm))
                    if instance_id in token_service.registered_llms:
                        return llm
                    token_service.registered_llms[instance_id] = llm
                    model_attr = getattr(llm, "model_name", getattr(llm, "model", "default"))
                    token_service._pricing_model_names[model_attr] = token_service._get_pricing_model_name(llm)

                    structured_llm = llm.with_structured_output(AgentOutput, method="function_calling")

                    class LLMResponseContainer:
                        def __init__(self, completion):
                            self.completion = completion
                            self.usage = {}

                    async def tracked_ainvoke(messages, output_format=None, **kwargs):
                        kwargs.pop("session_id", None)
                        kwargs.pop("output_format", None)
                        try:
                            parsed_res = await structured_llm.ainvoke(messages, **kwargs)
                        except Exception as exc:
                            is_rate_limit = "rate limit" in str(exc).lower() or "429" in str(exc)
                            if is_rate_limit and hasattr(llm, "_fallback_llm"):
                                logger.warning("Browser-use hit rate limit on primary model. Switching to fallback model.")
                                fallback_llm = llm._fallback_llm
                                fallback_structured = fallback_llm.with_structured_output(AgentOutput, method="function_calling")
                                parsed_res = await fallback_structured.ainvoke(messages, **kwargs)
                            else:
                                raise exc
                        return LLMResponseContainer(completion=parsed_res)

                    object.__setattr__(llm, "ainvoke", tracked_ainvoke)
                    return llm

                browser_use.tokens.service.TokenCost.register_llm = patched_register
                browser_use.tokens.service._bu_patched = True

            from browser_use import Agent
            from browser_use import Browser as BrowserUseBrowser
            from jarvis.config import settings

            llm_instance = None
            vision_enabled = True
            
            if settings.JARVIS_PROVIDER == "groq":
                from langchain_groq import ChatGroq
                model_name = settings.GROQ_MODEL
                primary_llm = ChatGroq(model=model_name, max_retries=0)
                fallback_llm = ChatGroq(model=settings.GROQ_FALLBACK_MODEL or "llama-3.1-8b-instant", max_retries=0)
                llm_instance = primary_llm
                llm_instance._fallback_llm = fallback_llm
                
                if "llama-3.3" in model_name.lower():
                    vision_enabled = False
            elif settings.GEMINI_API_KEY:
                from langchain_google_genai import ChatGoogleGenerativeAI
                llm_instance = ChatGoogleGenerativeAI(
                    model=settings.GEMINI_MODEL or "models/gemini-flash-latest",
                    google_api_key=settings.GEMINI_API_KEY,
                )
                object.__setattr__(llm_instance, "provider", "google")
                object.__setattr__(llm_instance, "model_name", settings.GEMINI_MODEL or "models/gemini-flash-latest")
                vision_enabled = True
            elif settings.JARVIS_PROVIDER == "gemini":
                from langchain_google_genai import ChatGoogleGenerativeAI
                llm_instance = ChatGoogleGenerativeAI(model=settings.GEMINI_MODEL)

            if llm_instance is not None:
                if not hasattr(llm_instance, "provider"):
                    object.__setattr__(llm_instance, "provider", settings.JARVIS_PROVIDER)
                if not hasattr(llm_instance, "model_name"):
                    m_name = getattr(llm_instance, "model", getattr(llm_instance, "model_name", "default"))
                    object.__setattr__(llm_instance, "model_name", str(m_name))

            if not hasattr(self, "_bu_browser") or self._bu_browser is None:
                self._bu_browser = BrowserUseBrowser(headless=False, keep_alive=True)
            bu_browser = self._bu_browser

            history_context = getattr(self, "_bu_history", "")
            full_task = f"Prior steps: {history_context}\nNext task: {instruction}" if history_context else instruction

            agent = Agent(
                task=full_task,
                browser=bu_browser,
                llm=llm_instance,
                enable_planning=True,
                use_vision=vision_enabled,
                vision_detail_level="low",
                max_actions_per_step=3,
                max_failures=2,
                message_compaction=True,
            )

            result = await agent.run()
            if result.is_done():
                new_history = result.final_result() or "Task completed successfully."
                self._bu_history = f"{self._bu_history}\n- {instruction}: {new_history}".strip()

            return {
                "ok": True,
                "instruction": instruction,
                "result": str(result)[:4000],
                "state": await self.state(),
            }
        except Exception as e:
            logger.exception("browser-use act failed")
            return {
                "ok": False,
                "instruction": instruction,
                "error": str(e),
                "state": await self.state(),
            }

    async def get_session_state(self, path: str | None = None, name: str | None = None):
        await self.start()

        if path is None:
            path = str(session_path(name or "default"))

        Path(path).parent.mkdir(parents=True, exist_ok=True)
        await self.context.storage_state(path=path)
        self._storage_state_path = path
        return {"ok": True, "path": path}

    async def load_session_state(self, path: str | None = None, name: str | None = None):
        if path is None:
            path = str(session_path(name or "default"))

        exists = Path(path).exists()
        self._storage_state_path = path if exists else None

        if self.context:
            try:
                await self.context.close()
            except Exception:
                pass
            self.context = None
            self.page = None

        await self.start()
        return {"ok": exists, "path": path}

    async def screenshot(self, path: str = "page.png"):
        await self.start()
        await self._dismiss_common_popups()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        logger.info("screenshot %s", path)
        image_bytes = await self.page.screenshot(path=path, full_page=True)
        return {
            "file": path,
            "image_bytes": image_bytes,
            "title": await self.page.title(),
            "url": self.page.url,
            "site": self._site(),
            "hints": self._hints(),
        }

    async def capture_evidence(self, task_id: str, step_index: int, step_label: str):
        await self.start()
        await self._dismiss_common_popups()

        path = screenshot_path(task_id, step_index, step_label)
        path.parent.mkdir(parents=True, exist_ok=True)

        logger.info("capture_evidence %s %s %s", task_id, step_index, step_label)
        await self.page.screenshot(path=str(path), full_page=True)

        record = {
            "task_id": task_id,
            "step_index": step_index,
            "step_label": step_label,
            "url": self.page.url,
            "path": str(path),
        }
        append_metadata(task_id, record)

        return {
            "ok": True,
            "task_id": task_id,
            "step_index": step_index,
            "step_label": step_label,
            "path": str(path),
            "url": self.page.url,
        }


    async def verify(
        self,
        status: str,
        evidence_text: str,
        screenshot_paths: list[str] | None = None,
        notes: str = "",
    ):
        verdict = make_verdict(status, evidence_text, screenshot_paths, notes)
        return {
            "ok": True,
            "verdict": verdict,
        }

    async def retry_status(self, status: str, retries_used: int, max_retries: int = 2):
        decision = retry_decision(status, retries_used, max_retries)
        return {
            "ok": True,
            "decision": decision,
        }

    async def submit(self, approved: bool = False):
        gate = gate_decision("submit", approved)

        if not gate["allowed"]:
            return {
                "ok": False,
                "blocked": True,
                "gate": gate,
            }

        return {
            "ok": True,
            "blocked": False,
            "gate": gate,
            "state": await self.state(),
        }

    async def close(self):
        for resource, method in (
            (self.context, "close"),
            (self.browser, "close"),
            (self.playwright, "stop"),
        ):
            if resource is not None:
                try:
                    await getattr(resource, method)()
                except Exception:
                    pass
        
        try:
            if hasattr(self, '_vivaldi_proc') and self._vivaldi_proc:
                self._vivaldi_proc.kill()
                self._vivaldi_proc = None
        except Exception:
            pass
