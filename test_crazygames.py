import asyncio
from jarvis.browser.browser import Browser

async def main():
    b = Browser()
    print("Opening CrazyGames...")
    await b.open("https://www.crazygames.com/")
    print("Extracting page content...")
    content = await b.extract_page_content()
    print("Inputs found:", content.get("inputs", []))
    
    print("Typing in search...")
    # It might have a specific selector, let's see what inputs there are
    for i in content.get("inputs", []):
        if "search" in str(i).lower():
            print("Found search input:", i)
    
    print("Waiting 3s...")
    await asyncio.sleep(3)
    
    print("Taking screenshot...")
    await b.screenshot("crazygames.png")
    
    await b.close()
    
asyncio.run(main())
