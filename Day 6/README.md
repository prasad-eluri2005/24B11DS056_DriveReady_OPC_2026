# Day 6: Pharmacy Management Agent – Intent Classification & LangGraph Workflow

## Overview
Organize the pharmacy assistant as a LangGraph workflow. It classifies the incoming message and routes it to an inventory handler, FAQ handler, sales handler or safe fallback.

## Technologies
Python, LangChain, LangGraph, Groq, Pydantic, ChromaDB and Google Sheets.

## Intent categories
- `inventory`: stock lookup, low-stock list and expiry-date checks.
- `faq`: opening hours, store policy, payment and service information.
- `sales`: requests to calculate or record a sale; recording requires validated details and pharmacist approval.
- `clinical`: symptoms, diagnosis, treatment, dosage, medicine selection or substitution; route to pharmacist-safe response.
- `other`: greetings and unsupported/general messages.

## Workflow
1. Receive user input.
2. Classify intent using structured output.
3. Route to the matching node.
4. Inventory handler uses verified Google Sheets data.
5. FAQ handler retrieves approved policy content.
6. Sales handler uses validated sale tools and requires pharmacist approval.
7. Clinical handler does not answer clinically; it directs the user to a qualified pharmacist.
8. Return the response.

## Notes
The demo graph illustrates routing. Before real deployment, add authentication, role-based access, audit logs, pharmacist approval UI, secure secrets handling, backups and applicable legal/regulatory review.
