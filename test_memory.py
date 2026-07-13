import json
from mem0 import Memory

with open("config/mem0_config.json", "r") as f:
    config = json.load(f)

memory = Memory.from_config(config)

user_id = "parvg"

memory.add(
    "My favourite editor is Neovim.",
    user_id=user_id,
)

results = memory.search(
    "What is my favourite editor?",
    user_id=user_id,
)

print(results)
