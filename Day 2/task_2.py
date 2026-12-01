# Run in Google Colab
!pip install -q openai

import json
from functools import wraps
from google.colab import userdata
from openai import OpenAI, RateLimitError, APIConnectionError

try:
    api_key = userdata.get("GROQ_API_KEY") or userdata.get("Groq")
except Exception as exc:
    raise RuntimeError("Add GROQ_API_KEY or Groq to Colab Secrets.") from exc

client = OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")
MODEL = "openai/gpt-oss-20b"

# Fictional sample data only. Replace with approved pharmacy records.
INVENTORY = {
    "MED001": {"name": "Demo Vitamin C 500 mg", "quantity": 40, "unit_price": 25.0},
    "MED002": {"name": "Demo ORS Sachet", "quantity": 25, "unit_price": 20.0},
}

SYSTEM = """You are CarePlus Pharmacy's operations assistant.
Use only facts returned by tools or explicitly supplied here. Never invent stock or prices.
Do not diagnose, prescribe, recommend medicines for symptoms, give patient-specific dosage,
or suggest prescription-drug substitutions. Refer clinical questions to a qualified pharmacist.
Never claim a sale or stock change happened unless the record operation confirms it.
Keep replies concise and polite."""

def log_call(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        print(f"[TOOL] {fn.__name__} called")
        result = fn(*args, **kwargs)
        print(f"[TOOL] {fn.__name__} completed")
        return result
    return wrapper

@log_call
def get_stock(medicine_id):
    item = INVENTORY.get(medicine_id)
    return item if item else {"error": "Medicine ID not found in demo inventory."}

@log_call
def calculate_total(medicine_id, quantity):
    item = INVENTORY.get(medicine_id)
    if not item:
        return {"error": "Medicine ID not found."}
    if quantity <= 0 or quantity > item["quantity"]:
        return {"error": "Invalid quantity or insufficient recorded stock."}
    return {"total": round(item["unit_price"] * quantity, 2)}

history = []
MAX_TURNS = 6

def ask(question):
    global history
    history.append({"role": "user", "content": question})
    messages = [{"role": "system", "content": SYSTEM}] + history[-MAX_TURNS * 2:]
    try:
        response = client.chat.completions.create(
            model=MODEL, temperature=0.2, messages=messages
        )
        answer = response.choices[0].message.content or ""
    except RateLimitError:
        answer = "The service is busy. Please try again shortly."
    except APIConnectionError:
        answer = "I cannot connect right now. Please try again later."
    history.append({"role": "assistant", "content": answer})
    return answer

print("CarePlus Pharmacy assistant. Type bye to exit.")
while True:
    question = input("You: ").strip()
    if question.lower() in {"bye", "exit", "quit"}:
        break
    if question.startswith("/stock "):
        print(json.dumps(get_stock(question.split(maxsplit=1)[1]), indent=2))
    elif question.startswith("/total "):
        _, medicine_id, qty = question.split()
        print(json.dumps(calculate_total(medicine_id, int(qty)), indent=2))
    else:
        print("Agent:", ask(question))
