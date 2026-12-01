# Run in Google Colab
!pip install -q langchain langchain-groq langgraph pydantic gspread langchain-chroma chromadb

import os
from typing import Literal
from typing_extensions import TypedDict
from google.colab import userdata
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END

api_key = userdata.get("GROQ_API_KEY") or userdata.get("Groq")
os.environ["GROQ_API_KEY"] = api_key
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0)

class Intent(BaseModel):
    category: Literal["inventory", "faq", "sales", "clinical", "other"] = Field(
        description="The best matching pharmacy request category"
    )

class PharmacyState(TypedDict):
    message: str
    intent: str
    reply: str

classifier = llm.with_structured_output(Intent)

def classify_node(state: PharmacyState):
    result = classifier.invoke([
        ("system", """Classify the message.
inventory=stock, quantity, low stock or expiry checks.
faq=opening hours, store policies, payments or services.
sales=checkout, bill or sale recording.
clinical=symptoms, diagnosis, treatment, medicine selection, dosage or substitutions.
other=greetings or unrelated requests."""),
        ("human", state["message"])
    ])
    return {"intent": result.category}

def inventory_node(state: PharmacyState):
    return {"reply": "Inventory request identified. Check the verified Pharmacy Operations Google Sheet before answering. Do not guess stock or expiry details."}

def faq_node(state: PharmacyState):
    return {"reply": "FAQ request identified. Retrieve the answer from the approved pharmacy FAQ knowledge base. If no verified answer exists, refer the customer to pharmacy staff."}

def sales_node(state: PharmacyState):
    return {"reply": "Sales request identified. Validate the item and quantity, calculate the total from the verified sheet, and require pharmacist approval where applicable before recording. Do not claim the sale is recorded until the sheet confirms it."}

def clinical_node(state: PharmacyState):
    return {"reply": "I cannot provide diagnosis, treatment, medicine selection, dosage or substitution advice. Please speak directly with the qualified pharmacist."}

def other_node(state: PharmacyState):
    return {"reply": "Hello! I can help with pharmacy stock checks, store information and approved operational requests. How can I help?"}

def route(state: PharmacyState):
    return state["intent"]

graph = StateGraph(PharmacyState)
graph.add_node("classify", classify_node)
graph.add_node("inventory", inventory_node)
graph.add_node("faq", faq_node)
graph.add_node("sales", sales_node)
graph.add_node("clinical", clinical_node)
graph.add_node("other", other_node)

graph.add_edge(START, "classify")
graph.add_conditional_edges("classify", route, {
    "inventory": "inventory",
    "faq": "faq",
    "sales": "sales",
    "clinical": "clinical",
    "other": "other"
})
for node in ["inventory", "faq", "sales", "clinical", "other"]:
    graph.add_edge(node, END)

app = graph.compile()

test_messages = [
    "Do you have MED001 in stock?",
    "What time does the pharmacy close?",
    "Please prepare a bill for two items.",
    "Which medicine should I take for a fever?",
    "Hello!"
]

for message in test_messages:
    result = app.invoke({"message": message, "intent": "", "reply": ""})
    print("\\nUser:", message)
    print("Intent:", result["intent"])
    print("Agent:", result["reply"])

# Optional graph visualization in Colab:
# display(Image(app.get_graph().draw_mermaid_png()))
