from jarvis.executors.assistant import respond

async def run(task: str, max_steps: int = 5):

    history = []

    current = task

    for step in range(max_steps):

        result = await respond(current)

        history.append(result)

        if result["plan"]["type"] == "chat":
            return history

        current = (
            "Continue the task.\n"
            f"Previous result:\n{result}"
        )

    return history
