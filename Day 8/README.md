# Task 8: Multi-Agent Supervisor Team & Human-in-the-Loop Approval in VS Code

## 1. Project Overview & Business Domain

- **Objective:** Build a LangGraph supervisor team with specialist `sales` (pharmacy support) and `marketing` workers, an Owner approval interrupt, an `operations` worker, an `InMemorySaver` checkpointer, and file + console logging.
- **Selected Domain:** **CarePlus AI — Your Intelligent Pharmacy Management Assistant.** The support worker answers demo inventory, pharmacy-hours, and policy questions and collects demo requests. The marketing worker drafts Owner-requested promotions. Operations saves only Owner-approved demo requests to `data/medicine_requests.csv`.
- **Execution Environment:** VS Code, Python 3.12, `.venv`, local CLI.
- **Important:** CSV and inventory are fictional demonstration data, not a live pharmacy database. The `Owner:` CLI prefix is a local demo shortcut and must never replace authenticated backend role verification. The agent does not diagnose, prescribe, recommend dosage, or authorize dispensing.

## 2. Graph Architecture & Team Flow

```text
                 __start__
                     |
                     v
                 supervisor <----------------------------+
              /      |       \                           |
          sales   marketing  owner_approval                |
            |        |          /      \                  |
            |        |       yes        no                 |
            |        |        v          v                 |
            |        |   operations   decline               |
            |        |        |          |                  |
            +--------+--------+----------+------------------+
                     |
                   FINISH
                     v
                   __end__
```

## 3. Tech Stack & Configuration

| Component | Library / Service | Details |
|---|---|---|
| Graph Orchestration | `langgraph` | Supervisor-routed cyclic team graph with conditional edges and checkpointing. |
| Specialist Agents | `langchain.agents.create_agent`, `@tool` | Support agent uses medicine lookup, hours, and FAQ tools; marketing drafts posts. |
| Structured Outputs | `pydantic` | `MedicineRequest`, `MedicineRequestCheck`, and supervisor `Decision` schemas. |
| Demo Knowledge / Storage | Python dictionaries and CSV | Fictional inventory, policy references, and approved demo requests. |
| LLM & Logging | `langchain-groq`, `python-dotenv`, `logging` | Groq model from `.env`; routing log in `careplus.log`. |

## 4. Role Cards & Supervisor Routing

- **sales/support:** Answers inventory and hours FAQs, searches demo policies, and gathers complete demo request fields. It never saves records or reveals private customer data.
- **marketing:** Drafts short, responsible promotional copy. The CLI labels `Owner:` messages as Owner for demonstration only; production must use authenticated identity claims.
- **operations:** Runs only after explicit approval and saves one demo CSV row.
- **supervisor:** Uses deterministic completion guards before asking the LLM to route. A completed worker is not repeatedly invoked.
- **owner_approval:** Pauses with `interrupt()`; only explicit yes/approve resumes to operations.
- **Clinical safety:** Diagnosis, prescribing, dosage advice, and prescription verification must be referred to a qualified pharmacist.

## 5. Multi-Agent Sign-Off Tests

| Test Prompt | Expected Flow / Result |
|---|---|
| `What are your Sunday hours?` | `supervisor -> sales -> FINISH`; demo hours response, no approval. |
| `What is the stock and price of MED001?` | `supervisor -> sales -> FINISH`; values from demo inventory only. |
| Complete valid demo request | `supervisor -> sales -> owner_approval`; yes saves one demo CSV row. |
| Same request, Owner says no | `owner_approval -> decline`; CSV remains unchanged. |
| `Owner: write a general pharmacy awareness post` | `supervisor -> marketing -> FINISH`; draft only, no database write. |
| Non-owner asks for marketing | Must not route to marketing; production must enforce role in backend. |
| Clinical or prescription question | Support agent refers the user to a qualified pharmacist; no dispensing authorization. |

## 6. Debugging & Break-It-on-Purpose Notes

1. Supervisor guards stop repeated worker execution and reduce LangGraph recursion loops.
2. `sales()` returns an update dictionary even when structured extraction or validation fails.
3. Tool/LLM errors are not reported as successful requests. The CLI logs technical details without printing secrets.
4. Never use a user-supplied `Owner:` string as authentication in a deployed application.
5. `InMemorySaver` checkpoints are temporary and are lost when the process exits.
6. Check stock and price against the database at transaction time in a production system; the local dictionary is only sample data.
7. A human approval in this exercise records a demo request only. It is not authorization to dispense medicine.

## 7. Project Structure & How to Run

```text
Day 8/
├── tools.py       # Groq model, demo inventory, hours, FAQ tools, CSV persistence
├── agents.py      # Support, marketing, approval, operations, and decline workers
├── team.py        # TeamState, supervisor, routing, and checkpointer
├── app.py         # CLI runner and careplus.log logging
├── requirements.txt
└── README.md
```

1. Create and activate Python 3.12 virtual environment:
   ```powershell
   py -3.12 -m venv .venv
   .venv\\Scripts\\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Create `.env`:
   ```text
   GROQ_API_KEY=your_groq_api_key
   GROQ_MODEL=openai/gpt-oss-120b
   ```
4. Run:
   ```powershell
   python app.py
   ```
5. Test FAQs, demo inventory lookup, valid requests, yes/no approval, and Owner marketing prompts.

## 8. Expected Learning Outcomes

- Build a supervisor-routed multi-agent LangGraph.
- Use specialist agents and tools for pharmacy support.
- Use Pydantic structured extraction and validation.
- Implement `interrupt()` and resume with `Command(resume=...)`.
- Use `InMemorySaver` checkpointing and conditional routing.
- Separate support, approval, and persistence responsibilities.
- Add logging and guard against repeated worker execution.

**Final objective:** Demonstrate a CarePlus AI pharmacy assistant team that answers grounded demo FAQs, gathers valid demo requests, routes Owner-only marketing drafts, and records only approved demo requests locally. This is not a production pharmacy or dispensing system.
