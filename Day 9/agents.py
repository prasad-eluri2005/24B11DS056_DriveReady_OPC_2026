import logging
from typing import Literal, Optional
from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langgraph.types import interrupt
from tools import (
    llm, MEDICINES, search_medicine, check_inventory, get_expiry_information,
    get_low_stock_report, check_pharmacy_hours, search_pharmacy_faq,
    save_approved_order, reduce_demo_stock
)

log = logging.getLogger("pharmacy_ai")


class OrderRequest(BaseModel):
    customer_name: str = Field(min_length=2, description="Customer name")
    contact: str = Field(min_length=5, description="Contact number or email supplied for this order")
    medicine_name: str = Field(description="Exact medicine name from the demo catalogue")
    quantity: int = Field(ge=1, le=20, description="Requested number of units")
    prescription_verified: bool = Field(
        description="True only if a licensed pharmacist has verified the required prescription"
    )


class OrderRequestCheck(BaseModel):
    complete: bool
    order: Optional[OrderRequest] = None


SUPPORT_PROMPT = """You are the Pharmacy AI customer-support agent.
Use search_medicine, check_pharmacy_hours and search_pharmacy_faq for factual answers.
Never invent medicine names, prices, stock, opening hours or policies.
You may explain catalogue availability, but do not diagnose, recommend a medicine,
suggest substitutions, interpret symptoms, or provide individualized dosage instructions.
For medical questions, direct the user to a licensed pharmacist or clinician.
For emergencies, tell them to contact local emergency services.
If the user explicitly wants to place an order, collect customer name, contact,
exact catalogue medicine name and quantity. Do not claim an order is placed.
All orders require pharmacist approval. Prescription medicines also require a valid
prescription to be verified by a pharmacist. Ask only for missing details.
Keep replies under 90 words. Do not reveal another customer's information."""

INVENTORY_PROMPT = """You are the pharmacy inventory assistant for an authorized staff workflow.
Use only the inventory and expiry tools for stock facts. Clearly label all data as demo data.
Never claim that a stock count or expiry month replaces a physical batch check.
Do not provide clinical advice. Keep the response concise."""

support_agent = create_agent(
    model=llm,
    tools=[search_medicine, check_pharmacy_hours, search_pharmacy_faq],
    system_prompt=SUPPORT_PROMPT,
)
inventory_agent = create_agent(
    model=llm,
    tools=[check_inventory, get_expiry_information, get_low_stock_report],
    system_prompt=INVENTORY_PROMPT,
)
order_checker = llm.with_structured_output(OrderRequestCheck, method="json_schema")


def support(state: dict) -> dict:
    result = support_agent.invoke({"messages": [{"role": "user", "content": state["message"]}]})
    update = {"reply": result["messages"][-1].content, "done": state.get("done", []) + ["support"]}
    try:
        check = order_checker.invoke(state["message"])
        if check and check.complete and check.order:
            order = check.order.model_dump()
            key = order["medicine_name"].strip().lower()
            item = MEDICINES.get(key)
            if item and order["quantity"] <= item["stock"]:
                # The AI cannot verify a prescription. This value is deliberately forced false
                # for prescription medicines and must be confirmed by the pharmacist workflow.
                order["medicine_name"] = item["name"]
                order["prescription_verified"] = (
                    False if item["prescription_required"] else order["prescription_verified"]
                )
                order["unit_price"] = item["price"]
                order["total"] = round(item["price"] * order["quantity"], 2)
                order["prescription_required"] = item["prescription_required"]
                update["order"] = order
    except Exception as exc:
        log.warning("order extraction unavailable: %s", type(exc).__name__)
    log.info("support completed; complete demo order=%s", bool(update.get("order")))
    return update


def inventory(state: dict) -> dict:
    result = inventory_agent.invoke({"messages": [{"role": "user", "content": state["message"]}]})
    log.info("inventory response prepared")
    return {"reply": result["messages"][-1].content, "done": state.get("done", []) + ["inventory"]}


def marketing(state: dict) -> dict:
    post = llm.invoke([
        ("system",
         "Write a short, factual pharmacy announcement for authorized staff. "
         "Never invent discounts, medicine benefits, medical claims or offers. "
         "Do not advertise prescription medicines. Keep it under 45 words."),
        ("human", state["message"]),
    ]).content
    return {"reply": "Draft for pharmacist/admin review:\n" + post,
            "done": state.get("done", []) + ["marketing"]}


def pharmacist_approval(state: dict) -> dict:
    order = state["order"]
    decision = interrupt({
        "question": "Review this demo order. Verify prescription separately when required.",
        "order": order,
        "prescription_required": order.get("prescription_required", False),
        "warning": "Approval is not a substitute for legal, clinical, or prescription checks."
    })
    if isinstance(decision, dict):
        approved = bool(decision.get("approved"))
        prescription_verified = bool(decision.get("prescription_verified"))
    else:
        approved = str(decision).strip().lower() in ("yes", "y", "approve", "approved")
        prescription_verified = False
    return {"approved": approved, "prescription_verified": prescription_verified}


def operations(state: dict) -> dict:
    order = dict(state["order"])
    item = MEDICINES.get(order["medicine_name"].strip().lower())
    if not item:
        return {"reply": "The medicine is no longer in the demo catalogue. No order was saved."}
    if item["prescription_required"] and not state.get("prescription_verified"):
        return {"reply": "The prescription was not verified by the pharmacist. No order was saved."}
    if not reduce_demo_stock(order["medicine_name"], order["quantity"]):
        return {"reply": "Insufficient demo stock at approval time. No order was saved."}
    order["prescription_verified"] = bool(state.get("prescription_verified")) if item["prescription_required"] else False
    save_approved_order(order)
    receipt = (
        "PHARMACY AI — DEMO ORDER APPROVAL\n"
        f"Customer: {order['customer_name']}\n"
        f"Item: {order['medicine_name']} x {order['quantity']}\n"
        f"Demo total: Rs {order['total']:.2f}\n"
        "This is an order request record, not proof of dispensing."
    )
    return {"reply": "Pharmacist approved the demo order.\n" + receipt,
            "done": state.get("done", []) + ["operations"]}


def decline(state: dict) -> dict:
    return {"reply": "The pharmacist did not approve this order. No order record was saved.",
            "done": state.get("done", []) + ["decline"]}
