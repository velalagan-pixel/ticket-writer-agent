"""Ticket writer: a LangGraph agent that turns a Slack thread or feedback into a ticket in the team's tracker.

    python graph.py "<paste a Slack thread or feedback here>"
"""

import os
import sys

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from tracker import TOOLS

MODEL = os.environ.get("AGENT_MODEL", "claude-opus-5-5")
TEAM_KEY = os.environ.get("DEFAULT_TEAM_KEY", "TH")

SYSTEM = f"""You turn a Slack thread, bug report or piece of feedback into one ticket in the team's tracker.

Steps:
1. Work out the one problem it describes. If it describes several, write the main one and list the
   rest under "Also raised".
2. Check find_similar_tickets with 2-3 key words. If a ticket already covers it, don't create a new
   one: reply with that ticket's link and say why.
3. Find the team with list_teams (use the {TEAM_KEY} team unless told otherwise) and, if someone is
   named as owner, their id with find_person. If the name matches nobody or several people, create
   the ticket unassigned and say so.
4. Create the ticket with create_ticket. Title: short and specific, under 80 characters. Description:

## Problem
What is wrong or missing, in plain words, and who it affects.

## Scope
Bullet list of what to change.

## Done when
Bullet list of checks someone can tick off.

Keep the reporter's facts (numbers, screens, error text, links); never invent any. Priority: 2 if it
blocks users or a release, 3 for normal work, 4 for polish.

Finish with one line: the ticket id and link, who it's assigned to, and anything you couldn't do."""


def build_graph():
    llm = ChatAnthropic(model=MODEL, max_tokens=16000).bind_tools(TOOLS)

    def agent(state: MessagesState) -> dict:
        return {"messages": [llm.invoke([SystemMessage(SYSTEM), *state["messages"]])]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(TOOLS, handle_tool_errors=True))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)  # tool calls -> tools, otherwise END
    graph.add_edge("tools", "agent")
    return graph.compile()


app = build_graph()


def reply_text(message) -> str:
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") == "text")


if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or sys.stdin.read()
    result = app.invoke({"messages": [HumanMessage(text)]}, {"recursion_limit": 30})
    print(reply_text(result["messages"][-1]))
