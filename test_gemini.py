import os
import asyncio
from dotenv import load_dotenv
load_dotenv()
from langchain_google_genai import ChatGoogleGenerativeAI

async def main():
    llm = ChatGoogleGenerativeAI(
        model="gemini-1.5-flash",
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )
    try:
        res = await llm.ainvoke("hello")
        print("Gemini 1.5 flash response:", res.content)
    except Exception as e:
        print("Gemini 1.5 flash error:", e)
        
    llm2 = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )
    try:
        res = await llm2.ainvoke("hello")
        print("Gemini 2.0 flash response:", res.content)
    except Exception as e:
        print("Gemini 2.0 flash error:", e)

asyncio.run(main())
