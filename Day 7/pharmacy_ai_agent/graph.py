from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from tools import llm, INVENTORY, save_approved_request_csv


class MedicineRequest(BaseModel):
    """Validated customer request for a medicine in the demo inventory."""
    customer_name: str = Field(description="Customer's full name", min_length=2)
    phone: str = Field(description="Customer contact number", min_length=5)
    medicine_id: Literal["med001", "med002"]
    medicine_name: str = Field(description="Exact medicine name from demo inventory")
    quantity: int = Field(description="Requested quantity", gt=0)


class PharmacyState(TypedDict, total=False):
    message: str
    request: dict
    approved: bool
    reply: str


extractor = llm.with_structured_output(MedicineRequest)


def receptionist(state: PharmacyState) -> dict:
    request = extractor.invoke(state["message"])
    data = request.model_dump()
    medicine_id = data["medicine_id"].lower()
    item = INVENTORY[medicine_id]

    if data["medicine_name"].strip().lower() != item["name"].lower():
        raise ValueError("Medicine ID and medicine name do not match demo inventory.")
    if data["quantity"] > item["quantity"]:
        raise ValueError("Requested quantity exceeds available demo stock.")

    data["medicine_id"] = medicine_id.upper()
    data["medicine_name"] = item["name"]
    data["unit_price"] = item["price"]
    data["total"] = round(item["price"] * data["quantity"], 2)
    data["approval_status"] = "owner_approved"
    return {"request": data}


def pharmacist_approval(state: PharmacyState) -> dict:
    decision = interrupt({
        "question": "Approve this demo request for recording? This is not dispensing authorization.",
        "request": state["request"],
    })
    return {"approved": str(decision).strip().lower() in ("yes", "y", "approve")}


def operations(state: PharmacyState) -> dict:
    request = state["request"]
    save_approved_request_csv(request)
    return {
        "reply": (
            f"Approved demo request saved for {request['customer_name']}: "
            f"{request['medicine_name']} x {request['quantity']}, "
            f"total Rs {request['total']:.2f}. This is not a live inventory "
            "transaction or authorization to dispense."
        )
    }


def decline(state: PharmacyState) -> dict:
    return {"reply": "The request was not approved. No demo request was saved."}


def after_approval(state: PharmacyState) -> str:
    return "operations" if state.get("approved") else "decline"


builder = StateGraph(PharmacyState)
for name, function in [
    ("receptionist", receptionist),
    ("pharmacist_approval", pharmacist_approval),
    ("operations", operations),
    ("decline", decline),
]:
    builder.add_node(name, function)

builder.add_edge(START, "receptionist")
builder.add_edge("receptionist", "pharmacist_approval")
builder.add_conditional_edges(
    "pharmacist_approval",
    after_approval,
    {"operations": "operations", "decline": "decline"},
)
builder.add_edge("operations", END)
builder.add_edge("decline", END)
graph = builder.compile(checkpointer=InMemorySaver())
