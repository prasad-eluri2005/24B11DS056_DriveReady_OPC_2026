
# Run in Google Colab
!pip install -q --upgrade openai

import json
from functools import wraps
from google.colab import userdata
from openai import OpenAI, RateLimitError, APIConnectionError

# 1. API CONNECTION

try:
    api_key = userdata.get("GROQ_API_KEY") or userdata.get("Groq")
except Exception as exc:
    raise RuntimeError("Add GROQ_API_KEY or Groq to Colab Secrets.") from exc

if not api_key:
    raise RuntimeError("Groq API key not found in Colab Secrets.")

client = OpenAI(
    api_key=api_key,
    base_url="https://api.groq.com/openai/v1"
)

MODEL = "openai/gpt-oss-20b"


# 2. SAMPLE INVENTORY

INVENTORY = {
    "MED001": {
        "name": "Demo Vitamin C 500 mg",
        "quantity": 40,
        "unit_price": 25.0
    },
    "MED002": {
        "name": "Demo ORS Sachet",
        "quantity": 25,
        "unit_price": 20.0
    }
}


# 3. SYSTEM INSTRUCTIONS

SYSTEM = """
You are CarePlus Pharmacy's operations assistant.

Use only facts returned by tools or explicitly supplied here.
Never invent stock or prices.

Use inventory_tool whenever the user asks about medicine availability
or stock.

Use calculate_total_tool whenever the user asks for a price calculation.

The inventory contains fictional demo records only.

Do not diagnose, prescribe, recommend medicines for symptoms,
give patient-specific dosage, or suggest prescription-drug substitutions.

Refer clinical questions to a qualified pharmacist.

Never claim a sale or stock change happened unless the record operation confirms it.

Keep replies concise and polite.
"""


# 4. TOOL LOGGING

def log_call(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        print(f"\n[TOOL] {fn.__name__} called")
        result = fn(*args, **kwargs)
        print(f"[TOOL] {fn.__name__} completed")
        return result
    return wrapper


# 5. INVENTORY TOOL

@log_call
def get_stock(item):
    item = item.strip().lower()

    for medicine_id, medicine in INVENTORY.items():
        if (
            medicine_id.lower() == item
            or medicine["name"].lower() == item
        ):
            return {
                "medicine_id": medicine_id,
                "name": medicine["name"],
                "available_quantity": medicine["quantity"],
                "unit_price": medicine["unit_price"]
            }

    return {
        "error": "Medicine not found in demo inventory."
    }


# 6. CALCULATE TOTAL TOOL

@log_call
def calculate_total(medicine_id, quantity):

    item = INVENTORY.get(medicine_id.upper())

    if not item:
        return {"error": "Medicine ID not found."}

    if quantity <= 0:
        return {"error": "Quantity must be greater than zero."}

    if quantity > item["quantity"]:
        return {"error": "Insufficient recorded stock."}

    total = item["unit_price"] * quantity

    return {
        "medicine": item["name"],
        "quantity": quantity,
        "unit_price": item["unit_price"],
        "total": round(total, 2)
    }


# 7. DEFINE TOOLS FOR THE AI MODEL

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "inventory_tool",
            "description": "Check medicine stock using medicine ID or exact medicine name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "item": {
                        "type": "string",
                        "description": "Medicine ID or exact medicine name."
                    }
                },
                "required": ["item"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_total_tool",
            "description": "Calculate the total price for a medicine quantity.",
            "parameters": {
                "type": "object",
                "properties": {
                    "medicine_id": {
                        "type": "string",
                        "description": "Medicine ID, such as MED001."
                    },
                    "quantity": {
                        "type": "integer",
                        "description": "Number of units."
                    }
                },
                "required": ["medicine_id", "quantity"],
                "additionalProperties": False
            }
        }
    }
]


# 8. CONNECT TOOL NAMES TO PYTHON FUNCTIONS

AVAILABLE_FUNCTIONS = {
    "inventory_tool": get_stock,
    "calculate_total_tool": calculate_total
}


# 9. CHAT HISTORY

history = []
MAX_TURNS = 6


# 10. AI AGENT FUNCTION

def ask(question):

    global history

    messages = [
        {"role": "system", "content": SYSTEM}
    ] + history[-MAX_TURNS * 2:]

    messages.append({
        "role": "user",
        "content": question
    })

    try:

        for step in range(5):

            response = client.chat.completions.create(
                model=MODEL,
                temperature=0.2,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto"
            )

            assistant_message = response.choices[0].message

            # Check whether the model requested a tool

            if assistant_message.tool_calls:

                messages.append(
                    assistant_message.model_dump(exclude_none=True)
                )

                for tool_call in assistant_message.tool_calls:

                    function_name = tool_call.function.name

                    arguments = json.loads(
                        tool_call.function.arguments
                    )

                    if function_name in AVAILABLE_FUNCTIONS:

                        result = AVAILABLE_FUNCTIONS[function_name](
                            **arguments
                        )

                    else:
                        result = {
                            "error": "Unknown tool requested."
                        }

                    # Send tool result back to the AI

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(result)
                    })

            else:

                answer = assistant_message.content or ""

                history.append({
                    "role": "user",
                    "content": question
                })

                history.append({
                    "role": "assistant",
                    "content": answer
                })

                return answer

        return "The agent reached its maximum tool-call steps."

    except RateLimitError:
        return "The service is busy. Please try again shortly."

    except APIConnectionError:
        return "Cannot connect to Groq right now. Please try again."

    except Exception as exc:
        return f"Error: {str(exc)}"


# 11. MAIN INTERACTIVE LOOP

print("CarePlus Pharmacy Assistant Started!")
print("Type 'bye' to exit.")

while True:

    question = input("\nYou: ").strip()

    if question.lower() in {"bye", "exit", "quit"}:
        print("Assistant: Goodbye!")
        break

    if not question:
        continue

    # Direct stock command

    elif question.startswith("/stock "):

        item = question.split(maxsplit=1)[1]

        print(json.dumps(get_stock(item), indent=2))

    # Direct total command

    elif question.startswith("/total "):

        try:
            _, medicine_id, qty = question.split()

            print(
                json.dumps(
                    calculate_total(medicine_id, int(qty)),
                    indent=2
                )
            )

        except ValueError:
            print("Usage: /total MED001 2")

    # Normal AI conversation

    else:

        print("Agent:", ask(question))
