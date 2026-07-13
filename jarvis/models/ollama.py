from ollama import Client

client = Client(host="http://127.0.0.1:11434")

def chat(prompt: str, model: str = "qwen3:14b"):
    response = client.chat(
        model=model,
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
    )
    return response["message"]["content"]
