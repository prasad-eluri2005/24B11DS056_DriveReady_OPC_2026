# Day 3: LangChain Assistant, Evaluation Suite & Agent Preview

## Objective
Build a conversational LangChain chain with memory, evaluate it against a small CSV-style test set, experiment with prompt settings and preview an agent.

## Technologies
Python, LangChain, `langchain-groq`, Groq, CSV and Google Colab.

## Main components
1. `ChatPromptTemplate`, `MessagesPlaceholder` and `StrOutputParser`.
2. `ChatGroq` using a Groq model.
3. An `ask()` function that retains recent messages.
4. A simple keyword-based evaluation suite for supported operational facts and safety boundaries.
5. A `create_agent` preview with no tools yet.

## Architecture classification
- Arithmetic such as quantity × unit price: plain Python.
- A general policy question: one LLM call, grounded in approved facts.
- Checking stock, recording a sale or updating inventory: an agent workflow only when connected to validated tools and records.

## Run
Add the Groq secret to Colab, then run `task_3.py`. The sample tests are illustrative; LLM wording can vary.
