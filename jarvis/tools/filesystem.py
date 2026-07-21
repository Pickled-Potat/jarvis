from pathlib import Path
import shutil

ROOT = Path.cwd().resolve()


def _safe(path: str) -> Path:
    p = (ROOT / path).resolve()

    if ROOT not in p.parents and p != ROOT:
        raise RuntimeError("Path escapes workspace")

    return p


async def run(arguments):

    action = arguments["action"]

    if action == "list":
        p = _safe(arguments.get("path", "."))

        return {
            "path": str(p),
            "entries": sorted(
                [
                    {
                        "name": x.name,
                        "type": "dir" if x.is_dir() else "file",
                    }
                    for x in p.iterdir()
                ],
                key=lambda x: (x["type"], x["name"]),
            ),
        }

    if action == "read":
        p = _safe(arguments["path"])

        return {
            "path": str(p),
            "content": p.read_text(errors="ignore"),
        }

    if action == "write":
        p = _safe(arguments["path"])

        p.parent.mkdir(parents=True, exist_ok=True)

        p.write_text(arguments["content"])

        return {"status": "written", "path": str(p)}

    if action == "mkdir":
        p = _safe(arguments["path"])
        p.mkdir(parents=True, exist_ok=True)

        return {"status": "created", "path": str(p)}

    if action == "delete":
        p = _safe(arguments["path"])
        if p == ROOT:
            return {"error": "refusing to delete the workspace root"}

        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink()

        return {"status": "deleted", "path": str(p)}

    if action == "move":
        src = _safe(arguments["src"])
        dst = _safe(arguments["dst"])
        if src == ROOT or dst == ROOT:
            return {"error": "refusing to move the workspace root"}

        dst.parent.mkdir(parents=True, exist_ok=True)

        shutil.move(src, dst)

        return {"status": "moved", "src": str(src), "dst": str(dst)}

    if action == "search":

        query = arguments["query"].lower()

        results = []

        for f in ROOT.rglob("*"):

            if not f.is_file():
                continue

            try:
                txt = f.read_text(errors="ignore")

                if query in txt.lower():

                    results.append(str(f.relative_to(ROOT)))

            except Exception:
                pass

        return {
            "query": query,
            "results": results[:100],
        }

    raise RuntimeError(action)
