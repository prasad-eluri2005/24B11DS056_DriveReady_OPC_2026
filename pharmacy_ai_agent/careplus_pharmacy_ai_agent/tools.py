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

# Fictional demo inventory only. In a real application, retrieve current
# inventory and prices from the pharmacy database.
INVENTORY = {
    "med001": {"name": "Demo Vitamin C 500 mg", "quantity": 40, "price": 25.0},
    "med002": {"name": "Demo ORS Sachet", "quantity": 25, "price": 20.0},
}

PHARMACY_HOURS = {
    "mon": "09:00-21:00", "tue": "09:00-21:00", "wed": "09:00-21:00",
    "thu": "09:00-21:00", "fri": "09:00-21:00", "sat": "09:00-21:00",
    "sun": "10:00-18:00",
}

FAQS = {
    "payment": "Payment status must be verified from the pharmacy database or payment provider. Never assume payment succeeded from a customer's statement.",
    "prescription": "Prescription medicines require pharmacist verification and applicable legal authorization. The AI agent does not authorize dispensing.",
    "returns": "Returns and refunds must be handled according to the pharmacy's official policy and applicable law. Refer uncertain cases to the pharmacist or owner.",
    "storage": "Follow the storage instructions on the medicine label and official product information. Ask the pharmacist if storage conditions are unclear.",
    "safety": "The AI agent does not diagnose, prescribe, recommend a dose, or replace a pharmacist. Refer clinical questions to a qualified pharmacist.",
}

@tool
def lookup_medicine(medicine_name: str) -> str:
    """Look up a medicine in the fictional demo inventory by ID or exact name."""
    query = medicine_name.strip().lower()
    for medicine_id, item in INVENTORY.items():
        if query == medicine_id or query == item["name"].lower():
            return (
                f"{item['name']} (ID: {medicine_id.upper()}), "
                f"demo stock: {item['quantity']}, demo price: Rs {item['price']:.2f}."
            )
    return "Medicine not found in the demo inventory. Do not invent stock or price."

@tool
def check_pharmacy_hours(day: str) -> str:
    """Check demo pharmacy opening hours for a weekday name or abbreviation."""
    key = day.strip().lower()[:3]
    if key not in PHARMACY_HOURS:
        return "Invalid day. Please use Monday through Sunday."
    return f"{key.title()}: {PHARMACY_HOURS[key]}"

@tool
def search_pharmacy_faq(query: str) -> str:
    """Find a relevant demo pharmacy policy or FAQ using keyword matching."""
    words = set(query.lower().replace("?", " ").split())
    scored = []
    for key, answer in FAQS.items():
        score = len(words & set((key + " " + answer).lower().split()))
        if score:
            scored.append((score, answer))
    scored.sort(reverse=True)
    return "\n".join(answer for _, answer in scored[:3]) if scored else (
        "No matching FAQ found. Check official pharmacy policy records."
    )

def save_approved_request_csv(request: dict, path: str = "data/medicine_requests.csv") -> None:
    """Append an approved demo request to a local CSV file."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "customer_name", "phone", "medicine_id", "medicine_name",
        "quantity", "unit_price", "total", "approval_status",
    ]
    exists = target.exists() and target.stat().st_size > 0
    with target.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        if not exists:
            writer.writeheader()
        writer.writerow({key: request.get(key, "") for key in fields})
    log.info("approved demo pharmacy request saved")
