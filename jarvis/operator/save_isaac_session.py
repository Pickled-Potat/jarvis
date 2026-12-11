import asyncio
from pathlib import Path
from playwright.async_api import async_playwright
from playwright_stealth import Stealth

SESSION_PATH = Path("/home/parvg/jarvis/.isaac_session_state.json")

async def main():
    print("Launching browser for Isaac Physics authentication...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()
        await Stealth().apply_stealth_async(page)
        
        print("Navigating to Isaac Physics login page...")
        await page.goto("https://isaacphysics.org/login", wait_until="domcontentloaded")
        
        print("\n" + "="*60)
        print("PLEASE LOG IN TO ISAAC PHYSICS IN THE OPENED BROWSER WINDOW.")
        print("Once you are logged in, press ENTER here in the terminal to save your session.")
        print("="*60 + "\n")
        
        input("Press ENTER after logging in...")
        
        await context.storage_state(path=str(SESSION_PATH))
        print(f"Session saved successfully to {SESSION_PATH}!")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
