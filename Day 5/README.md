# Day 5: Pharmacy FAQ Agent – RAG, Memory & Testing

## Overview
Add a pharmacy FAQ knowledge base, retrieval-augmented generation (RAG), conversation memory and test cases.

## Technologies
Python, LangChain, Groq, ChromaDB, LangGraph checkpointer and Google Colab.

## FAQ knowledge base
Use approved, non-clinical information such as:
- Pharmacy opening hours and location
- Accepted payment methods
- Return/refund policy
- How to contact the pharmacist
- Prescription submission process
- Delivery areas and delivery policy, if verified
- How customers can check order status

Do not use the FAQ collection as a source for diagnosis, treatment recommendations or patient-specific dosage advice.

## Main components
1. Create FAQ documents from approved pharmacy policy text.
2. Store them in ChromaDB.
3. Expose `search_pharmacy_faq` as a tool.
4. Use thread IDs and a checkpointer for conversation context.
5. Test supported FAQ questions, missing information and clinical questions.

## Run
Run the setup, FAQ indexing, agent, memory and test cells in `task_5.py`. FAQ sample entries are placeholders and must be reviewed before real use.
