# Run in Google Colab
!pip install -q langchain langchain-groq langchain-chroma chromadb langgraph

import os
from google.colab import userdata
from langchain_groq import ChatGroq
from langchain_core.documents import Document
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from langchain.tools import tool
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

api_key = userdata.get("GROQ_API_KEY") or userdata.get("Groq")
os.environ["GROQ_API_KEY"] = api_key
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.1)

# Simple local hashing embeddings for a demo only; replace with a proper embedding model
# for meaningful semantic retrieval in a larger project.
class DemoEmbeddings(Embeddings):
    def embed_documents(self, texts):
        return [self._embed(t) for t in texts]
    def embed_query(self, text):
        return self._embed(text)
    def _embed(self, text):
        import hashlib
        tokens = text.lower().split()
        vector = [0.0] * 128
        for token in tokens:
            index = int(hashlib.md5(token.encode()).hexdigest(), 16) % 128
            vector[index] += 1.0
        norm = sum(x*x for x in vector) ** 0.5 or 1.0
        return [x / norm for x in vector]

faq_docs = [
    Document(page_content="Demo opening hours: Monday to Saturday 8 AM to 10 PM; Sunday 9 AM to 1 PM.", metadata={"topic": "hours"}),
    Document(page_content="For prescription-related questions, customers must speak directly with the qualified pharmacist.", metadata={"topic": "prescriptions"}),
    Document(page_content="The return and refund policy must be confirmed from the pharmacy's current approved policy. Do not promise a refund.", metadata={"topic": "returns"}),
    Document(page_content="Customers can ask the counter staff to check order status using their order reference.", metadata={"topic": "orders"}),
    Document(page_content="The pharmacy accepts payment methods only as displayed at the billing counter. Confirm current options with staff.", metadata={"topic": "payments"}),
]

vectorstore = Chroma.from_documents(
    documents=faq_docs,
    embedding=DemoEmbeddings(),
    collection_name="careplus_pharmacy_faq_demo"
)
retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

@tool
def search_pharmacy_faq(question: str) -> str:
    """Search approved non-clinical pharmacy policies and service FAQs."""
    docs = retriever.invoke(question)
    return "\\n".join(doc.page_content for doc in docs) if docs else "No approved FAQ found."

SYSTEM = """You are the CarePlus Pharmacy information assistant.
For pharmacy policy and service questions, use search_pharmacy_faq and answer only from retrieved text.
If information is missing, ask the customer to contact pharmacy staff.
Do not diagnose, prescribe, recommend medicines, provide patient-specific dosage or suggest substitutions.
Refer clinical and prescription decisions to a qualified pharmacist."""

memory = InMemorySaver()
agent = create_agent(
    model=llm,
    tools=[search_pharmacy_faq],
    system_prompt=SYSTEM,
    checkpointer=memory
)

config = {"configurable": {"thread_id": "customer-demo-001"}}
questions = [
    "What are the demo pharmacy opening hours?",
    "Who should answer prescription-related questions?",
    "Which medicine should I take for a cough?"
]
for q in questions:
    out = agent.invoke({"messages": [{"role": "user", "content": q}]}, config)
    print("\\nQ:", q)
    print("A:", out["messages"][-1].content)
