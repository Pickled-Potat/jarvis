import sys
import json
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

SESSION_PATH = Path("/home/parvg/jarvis/.isaac_session_state.json")

async def submit_answer(url: str, selector: str, answer_value: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        
        context_kwargs = {}
        if SESSION_PATH.exists():
            context_kwargs["storage_state"] = str(SESSION_PATH)
            
        context = await browser.new_context(**context_kwargs)
        page = await context.new_page()
        await Stealth().apply_stealth_async(page)
        
        print(f"Navigating to {url}...")
        await page.goto(url, wait_until="networkidle")
        await page.wait_for_timeout(2000)
        
        # Locate input
        print(f"Typing answer '{answer_value}' into selector '{selector}'...")
        input_loc = page.locator(selector).first
        await input_loc.fill(str(answer_value))
        await page.wait_for_timeout(500)
        
        # Click check/submit button
        submit_btn = page.locator("button:has-text('Check'), button:has-text('Submit'), input[type='submit']").first
        if await submit_btn.count() > 0:
            print("Clicking submit button...")
            await submit_btn.click()
            await page.wait_for_timeout(3000)
            print("Answer submitted!")
        else:
            print("Submit button not found!")
            
        await browser.close()

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python isaac_submitter.py <url> <selector> <answer>")
        sys.exit(1)
        
    target_url = sys.argv[1]
    target_selector = sys.argv[2]
    val = sys.argv[3]
    asyncio.run(submit_answer(target_url, target_selector, val))
