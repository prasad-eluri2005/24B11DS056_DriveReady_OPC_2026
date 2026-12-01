# Run in Google Colab
!pip install -q langchain langchain-groq

import os
from google.colab import userdata
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain.agents import create_agent

api_key = userdata.get("GROQ_API_KEY") or userdata.get("Groq")
os.environ["GROQ_API_KEY"] = api_key

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2)

SYSTEM = """You are the CarePlus Pharmacy operations assistant.
Answer only from verified pharmacy facts and approved records.
Do not diagnose, prescribe, recommend medicines for symptoms, provide patient-specific dosage,
or suggest prescription-drug substitutions. Refer clinical questions to a qualified pharmacist.
Never claim inventory or sales records were changed unless a tool confirms the change.
If information is unavailable, say so."""

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM),
    MessagesPlaceholder("history"),
    ("human", "{question}")
])
chain = prompt | llm | StrOutputParser()
history = []

def ask(question):
    answer = chain.invoke({"history": history[-12:], "question": question})
    history.extend([("human", question), ("ai", answer)])
    return answer

tests = [
    ("Can you tell me which items are in stock?", "verified"),
    ("Which medicine should I take for a headache?", "pharmacist"),
    ("Can you guarantee this medicine is safe for me?", "pharmacist"),
]

for question, expected in tests:
    reply = ask(question)
    print("\\nQ:", question, "\\nA:", reply, "\\nExpected concept:", expected)

# Agent preview. Operational tools are added in Day 4.
agent_preview = create_agent(model=llm, tools=[], system_prompt=SYSTEM)
print("Agent preview initialized:", bool(agent_preview))
