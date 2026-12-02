# graph.py

from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt

from tools import llm, COACHING_INFO, save_admission


# 1. Structured enquiry model
class Enquiry(BaseModel):
    student_name: str = Field(description="Student's name")
    class_name: str = Field(description="Student's class or grade")
    subject: str = Field(description="Subject or course requested")
    contact: str = Field(
        default="Not provided",
        description="Contact details if provided by the customer"
    )
    enquiry_type: Literal[
        "admission", "fees", "timings", "general"
    ] = Field(description="Type of enquiry")
    message: str = Field(description="Summary of the enquiry")


# 2. Workflow state
class WorkforceState(TypedDict, total=False):
    message: str
    enquiry: dict
    approved: bool
    reply: str


# 3. AI extraction
extractor = llm.with_structured_output(Enquiry)


# 4. Sales & Student Support Agent
def sales(state: WorkforceState) -> dict:

    prompt = f"""
    You are the Sales and Student Support Agent for
    {COACHING_INFO['center_name']}.

    Coaching center information:
    {COACHING_INFO}

    Extract the student enquiry from the customer's message.

    Rules:
    - Do not invent student names or contact details.
    - If information is missing, use "Not provided".
    - Identify whether the enquiry is admission, fees, timings or general.
    - Summarize the enquiry clearly.
    - Do not promise admission or enrollment.

    Customer message:
    {state['message']}
    """

    enquiry = extractor.invoke(prompt)

    return {"enquiry": enquiry.model_dump()}


# 5. Owner approval
def owner_approval(state: WorkforceState) -> dict:

    decision = interrupt({
        "question": "Approve this student enquiry?",
        "enquiry": state["enquiry"]
    })

    return {
        "approved": str(decision).strip().lower() in ("yes", "y")
    }


# 6. Operations Agent
def operations(state: WorkforceState) -> dict:

    enquiry = state["enquiry"]

    save_admission(enquiry)

    return {
        "reply": (
            f"Enquiry successfully recorded for "
            f"{enquiry['student_name']} at {COACHING_INFO['center_name']}."
        )
    }


# 7. Decline handler
def decline(state: WorkforceState) -> dict:

    return {
        "reply": (
            "The enquiry was not approved by the owner. "
            "No record was saved."
        )
    }


# 8. Routing
def after_approval(state: WorkforceState) -> str:

    if state["approved"]:
        return "operations"

    return "decline"


# 9. Build the graph
builder = StateGraph(WorkforceState)

builder.add_node("sales", sales)
builder.add_node("owner_approval", owner_approval)
builder.add_node("operations", operations)
builder.add_node("decline", decline)

builder.add_edge(START, "sales")
builder.add_edge("sales", "owner_approval")

builder.add_conditional_edges(
    "owner_approval",
    after_approval,
    {
        "operations": "operations",
        "decline": "decline"
    }
)

builder.add_edge("operations", END)
builder.add_edge("decline", END)

# 10. Compile with checkpointing
graph = builder.compile(
    checkpointer=InMemorySaver()
)