import asyncio
from playwright.async_api import async_playwright
import shutil
import subprocess
import time

async def test():
    vivaldi_path = shutil.which("vivaldi") or shutil.which("vivaldi-stable")
    print("Vivaldi path:", vivaldi_path)
    
    # Launch Vivaldi directly
    proc = subprocess.Popen([
        vivaldi_path,
        "--no-sandbox",
        "--disable-gpu",
        "--disable-dev-shm-usage",
        "--user-data-dir=/tmp/vivaldi-test-profile",
        "--remote-debugging-port=9222",
        "--no-first-run",
        "--disable-features=TranslateUI"
    ])
    
    time.sleep(3) # Wait for it to start
    
    async with async_playwright() as p:
        try:
            print("Connecting to Vivaldi over CDP...")
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
            print("Connected!")
            
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else await context.new_page()
            
            print("Page obtained. Going to example.com...")
            await page.goto("https://www.example.com")
            print("Title:", await page.title())
            
            await browser.close()
        except Exception as e:
            print("Error:", e)
        finally:
            proc.kill()

asyncio.run(test())
