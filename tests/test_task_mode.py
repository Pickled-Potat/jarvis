from jarvis.loop.task_mode import TaskMode


def test_task_mode_flow():
    tm = TaskMode(task_id="task-1", max_retries=2)

    tm.add_subtask("question-1")
    tm.add_subtask("question-2")

    snap = tm.snapshot()
    assert snap["task_id"] == "task-1"
    assert len(snap["subtasks"]) == 2
    assert snap["current_index"] == 0
    assert snap["is_complete"] is False

    tm.attach_evidence("evidence/task-1/001_page_load.png")
    tm.record_verdict({"status": "failure"})
    snap = tm.snapshot()
    assert snap["subtasks"][0]["retries_used"] == 1
    assert snap["subtasks"][0]["evidence_paths"] == ["evidence/task-1/001_page_load.png"]

    tm.record_verdict({"status": "success"})
    snap = tm.snapshot()
    assert snap["subtasks"][0]["done"] is True

    tm.advance()
    snap = tm.snapshot()
    assert snap["current_index"] == 1

    tm.record_verdict({"status": "ambiguous"})
    snap = tm.snapshot()
    assert snap["subtasks"][1]["done"] is False

    tm.advance()
    snap = tm.snapshot()
    assert snap["is_complete"] is True
