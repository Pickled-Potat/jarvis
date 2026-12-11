from jarvis.tools.action_logger import log_action

log_action(
    "test",
    {"hello": "world"},
    "worked",
    True
)

print("done")
