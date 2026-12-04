import logging
import uuid

from langgraph.types import Command
from langgraph.errors import GraphRecursionError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("careplus.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

from team import graph

print("CarePlus AI Day 8 — pharmacy support, demo requests, or 'Owner:' marketing prompt; type 'quit' to exit.")
while True:
    message = input("\n> ").strip()
    if message.lower() == "quit":
        break

    # Local demonstration shortcut only. This is not authentication.
    caller_role = "owner" if message.lower().startswith("owner:") else "customer"
    if caller_role == "owner":
        message = message.split(":", 1)[1].strip()

    config = {
        "configurable": {"thread_id": str(uuid.uuid4())},
        "recursion_limit": 12,
    }
    try:
        result = graph.invoke(
            {"message": message, "done": [], "caller_role": caller_role},
            config,
        )
        if "__interrupt__" in result:
            request = result["__interrupt__"][0].value["request"]
            print(
                f"OWNER APPROVAL: {request['customer_name']} | "
                f"{request['medicine_name']} x {request['quantity']} | "
                f"Rs {request['total']:.2f}"
            )
            result = graph.invoke(
                Command(resume=input("Approve recording demo request? yes / no: ").strip()),
                config,
            )
        print("CarePlus:", result.get("reply", "Request completed."))
    except GraphRecursionError:
        print("CarePlus: Workflow exceeded its step limit. No success should be assumed; inspect careplus.log.")
    except Exception as exc:
        logging.getLogger("careplus").exception("request failed")
        print(f"CarePlus: Request failed ({type(exc).__name__}). Please retry or contact the administrator.")
