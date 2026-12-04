import csv
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.tools import tool
from langchain_groq import ChatGroq

load_dotenv()
log = logging.getLogger("careplus")
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
llm = ChatGroq(model=MODEL, temperature=0.2, max_retries=2)

# Fictional demonstration data only. Production inventory must come from
# the pharmacy database and be checked at transaction time.
INVENTORY = {
    "med001": {"name": "Demo Vitamin C 500 mg", "quantity": 40, "price": 25.0, "category": "demo"},
    "med002": {"name": "Demo ORS Sachet", "quantity": 25, "price": 20.0, "category": "demo"},
}

PHARMACY_HOURS = {
    "mon": "09:00-21:00", "tue": "09:00-21:00", "wed": "09:00-21:00",
    "thu": "09:00-21:00", "fri": "09:00-21:00", "sat": "09:00-21:00",
    "sun": "10:00-18:00",
}

FAQS = {
    "prescription": "Prescription medicines require pharmacist verification and applicable legal authorization. The AI agent cannot approve dispensing.",
    "payment": "Payment status must be verified from the pharmacy database or payment provider. Never assume payment succeeded from a customer's statement.",
    "returns": "Returns and refunds must follow the pharmacy's official policy and applicable law. Refer uncertain cases to the pharmacist or owner.",
    "storage": "Follow the medicine label and official product information for storage. Ask a pharmacist if instructions are unclear.",
    "safety": "The agent does not diagnose, prescribe, recommend dosage, or replace a qualified pharmacist. Refer clinical questions to a pharmacist.",
}

@tool
def lookup_medicine(medicine_name: str) -> str:
    """Look up exact medicine name or ID in the fictional demo inventory."""
    query = medicine_name.strip().lower()
    for medicine_id, item in INVENTORY.items():
        if query in (medicine_id, item["name"].lower()):
            return (
                f"{item['name']} (ID: {medicine_id.upper()}), demo stock: "
                f"{item['quantity']}, demo price: Rs {item['price']:.2f}."
            )
    return "Medicine not found in demo inventory. Do not invent stock or price."

@tool
def check_pharmacy_hours(day: str) -> str:
    """Check demonstration pharmacy opening hours for a weekday."""
    key = day.strip().lower()[:3]
    if key not in PHARMACY_HOURS:
        return "Invalid day. Please use Monday through Sunday."
    return f"{key.title()}: {PHARMACY_HOURS[key]}"

@tool
def search_pharmacy_faq(query: str) -> str:
    """Search demo pharmacy policies using keyword matching."""
    words = set(query.lower().replace("?", " ").split())
    scored = []
    for key, answer in FAQS.items():
        score = len(words & set((key + " " + answer).lower().split()))
        if score:
            scored.append((score, answer))
    scored.sort(reverse=True)
    return "\n".join(answer for _, answer in scored[:3]) if scored else (
        "No matching FAQ found. Check the official pharmacy policy records."
    )

def save_approved_request_csv(request: dict, path: str = "data/medicine_requests.csv") -> None:
    """Append an approved demo request to local CSV storage."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fields = ["customer_name", "phone", "medicine_id", "medicine_name",
              "quantity", "unit_price", "total", "approval_status"]
    exists = target.exists() and target.stat().st_size > 0
    with target.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        if not exists:
            writer.writeheader()
        writer.writerow({key: request.get(key, "") for key in fields})
    log.info("approved demo request saved")
