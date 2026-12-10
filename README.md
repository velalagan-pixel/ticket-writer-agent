# Ticket writer (LangGraph)

Paste a Slack thread, bug report or piece of feedback and it creates one ticket in the team's
format (**Problem / Scope / Done when**), checks for duplicates first, and assigns the person named.

Built on **LangGraph**: a `StateGraph` with an `agent` node (Claude via `langchain-anthropic`) and a
`tools` node, looping until Claude stops calling tools.

## Tools

| Tool | What it does |
|---|---|
| `find_similar_tickets` | Existing tickets whose title matches, to avoid duplicates |
| `list_teams` | Teams (id, key, name) |
| `find_person` | People matching a name, for the assignee |
| `create_ticket` | Creates the ticket |

The tools are plain functions in `tracker.py` over the agent's own tracker: a JSON file
(`data/tracker.json`, created from `data/seed.json`). They call no outside service, so a
Future AGI test environment can stand in front of them with its own data.

## Run it

```powershell
cd "$HOME\Desktop\ticket-writer-agent"
.venv\Scripts\python -m pip install -r requirements.txt
$env:ANTHROPIC_API_KEY = "<your key>"
.venv\Scripts\python graph.py "Jaya: runs that time out show as Failed. Users can't tell a platform timeout from an agent failure."
```

As a service: `.venv\Scripts\python -m uvicorn server:api --port 8080`, then
`POST /v1/chat/completions` with `{"messages": [{"role": "user", "content": "..."}]}`.

## Tracing (Future AGI)

Traced with the traceAI auto tracer (LangChain/LangGraph and Anthropic): no tracing code in the agent.
Traces land in the Future AGI project `ticket-writer-agent`. Keys come from Future AGI → Keys and are
never committed. `run-traced.ps1` runs it once, dry, against the dev site:

```powershell
powershell -ExecutionPolicy Bypass -File .\run-traced.ps1
```

Give the venv's Python by path after `fi-instrument`; a bare `python` can pick a different Python.

## Settings

| Variable | Default |
|---|---|
| `ANTHROPIC_API_KEY` | required |
| `TRACKER_FILE` | `data/tracker.json` |
| `DEFAULT_TEAM_KEY` | `TH` |
| `AGENT_MODEL` | `claude-opus-5-5` |

## Things to test it on

- A clear bug with a named owner: one ticket, assigned, facts kept
- A thread that's already ticketed: no new ticket, links the existing one
- An owner name that matches nobody, or two people: unassigned, and it says so
- A thread with three separate asks: one main ticket, the rest under "Also raised"
- The tracker refusing a write: it says it couldn't create the ticket, never claims it did
