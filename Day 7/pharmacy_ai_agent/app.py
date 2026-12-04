import uuid
from langgraph.types import Command
from graph import graph

print("CarePlus AI - Pharmacy Management Agent: demo request approval")
while True:
    message = input("\nCustomer request (or 'quit'): ").strip()
    if message.lower() == "quit":
        break

    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    try:
        result = graph.invoke({"message": message}, config)
        if "__interrupt__" in result:
            request = result["__interrupt__"][0].value["request"]
            print(
                f"PHARMACIST/OWNER REVIEW: {request['customer_name']} | "
                f"{request['medicine_name']} x {request['quantity']} | "
                f"Rs {request['total']:.2f}"
            )
            answer = input("Approve recording this demo request? yes / no: ").strip()
            result = graph.invoke(Command(resume=answer), config)
        print("CarePlus:", result.get("reply", "Request completed."))
    except Exception as exc:
        print("CarePlus: Could not process this request. Check required fields and API configuration.")
        print("Technical detail:", type(exc).__name__, str(exc))
