import sys
import json
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

SESSION_PATH = Path("/home/parvg/jarvis/.isaac_session_state.json")

async def extract_assignment(url: str):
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
        await page.wait_for_timeout(3000)
        
        # Extract title
        title = await page.title()
        
        # Extract question elements
        questions_data = []
        
        # Locating question containers (Isaac Physics usually wraps questions in specific sections)
        question_nodes = await page.locator(".ru-question-wrapper, .isaac-question, div[data-question-id]").all()
        
        if not question_nodes:
            # Fallback to general content extraction if specific selectors aren't present
            body_text = await page.locator("main, body").first.inner_text()
            print("--- GENERAL PAGE CONTENT ---")
            print(body_text[:4000])
        else:
            for idx, q_node in enumerate(question_nodes):
                q_text = await q_node.inner_text()
                
                # Extract LaTeX inputs if any
                inputs = await q_node.locator("input").evaluate_all(
                    "els => els.map(e => ({id: e.id, name: e.name, placeholder: e.placeholder, value: e.value}))"
                )
                
                questions_data.append({
                    "index": idx + 1,
                    "text": q_text,
                    "inputs": inputs
                })
            
            print(json.dumps({"title": title, "url": url, "questions": questions_data}, indent=2))
            
        await browser.close()

if __name__ == "__main__":
    target_url = sys.argv[1] if len(sys.argv) > 1 else "https://isaacphysics.org"
    asyncio.run(extract_assignment(target_url))
