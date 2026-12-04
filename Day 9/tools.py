import csv
import logging
import os
from pathlib import Path
from dotenv import load_dotenv
from langchain.tools import tool
from langchain_groq import ChatGroq

load_dotenv()
log = logging.getLogger("pharmacy_ai")

MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
llm = ChatGroq(model=MODEL, temperature=0.2, max_retries=2)

# DEMO DATA ONLY. Replace this dictionary with a properly secured pharmacy database
# and a validated service layer before using the application in a real pharmacy.
MEDICINES = {
    "paracetamol 500mg": {
        "name": "Paracetamol 500mg",
        "category": "OTC demo item",
        "price": 20.0,
        "stock": 120,
        "expiry": "2027-08",
        "prescription_required": False,
        "description": "Demo catalogue entry. Ask a pharmacist for suitability and usage advice."
    },
    "cetirizine 10mg": {
        "name": "Cetirizine 10mg",
        "category": "OTC demo item",
        "price": 35.0,
        "stock": 65,
        "expiry": "2027-05",
        "prescription_required": False,
        "description": "Demo catalogue entry. Ask a pharmacist for suitability and usage advice."
    },
    "amoxicillin 500mg": {
        "name": "Amoxicillin 500mg",
        "category": "Prescription medicine",
        "price": 85.0,
        "stock": 30,
        "expiry": "2027-03",
        "prescription_required": True,
        "description": "Prescription medicine. Dispensing requires valid prescription verification by a pharmacist."
    },
    "metformin 500mg": {
        "name": "Metformin 500mg",
        "category": "Prescription medicine",
        "price": 55.0,
        "stock": 42,
        "expiry": "2027-01",
        "prescription_required": True,
        "description": "Prescription medicine. Dispensing requires valid prescription verification by a pharmacist."
    },
    "oral rehydration salts": {
        "name": "Oral Rehydration Salts",
        "category": "OTC demo item",
        "price": 25.0,
        "stock": 90,
        "expiry": "2027-11",
        "prescription_required": False,
        "description": "Demo catalogue entry. Ask a pharmacist for suitability and usage advice."
    },
}

PHARMACY_HOURS = {
    "mon": "09:00-21:00", "tue": "09:00-21:00", "wed": "09:00-21:00",
    "thu": "09:00-21:00", "fri": "09:00-21:00", "sat": "09:00-21:00",
    "sun": "10:00-18:00",
}

FAQS = {
    "prescription": "Prescription medicines require a valid prescription and pharmacist verification before dispensing.",
    "returns": "Returns and exchanges must be reviewed by pharmacy staff and follow applicable law and store policy. Do not promise a refund.",
    "storage": "Follow the storage instructions on the product label and package insert. Ask a pharmacist if storage conditions are uncertain.",
    "expiry": "Do not use expired medicines. Contact pharmacy staff for safe disposal guidance.",
    "emergency": "For a medical emergency, contact local emergency services immediately. The chatbot is not an emergency service.",
    "privacy": "Share only the minimum information needed for an order request. Do not send diagnoses, medical records, or unnecessary personal details in chat.",
    "advice": "The AI assistant cannot diagnose, recommend treatment, or provide individualized dosage instructions. Please consult a licensed pharmacist or clinician.",
}

LOW_STOCK_THRESHOLD = int(os.getenv("LOW_STOCK_THRESHOLD", "10"))
DATA_DIR = Path(os.getenv("PHARMACY_DATA_DIR", "data"))
ORDERS_FILE = DATA_DIR / "orders.csv"


@tool
def search_medicine(medicine_name: str) -> str:
    """Find a medicine in the demo catalogue and return its listed price and availability."""
    key = medicine_name.strip().lower()
    item = MEDICINES.get(key)
    if not item:
        matches = [v for k, v in MEDICINES.items() if key in k or k in key]
        if not matches:
            return "Medicine not found in the demo catalogue. Contact pharmacy staff to verify availability."
        item = matches[0]
    status = "In stock" if item["stock"] > 0 else "Out of stock"
    prescription = "Prescription required" if item["prescription_required"] else "No prescription flag in this demo catalogue"
    return (
        f"{item['name']}: Rs {item['price']:.2f}; {status} ({item['stock']} units); "
        f"{prescription}. {item['description']}"
    )


@tool
def check_inventory(medicine_name: str = "") -> str:
    """Check demo inventory for one medicine, or list all catalogue stock levels."""
    if medicine_name.strip():
        key = medicine_name.strip().lower()
        item = MEDICINES.get(key)
        if not item:
            return "Medicine not found in the demo catalogue."
        return f"{item['name']}: {item['stock']} units in demo stock."
    return "\n".join(f"{v['name']}: {v['stock']} units" for v in MEDICINES.values())


@tool
def get_expiry_information(medicine_name: str = "") -> str:
    """Read demo expiry month information; pharmacy staff must verify physical batches."""
    if medicine_name.strip():
        item = MEDICINES.get(medicine_name.strip().lower())
        return f"{item['name']} demo expiry: {item['expiry']}." if item else "Medicine not found."
    return "\n".join(f"{v['name']}: demo expiry {v['expiry']}" for v in MEDICINES.values())


@tool
def get_low_stock_report() -> str:
    """List demo catalogue items at or below the configured low-stock threshold."""
    low = [v for v in MEDICINES.values() if v["stock"] <= LOW_STOCK_THRESHOLD]
    if not low:
        return f"No catalogue items are at or below the {LOW_STOCK_THRESHOLD}-unit threshold."
    return "\n".join(f"{v['name']}: {v['stock']} units" for v in low)


@tool
def check_pharmacy_hours(day: str) -> str:
    """Check pharmacy opening hours for a weekday name or three-letter abbreviation."""
    key = day.strip().lower()[:3]
    if key not in PHARMACY_HOURS:
        return "Invalid day. Please use Monday through Sunday."
    return f"{key.title()}: {PHARMACY_HOURS[key]}"


@tool
def search_pharmacy_faq(query: str) -> str:
    """Find a relevant pharmacy policy FAQ using keyword matching."""
    words = set(query.lower().replace("?", " ").replace(".", " ").split())
    scored = []
    for key, answer in FAQS.items():
        score = len(words & set((key + " " + answer).lower().split()))
        if score:
            scored.append((score, answer))
    scored.sort(reverse=True)
    return "\n".join(answer for _, answer in scored[:3]) if scored else (
        "No matching FAQ found. Please contact pharmacy staff."
    )


def save_approved_order(order: dict, path: Path = ORDERS_FILE) -> None:
    """Append a pharmacist-approved demo order. This is not a production dispensing record."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["customer_name", "contact", "medicine_name", "quantity", "total", "prescription_verified"]
    exists = path.exists() and path.stat().st_size > 0
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if not exists:
            writer.writeheader()
        writer.writerow({key: order.get(key, "") for key in fields})
    log.info("pharmacist-approved demo order saved")


def reduce_demo_stock(medicine_name: str, quantity: int) -> bool:
    """Update in-memory demo stock after approval; production stock must use a DB transaction."""
    key = medicine_name.strip().lower()
    item = MEDICINES.get(key)
    if not item or quantity < 1 or item["stock"] < quantity:
        return False
    item["stock"] -= quantity
    return True
