# Day 4: Tool-Using Pharmacy Agent, Pydantic Validation & Google Sheets

## Objective
Upgrade the assistant into a tool-using agent with typed tools, Pydantic validation and Google Sheets persistence.

## Technologies
LangChain, LangChain-Groq, Groq, Pydantic, `gspread`, Google Colab OAuth and Google Sheets.

## Google Sheet
Create a spreadsheet named `Pharmacy Operations` with an `Inventory` tab and a `Sales` tab. The script can create the spreadsheet and tabs on first run. If it already exists, open it by name.

### Inventory columns
`medicine_id, medicine_name, quantity, reorder_level, expiry_date, unit_price, prescription_required`

### Sales columns
`sale_id, date, medicine_id, medicine_name, quantity, unit_price, total, recorded_by, pharmacist_approval`

## Tools
- `lookup_inventory`: look up a medicine by ID in the Inventory sheet.
- `check_low_stock`: identify items at or below their reorder level.
- `calculate_sale_total`: deterministic arithmetic using a verified unit price.
- `record_sale`: append a sale only after details and pharmacist approval are explicitly confirmed.

## Validation and safety
Pydantic validates sale fields and positive quantities. This demo does not decrement inventory automatically unless a separately reviewed stock-update process is implemented. The agent must not treat a customer chat as pharmacist approval.

## Run
Add the Groq secret, complete Google OAuth, create/open the spreadsheet, then run the remaining cells. On subsequent runs, open the existing spreadsheet rather than creating duplicates.
