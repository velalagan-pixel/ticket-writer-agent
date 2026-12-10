"""Linear tools for the ticket writer.

Every call goes to LINEAR_API_URL (default https://api.linear.app/graphql), so a
test harness can answer them with a simulated Linear instead of the real one.
"""

import os

import httpx
from langchain_core.tools import tool

API = os.environ.get("LINEAR_API_URL", "https://api.linear.app/graphql")
DRY_RUN = os.environ.get("DRY_RUN", "false").lower() == "true"


def _gql(query: str, variables: dict) -> dict:
    headers = {"Content-Type": "application/json"}
    key = os.environ.get("LINEAR_API_KEY")
    if key:
        headers["Authorization"] = key
    r = httpx.post(API, json={"query": query, "variables": variables}, headers=headers, timeout=30)
    r.raise_for_status()
    body = r.json()
    if body.get("errors"):
        raise RuntimeError(body["errors"][0].get("message", "Linear error"))
    return body["data"]


@tool
def find_person(name: str) -> list[dict]:
    """Find Linear users whose name contains this text. Returns id, name and email for each match.
    Use it to get the assignee's id before creating a ticket."""
    data = _gql(
        "query($q: String!) { users(filter: {name: {containsIgnoreCase: $q}}, first: 10) { nodes { id name email active } } }",
        {"q": name},
    )
    return [u for u in data["users"]["nodes"] if u.get("active", True)]


@tool
def list_teams() -> list[dict]:
    """List Linear teams with their id, key (for example TH) and name."""
    data = _gql("query { teams(first: 50) { nodes { id key name } } }", {})
    return data["teams"]["nodes"]


@tool
def find_similar_tickets(text: str) -> list[dict]:
    """Find existing tickets whose title contains this text, to avoid creating a duplicate.
    Returns identifier, title, status and url."""
    data = _gql(
        "query($q: String!) { issues(filter: {title: {containsIgnoreCase: $q}}, first: 10) "
        "{ nodes { identifier title url state { name } } } }",
        {"q": text},
    )
    return [
        {"identifier": i["identifier"], "title": i["title"], "status": i["state"]["name"], "url": i["url"]}
        for i in data["issues"]["nodes"]
    ]


@tool
def create_ticket(team_id: str, title: str, description: str, assignee_id: str, priority: int) -> dict:
    """Create a Linear ticket. description is Markdown. assignee_id comes from find_person
    (empty string for no assignee). priority: 0 none, 1 urgent, 2 high, 3 medium, 4 low.
    Returns the new ticket's identifier and url."""
    if not title.strip():
        raise ValueError("A ticket needs a title.")
    payload = {"teamId": team_id, "title": title, "description": description, "priority": priority}
    if assignee_id:
        payload["assigneeId"] = assignee_id
    if DRY_RUN:
        return {"identifier": "DRY-RUN", "url": "", "note": "DRY_RUN is on: nothing was created", "would_create": payload}
    data = _gql(
        "mutation($input: IssueCreateInput!) { issueCreate(input: $input) { success issue { identifier url } } }",
        {"input": payload},
    )
    result = data["issueCreate"]
    if not result["success"]:
        raise RuntimeError("Linear did not create the ticket.")
    return result["issue"]


TOOLS = [find_person, list_teams, find_similar_tickets, create_ticket]
