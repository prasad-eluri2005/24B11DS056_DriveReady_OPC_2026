# Day 2: Stateful Multi-Turn Pharmacy Assistant Using Groq

## Objective
Create a console-based pharmacy operations assistant that remembers recent conversation context, uses structured pharmacy data, logs helper calls and handles API errors.

## Technologies
Python, OpenAI Python SDK, Groq OpenAI-compatible endpoint, JSON and `functools`.

## Main implementation
1. Initialize the OpenAI client with Groq's `https://api.groq.com/openai/v1` endpoint.
2. Load the API key from Colab Secrets.
3. Define fictional pharmacy opening hours and safe operational rules.
4. Define helper functions for deterministic stock lookup and sale arithmetic.
5. Retain a bounded conversation history.
6. Handle rate-limit and connection errors.
7. Run an interactive chat loop.

## Run
Run `task_2.py` in Google Colab. Type `bye`, `exit` or `quit` to stop.

## Boundary
The example stock dictionary is fictional. A stock lookup is not a dispensing approval. The assistant must refer prescription and clinical decisions to a pharmacist.
