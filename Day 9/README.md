# Pharmacy Management AI Agent — Multi-Agent Telegram Demo

## 1. Project Overview

- **Objective:** Build a multi-agent pharmacy assistant using LangChain, LangGraph, Groq and Telegram.
- **Agents:** Customer support, inventory, announcement drafting, pharmacist approval and order operations.
- **Demo functions:** Medicine catalogue search, demo stock lookup, low-stock report, expiry-month lookup, pharmacy hours, policy FAQs and order-request review.
- **Important:** This repository is an educational demo. It is not a production pharmacy system, dispensing platform, electronic prescription service, or medical advice service.

The assistant must not diagnose, recommend treatment, choose medicines, interpret prescriptions, or provide individualized dosage instructions. A licensed pharmacist must handle clinical questions and verify prescriptions.

## 2. Multi-Agent Workflow

```text
Customer / Staff / Pharmacist on Telegram
                  |
                  v
                bot.py
                  |
                  v
          LangGraph Supervisor
             /      |       \
            /       |        \
       Support   Inventory   Marketing
          |
    Complete order request
          |
          v
   Pharmacist approval interrupt
          |
       Approve / Decline
          |
      Operations / Decline
          |
    Demo CSV record after approval
```

Staff-only inventory access and pharmacist/admin-only announcement drafting are based on configured Telegram IDs. A user cannot gain privileges by typing a role name into chat.

## 3. Repository Structure

```text
pharmacy_management_ai_agent/
├── tools.py             # Groq model, catalogue, inventory, FAQ and CSV tools
├── agents.py            # Specialist agents and pharmacist approval workflow
├── team.py              # LangGraph supervisor and checkpointed graph
├── bot.py               # Telegram commands, messages and approval callbacks
├── requirements.txt
├── README.md
├── .env.example
└── data/                # Created automatically for approved demo orders
```

## 4. Configuration

Use Python 3.11 or 3.12. Create a `.env` file in the project directory based on `.env.example`.

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
PHARMACIST_CHAT_ID=your_numeric_telegram_chat_id
STAFF_CHAT_IDS=staff_chat_id_1,staff_chat_id_2
LOW_STOCK_THRESHOLD=10
PHARMACY_DATA_DIR=data
```

- `PHARMACIST_CHAT_ID` identifies the Telegram account allowed to approve demo order requests.
- `STAFF_CHAT_IDS` is a comma-separated allowlist for inventory access.
- Keep `.env` private. Never commit API keys or bot tokens.
- Use `/myid` in Telegram to obtain the chat ID for configuration.

## 5. Installation and Run

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python bot.py
```

### macOS / Linux

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python bot.py
```

In Telegram, open your bot and send `/start`.

## 6. Telegram Commands

| Command | Purpose |
|---|---|
| `/start` | Show assistant introduction and safety limitations |
| `/menu` | Show demo medicine catalogue, prices and sample stock |
| `/myid` | Show the current Telegram chat ID |

Example questions:
- "Is Paracetamol 500mg listed in the demo catalogue?"
- "What are the pharmacy opening hours on Sunday?"
- "What is the return policy?"
- Staff: "Show the low-stock report."
- Staff: "Show the demo expiry information."

An order request should include customer name, contact, exact catalogue medicine name and quantity. A complete request is sent to the configured pharmacist for review. For prescription items, the pharmacist must use the explicit Verify Rx + Approve action after independently checking a valid prescription.

## 7. Verification Checklist

| Test | Expected outcome |
|---|---|
| `/start`, `/menu`, `/myid` | Welcome, demo catalogue and chat ID are returned |
| Search known catalogue item | Demo price and stock are returned |
| Search unknown medicine | Assistant says it is not in the demo catalogue |
| Ask about diagnosis or treatment | User is directed to a licensed professional |
| Ask for individualized dosage | Assistant does not provide dosage instructions |
| Customer asks for inventory report | Access is restricted |
| Configured staff asks for low-stock report | Demo low-stock data is returned |
| Complete order request | Pharmacist receives review buttons |
| Pharmacist declines | No order record is saved |
| Pharmacist approves OTC demo order | Demo order is saved and demo stock is reduced |
| Prescription medicine request | Only the explicit pharmacist Verify Rx + Approve action marks the demo prescription check as verified |
| Missing pharmacist ID | Order is not saved |
| Invalid/missing Telegram token | Bot stops with a clear configuration error |

## 8. Important Demo Limitations

- Medicine names, prices, stock and expiry dates are fictional sample data.
- Inventory is stored in an in-memory Python dictionary; it resets when the bot restarts.
- Approved order requests are appended to `data/orders.csv`.
- The graph uses an in-memory checkpointer and the bot uses an in-memory pending-request map. These are not durable production workflows.
- The demo records the pharmacist's explicit verification button choice, but this is not a legally compliant prescription-verification service. A production workflow needs a separate authenticated prescription-verification step.
- This project does not process payments, generate legally valid invoices, dispense medicines, or connect to a real pharmacy database.

## 9. Production Readiness Requirements

Before real-world use, replace demo components with:
1. A secured relational database and transactional inventory service.
2. Authentication, authorization and audit logs for every staff action.
3. Durable LangGraph checkpoint storage and persistent approval requests.
4. A compliant prescription intake and pharmacist verification workflow.
5. Batch-level stock and expiry tracking, including quarantine/recall handling.
6. Applicable privacy, pharmacy, data-protection and electronic-record compliance controls.
7. Tested backups, monitoring, rate limits, input validation and secure secret management.

Do not use the demo CSV or in-memory stock as the source of truth for a real pharmacy.
