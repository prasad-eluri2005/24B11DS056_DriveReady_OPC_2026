# Task 7: Human-in-the-Loop Approval Graph & Local VS Code Setup in LangGraph

## 1. Project Overview & Business Domain

- **Objective:** Build a four-node LangGraph (`StateGraph`) workflow with `InMemorySaver` checkpointing, Pydantic structured extraction, and a human-in-the-loop (`interrupt()`) pharmacist/owner approval gate before recording a pharmacy request.
- **Selected Domain:** **CarePlus AI — Your Intelligent Pharmacy Management Assistant.** The workflow extracts a customer medicine request, validates the medicine and quantity against a fictional demo inventory, pauses for pharmacist/owner approval (`yes` / `no`), and records approved demo requests in `data/medicine_requests.csv`.
- **Execution Environment:** Visual Studio Code, Python 3.12, `.venv` virtual environment, local terminal CLI.
- **Important:** This is a standalone learning exercise. The CSV is a demo store and does not write to a live pharmacy database. It does not diagnose, prescribe, or authorize dispensing. Prescription medicines require appropriate pharmacist verification and legal authorization.

## 2. Graph Architecture & Approval Flow

```text
                    __start__
                        |
                        v
                   receptionist
             (extract + validate request)
                        |
                        v
                pharmacist_approval
                      interrupt
                    /          \\
               approved        declined
                  v                 v
             operations          decline
           (save demo CSV)    (no write)
                  \\                /
                        __end__
```

## 3. Tech Stack & Configuration

| Component | Library / Service | Details |
|---|---|---|
| Graph Orchestration | `langgraph` (`StateGraph`, `START`, `END`) | Four-node typed workflow with conditional routing and `Command(resume=...)`. |
| Checkpointing | `InMemorySaver` | Keeps the interrupted request available for pharmacist/owner decision during the session. |
| Structured Extraction | `pydantic` + `llm.with_structured_output(MedicineRequest)` | Validates customer name, phone, medicine ID/name, and positive quantity. |
| LLM & Environment | `langchain-groq`, `python-dotenv` | Reads `GROQ_API_KEY` and `GROQ_MODEL` from `.env`. |
| Demo Inventory | Python dictionary | Holds fictional medicine IDs, names, quantities, and prices. |
| Demo Storage | Python `csv`, `pathlib` | Appends only approved demo requests to `data/medicine_requests.csv`. |

## 4. State Schema, Role Split & Approval Nodes

- **`receptionist`:** Extracts the request, verifies medicine ID/name against the demo inventory, checks requested quantity, and calculates the amount using the inventory price. It does not save data.
- **`pharmacist_approval`:** Pauses using `interrupt()` and accepts `yes`, `y`, or `approve` decisions.
- **`operations`:** Writes the request to CSV only after approval has resumed.
- **`decline`:** Returns a rejection message and leaves the CSV unchanged.
- **`MedicineRequest`:** Requires customer name, phone, one of two demo medicine IDs, exact medicine name, and a positive quantity.

The demo inventory in `tools.py` contains:
- MED001 — Demo Vitamin C 500 mg; quantity 40; demo price Rs 25.00.
- MED002 — Demo ORS Sachet; quantity 25; demo price Rs 20.00.

These are fictional sample records, not real stock or medical advice.

## 5. Approval Flow & Validation Tests

| Input / Action | Pharmacist/Owner Decision | Expected Flow / Outcome |
|---|---|---|
| Valid MED001 request, quantity 2 | yes | `receptionist -> pharmacist_approval -> operations`; one demo CSV row. |
| Valid request | no | `receptionist -> pharmacist_approval -> decline`; no CSV write. |
| Unknown medicine ID | Not reached | Structured validation rejects the request; no CSV write. |
| Medicine ID/name mismatch | Not reached | Inventory validation rejects the request; no CSV write. |
| Quantity is zero or negative | Not reached | Pydantic validation fails; no CSV write. |
| Quantity exceeds demo stock | Not reached | Inventory validation rejects the request; no CSV write. |

## 6. Hands-On Work & Observations

1. The extraction node and persistence node are separate so unapproved requests cannot be saved.
2. The approval node uses `interrupt()` and resumes with `Command(resume=...)`.
3. The CSV write is deliberately placed after the approval interrupt, inside `operations`.
4. LangGraph may replay an interrupted node when resumed, so side effects must not happen before the interrupt.
5. `InMemorySaver` is temporary and does not persist checkpoints after the process exits.
6. The inventory and CSV are demo-only. In a full application, retrieve inventory and transaction records from the database and enforce role permissions in backend services.
7. The agent must not invent stock or prices. Clinical questions and prescription verification must be referred to a qualified pharmacist.

## 7. How to Run

1. Open this project folder in VS Code.
2. Create and activate the environment:
   ```powershell
   py -3.12 -m venv .venv
   .venv\\Scripts\\Activate.ps1
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Create `.env`:
   ```text
   GROQ_API_KEY=your_groq_api_key
   GROQ_MODEL=openai/gpt-oss-120b
   ```
5. Run:
   ```powershell
   python app.py
   ```
6. Test both `yes` and `no` decisions. Approved demo requests are appended to `data/medicine_requests.csv`.

## 8. Expected Learning Outcomes

- Build a four-node LangGraph workflow.
- Use Pydantic structured extraction and validation.
- Implement human-in-the-loop approval with `interrupt()`.
- Resume a paused graph using `Command(resume=...)`.
- Use `InMemorySaver` checkpointing.
- Separate extraction, approval, and persistence.
- Validate demo inventory and save approved requests to CSV.

**Final objective:** Demonstrate a CarePlus AI pharmacy workflow that extracts and validates a customer request, waits for pharmacist/owner approval, and records only approved demo requests locally. This is not a production pharmacy or dispensing system.
