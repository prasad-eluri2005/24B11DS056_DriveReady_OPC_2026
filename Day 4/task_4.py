# Run in Google Colab
!pip install -q langchain langchain-groq gspread pydantic

import os
import uuid
from datetime import date
from typing import Literal
import gspread
from google.colab import userdata, auth
from google.auth import default
from langchain_groq import ChatGroq
from langchain.tools import tool
from langchain.agents import create_agent
from pydantic import BaseModel, Field

api_key = userdata.get("GROQ_API_KEY") or userdata.get("Groq")
os.environ["GROQ_API_KEY"] = api_key
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.1, max_retries=3)

auth.authenticate_user()
creds, _ = default()
gc = gspread.authorize(creds)

# First run: create. Later runs: open the existing spreadsheet.
try:
    sh = gc.open("Pharmacy Operations")
except gspread.SpreadsheetNotFound:
    sh = gc.create("Pharmacy Operations")

def get_or_create_tab(name, headers):
    try:
        ws = sh.worksheet(name)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=name, rows=500, cols=len(headers) + 2)
    if not ws.get_all_values():
        ws.append_row(headers)
    return ws

inventory_ws = get_or_create_tab(
    "Inventory",
    ["medicine_id", "medicine_name", "quantity", "reorder_level",
     "expiry_date", "unit_price", "prescription_required"]
)
sales_ws = get_or_create_tab(
    "Sales",
    ["sale_id", "date", "medicine_id", "medicine_name", "quantity",
     "unit_price", "total", "recorded_by", "pharmacist_approval"]
)
print("Spreadsheet:", sh.url)

class SaleRequest(BaseModel):
    medicine_id: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    recorded_by: str = Field(min_length=1)
    pharmacist_approval: Literal["yes", "no"]

@tool
def lookup_inventory(medicine_id: str) -> str:
    """Look up current inventory details by exact medicine ID in Google Sheets."""
    rows = inventory_ws.get_all_records()
    for row in rows:
        if str(row.get("medicine_id", "")).strip() == medicine_id:
            return str(row)
    return "Medicine ID was not found in the inventory sheet."

@tool
def check_low_stock() -> str:
    """List inventory items whose quantity is at or below the reorder level."""
    rows = inventory_ws.get_all_records()
    low = []
    for row in rows:
        try:
            if int(row["quantity"]) <= int(row["reorder_level"]):
                low.append(row)
        except (ValueError, KeyError, TypeError):
            continue
    return str(low if low else "No low-stock items found.")

@tool
def calculate_sale_total(medicine_id: str, quantity: int) -> str:
    """Calculate a sale total from the verified sheet price; does not record a sale."""
    if quantity <= 0:
        return "Quantity must be positive."
    rows = inventory_ws.get_all_records()
    for row in rows:
        if str(row.get("medicine_id", "")).strip() == medicine_id:
            if quantity > int(row["quantity"]):
                return "Insufficient recorded stock."
            return str(round(float(row["unit_price"]) * quantity, 2))
    return "Medicine ID was not found."

@tool
def record_sale(medicine_id: str, quantity: int, recorded_by: str,
                pharmacist_approval: str) -> str:
    """Record a sale only when explicit pharmacist approval is 'yes'."""
    request = SaleRequest(
        medicine_id=medicine_id,
        quantity=quantity,
        recorded_by=recorded_by,
        pharmacist_approval=pharmacist_approval.lower()
    )
    rows = inventory_ws.get_all_records()
    for row in rows:
        if str(row.get("medicine_id", "")).strip() == request.medicine_id:
            available = int(row["quantity"])
            if request.quantity > available:
                return "Sale not recorded: insufficient recorded stock."
            if request.pharmacist_approval != "yes":
                return "Sale not recorded: pharmacist approval is required."
            unit_price = float(row["unit_price"])
            total = round(unit_price * request.quantity, 2)
            sales_ws.append_row([
                str(uuid.uuid4())[:8], str(date.today()), request.medicine_id,
                row["medicine_name"], request.quantity, unit_price, total,
                request.recorded_by, "yes"
            ])
            return f"Sale row recorded. Total: {total}. Review inventory separately."
    return "Sale not recorded: medicine ID not found."

SYSTEM = """You are the CarePlus Pharmacy operations agent.
Use tools for live inventory and arithmetic. Never invent stock, prices or expiry details.
Never diagnose, prescribe, recommend medicines for symptoms or suggest substitutions.
Refer clinical and prescription decisions to the pharmacist.
Do not record a sale without explicit pharmacist approval and required details.
A recorded sale does not itself mean inventory has been updated."""

agent = create_agent(
    model=llm,
    tools=[lookup_inventory, check_low_stock, calculate_sale_total, record_sale],
    system_prompt=SYSTEM
)

result = agent.invoke({"messages": [{"role": "user",
    "content": "Check which products are low in stock."}]})
print(result["messages"][-1].content)
