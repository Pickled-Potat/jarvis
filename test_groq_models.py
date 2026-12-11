import os
import asyncio
from dotenv import load_dotenv
load_dotenv()
from langchain_groq import ChatGroq

async def main():
    try:
        llm = ChatGroq(model="llama-3.2-90b-vision-preview", max_retries=0)
        res = await llm.ainvoke("hello")
        print("Llama 3.2 90B Vision response:", res.content)
    except Exception as e:
        print("Llama 3.2 90B Vision error:", e)
        
    try:
        llm = ChatGroq(model="llama-3.2-11b-vision-preview", max_retries=0)
        res = await llm.ainvoke("hello")
        print("Llama 3.2 11B Vision response:", res.content)
    except Exception as e:
        print("Llama 3.2 11B Vision error:", e)

asyncio.run(main())
