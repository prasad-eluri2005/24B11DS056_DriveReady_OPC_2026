import logging
from typing import Literal, Optional

from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langgraph.types import interrupt

from tools import (
    llm, INVENTORY, lookup_medicine, check_pharmacy_hours,
    search_pharmacy_faq, save_approved_request_csv,
)

log = logging.getLogger("careplus")


class MedicineRequest(BaseModel):
    customer_name: str = Field(description="Customer full name", min_length=2)
    phone: str = Field(description="Customer contact number", min_length=5)
    medicine_id: Literal["med001", "med002"]
    medicine_name: str = Field(description="Exact demo inventory medicine name")
    quantity: int = Field(description="Requested quantity", gt=0)


class MedicineRequestCheck(BaseModel):
    complete: bool = Field(description="True only when all required request fields are present and valid")
    request: Optional[MedicineRequest] = None


SUPPORT_PROMPT = """You are the CarePlus AI Pharmacy Front Desk and Customer Support agent.
Use lookup_medicine, check_pharmacy_hours, and search_pharmacy_faq for pharmacy facts.
Never invent stock, prices, hours, or policies. Only the fictional demo inventory is available.
If a customer wants to make a demo request, collect customer name, phone, exact medicine ID/name,
and positive quantity. Ask only for missing details. Do not claim a request is confirmed.
Do not diagnose, prescribe, recommend a dose, or provide individualized treatment advice.
Refer clinical questions and prescription verification to a qualified pharmacist.
Do not disclose private customer information. Keep replies under 80 words."""

support_agent = create_agent(
    model=llm,
    tools=[lookup_medicine, check_pharmacy_hours, search_pharmacy_faq],
    system_prompt=SUPPORT_PROMPT,
)
checker = llm.with_structured_output(MedicineRequestCheck, method="json_schema")


def sales(state: dict) -> dict:
    result = support_agent.invoke({"messages": [{"role": "user", "content": state["message"]}]})
    update = {
        "reply": result["messages"][-1].content,
        "done": state.get("done", []) + ["sales"],
    }
    try:
        check = checker.invoke(state["message"])
        if check and check.complete and check.request:
            request = check.request.model_dump()
            medicine_id = request["medicine_id"].lower()
            item = INVENTORY[medicine_id]
            if request["medicine_name"].strip().lower() != item["name"].lower():
                raise ValueError("Medicine ID and name do not match demo inventory.")
            if request["quantity"] > item["quantity"]:
                raise ValueError("Requested quantity exceeds demo stock.")
            request.update({
                "medicine_id": medicine_id.upper(),
                "medicine_name": item["name"],
                "unit_price": item["price"],
                "total": round(item["price"] * request["quantity"], 2),
                "approval_status": "owner_approved",
            })
            update["request"] = request
    except Exception as exc:
        log.warning("structured request extraction/validation unavailable: %s", type(exc).__name__)
    log.info("support completed; structured request=%s", bool(update.get("request")))
    return update


def marketing(state: dict) -> dict:
    post = llm.invoke([
        ("system", "Write a short, responsible promotional draft for CarePlus Pharmacy. "
         "Do not invent discounts, prices, stock, medical benefits, or offers. "
         "Do not make treatment claims or promote prescription medicines. "
         "Use only facts explicitly supplied by the Owner. Keep under 45 words."),
        ("human", state["message"]),
    ]).content
    log.info("marketing draft created")
    return {
        "post": post,
        "reply": "Draft for Owner review:\n" + post,
        "done": state.get("done", []) + ["marketing"],
    }


def owner_approval(state: dict) -> dict:
    decision = interrupt({
        "question": "Approve recording this demo request? This is not dispensing authorization.",
        "request": state["request"],
    })
    approved = str(decision).strip().lower() in ("yes", "y", "approve")
    log.info("owner approval decision=%s", approved)
    return {"approved": approved}


def operations(state: dict) -> dict:
    request = state["request"]
    save_approved_request_csv(request)
    receipt = (
        f"CarePlus AI — DEMO REQUEST\n{request['customer_name']} | "
        f"{request['medicine_name']} x {request['quantity']}\n"
        f"Demo total: Rs {request['total']:.2f}"
    )
    log.info("approved demo request saved")
    return {
        "invoice": receipt,
        "reply": "Owner approved the demo request.\n" + receipt +
                 "\nThis CSV is not live inventory or dispensing authorization.",
        "done": state.get("done", []) + ["operations"],
    }


def decline(state: dict) -> dict:
    log.info("demo request declined")
    return {"reply": "The Owner did not approve this request. No demo request was saved."}
