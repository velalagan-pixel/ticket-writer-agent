"""The ticket writer's own tracker: teams, people and tickets kept in a local JSON file.

The tools are plain functions over this store. They call no outside service, so a test
environment can stand in front of them and answer with its own data.

TRACKER_FILE picks the file (default data/tracker.json, created from data/seed.json on first use).
"""

import json
import os
import shutil
import threading
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.tools import StructuredTool

HERE = Path(__file__).resolve().parent
SEED = HERE / "data" / "seed.json"
_lock = threading.Lock()


def _path() -> Path:
    return Path(os.environ.get("TRACKER_FILE", HERE / "data" / "tracker.json"))


def _load() -> dict:
    path = _path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SEED, path)
    return json.loads(path.read_text(encoding="utf-8"))


def _save(data: dict) -> None:
    _path().write_text(json.dumps(data, indent=2), encoding="utf-8")


def find_person(name: str) -> list[dict]:
    """Find people whose name contains this text. Returns id, name and email for each match.
    Use it to get the assignee's id before creating a ticket."""
    q = name.strip().lower()
    if not q:
        raise ValueError("Give part of a name to search for.")
    return [p for p in _load()["people"] if q in p["name"].lower() and p.get("active", True)]


def list_teams() -> list[dict]:
    """List teams with their id, key (for example TH) and name."""
    return _load()["teams"]


def find_similar_tickets(text: str) -> list[dict]:
    """Find existing tickets whose title contains this text, to avoid creating a duplicate.
    Returns identifier, title, status and url."""
    q = text.strip().lower()
    if not q:
        raise ValueError("Give a word or phrase to search ticket titles for.")
    return [
        {k: t[k] for k in ("identifier", "title", "status", "url")}
        for t in _load()["tickets"]
        if q in t["title"].lower()
    ]


def create_ticket(team_id: str, title: str, description: str, assignee_id: str, priority: int) -> dict:
    """Create a ticket. description is Markdown. assignee_id comes from find_person
    (empty string for no assignee). priority: 0 none, 1 urgent, 2 high, 3 medium, 4 low.
    Returns the new ticket's identifier and url."""
    if not title.strip():
        raise ValueError("A ticket needs a title.")
    if priority not in (0, 1, 2, 3, 4):
        raise ValueError("priority must be 0, 1, 2, 3 or 4.")
    with _lock:
        data = _load()
        team = next((t for t in data["teams"] if t["id"] == team_id), None)
        if team is None:
            raise ValueError(f"No team with id {team_id!r}. Use list_teams to get the id.")
        if assignee_id and not any(p["id"] == assignee_id for p in data["people"]):
            raise ValueError(f"No person with id {assignee_id!r}. Use find_person to get the id.")
        number = 1 + max((t["number"] for t in data["tickets"] if t["team_id"] == team_id), default=0)
        identifier = f"{team['key']}-{number}"
        ticket = {
            "identifier": identifier,
            "number": number,
            "team_id": team_id,
            "title": title.strip(),
            "description": description,
            "assignee_id": assignee_id or None,
            "priority": priority,
            "status": "Todo",
            "url": f"https://tracker.example/{identifier}",
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        data["tickets"].append(ticket)
        _save(data)
    return {"identifier": identifier, "url": ticket["url"]}


TOOLS = [StructuredTool.from_function(f) for f in (find_person, list_teams, find_similar_tickets, create_ticket)]
