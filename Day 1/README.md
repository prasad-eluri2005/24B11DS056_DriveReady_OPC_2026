# Day 1: Constrained Pharmacy Assistant & Prompt Guard

## Overview
Build a pharmacy front-desk assistant with Groq. The assistant answers only operational questions supported by the supplied pharmacy facts. A separate prompt-guard model checks whether a user message appears to be an attempt to override the assistant's instructions.

## Pharmacy system chosen
Demo pharmacy: `CarePlus Pharmacy`.

## Sample facts
- Opening hours: Monday–Saturday, 8:00 AM–10:00 PM; Sunday, 9:00 AM–1:00 PM.
- The inventory shown in this project is a fictional demonstration dataset.
- Stock, prices, expiry dates and prescription status must be checked from the pharmacy's approved records.
- Clinical questions and prescription decisions must be referred to a qualified pharmacist.

## Technologies
Python, `langchain-groq`, `groq`, Groq LLM and Google Colab Secrets.

## What it does
1. Connects `ChatGroq` to the Groq API.
2. Uses a constrained system prompt.
3. Tests questions about hours, stock-checking workflow and pharmacy services.
4. Uses a prompt-guard model for a prompt-injection demonstration.

## Run
Install the packages, add `GROQ_API_KEY` or `Groq` to Colab Secrets, enable notebook access, and run `task_1.py` cells in order.

## Safety
The assistant must not diagnose, prescribe, recommend a medicine for symptoms, suggest prescription-drug substitutions or provide patient-specific dosage instructions. It should refer those questions to the pharmacist.
