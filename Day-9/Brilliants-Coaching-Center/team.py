
from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from agents import (
    admissions_agent,
    marketing_agent,
    owner_approval,
    operations_agent,
    decline_agent,
)


# --------------------------------------------------
# 1. SHARED WORKFORCE STATE
# --------------------------------------------------

class TeamState(TypedDict, total=False):
    message: str
    next: str
    reason: str
    enquiry: dict
    needs_approval: bool
    approved: bool
    post: str
    reply: str


# --------------------------------------------------
# 2. SUPERVISOR DECISION MODEL
# --------------------------------------------------

class SupervisorDecision(BaseModel):
    next: Literal[
        "admissions",
        "marketing",
        "operations",
        "FINISH",
    ] = Field(
        description="The next agent to handle the request"
    )

    reason: str = Field(
        description="Reason for selecting this agent"
    )


from tools import llm

supervisor_llm = llm.with_structured_output(
    SupervisorDecision
)


# --------------------------------------------------
# 3. SUPERVISOR
# --------------------------------------------------

def supervisor(state: TeamState) -> dict:
    """Decide which specialist should handle the request."""

    # Hardcoded safety rules take priority over AI decisions.

    if state.get("approved") is True:
        return {
            "next": "operations",
            "reason": "Owner approved the enquiry.",
        }

    if state.get("approved") is False:
        return {
            "next": "FINISH",
            "reason": "Owner rejected the enquiry.",
        }

    if state.get("needs_approval") is True:
        return {
            "next": "owner_approval",
            "reason": "Complete enquiry requires owner approval.",
        }

    if state.get("reply"):
        return {
            "next": "FINISH",
            "reason": "The request has already been handled.",
        }

    # Owner requests are routed to marketing.
    if state["message"].strip().lower().startswith("owner:"):
        return {
            "next": "marketing",
            "reason": "Owner requested marketing support.",
        }

    prompt = f"""
    You are the supervisor of an AI workforce at a coaching center.

    Available agents:
    - admissions: Handles student and parent enquiries.
    - marketing: Creates promotional content when explicitly requested.
    - operations: Handles approved admission records only.
    - FINISH: When no action is required.

    Rules:
    - Student admission, fee, timing and course questions go to admissions.
    - Do not send an unapproved enquiry to operations.
    - Choose the most suitable agent.

    User request:
    {state['message']}
    """

    decision = supervisor_llm.invoke(prompt)

    return {
        "next": decision.next,
        "reason": decision.reason,
    }


# --------------------------------------------------
# 4. ROUTING
# --------------------------------------------------


def route_supervisor(state: TeamState) -> str:
    """Route requests safely to the correct workforce node."""

    next_step = state.get("next", "FINISH")

    # Only an already-approved enquiry can reach operations.
    if next_step == "operations":
        if state.get("approved") is True:
            return "operations"
        return "owner_approval"

    # Explicit owner approval request.
    if next_step == "owner_approval":
        return "owner_approval"

    if next_step in ("admissions", "marketing"):
        return next_step

    return "FINISH"



def route_after_approval(state: TeamState) -> str:
    if state.get("approved") is True:
        return "operations"

    return "decline"


# --------------------------------------------------
# 5. BUILD WORKFORCE GRAPH
# --------------------------------------------------

builder = StateGraph(TeamState)

builder.add_node("supervisor", supervisor)
builder.add_node("admissions", admissions_agent)
builder.add_node("marketing", marketing_agent)
builder.add_node("owner_approval", owner_approval)
builder.add_node("operations", operations_agent)
builder.add_node("decline", decline_agent)

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route_supervisor,
    {
        "admissions": "admissions",
        "marketing": "marketing",
        "owner_approval": "owner_approval",
        "operations": "operations",
        "FINISH": END,
    },
)

builder.add_edge("admissions", "supervisor")
builder.add_edge("marketing", END)

builder.add_conditional_edges(
    "owner_approval",
    route_after_approval,
    {
        "operations": "operations",
        "decline": "decline",
    },
)

builder.add_edge("operations", END)
builder.add_edge("decline", END)


# --------------------------------------------------
# 6. COMPILE WITH MEMORY
# --------------------------------------------------

graph = builder.compile(
    checkpointer=InMemorySaver()
)
