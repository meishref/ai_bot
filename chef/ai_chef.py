import json
import os
from dotenv import load_dotenv
from typing import List
from pydantic import BaseModel

from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv()

# تأكد من key
if not os.getenv("OPENAI_API_KEY"):
    raise ValueError("OPENAI_API_KEY missing")

llm = init_chat_model("gpt-4o-mini", temperature=0.7)

class Ingredient(BaseModel):
    name: str
    status: str

class Meal(BaseModel):
    meal: str
    cooking_time: str
    number_of_individuals: int
    ingredients: List[Ingredient]
    instructions: List[str]

system_prompt = """
You are a Chef 👨‍🍳

- Ask step by step
- Never skip steps
- Don't give recipe immediately

Return ONLY JSON at the end
"""

chat = create_agent(
    llm,
    system_prompt=system_prompt,
    checkpointer=InMemorySaver()
)

def validate_json(text):
    try:
        data = json.loads(text)
        return [Meal(**item) for item in data]
    except:
        return None

def chef_chat(user_input=None, image=None, thread_id=1):

    content = []

    if user_input:
        content.append({"type": "text", "text": user_input})

    if image:
        content.append({
            "type": "image_url",
            "image_url": {"url": image}
        })

    res = chat.invoke(
        {
            "messages": [
                HumanMessage(content=content)
            ]
        },
        config={"configurable": {"thread_id": thread_id}}
    )

    reply = res["messages"][-1].content

    validated = validate_json(reply)

    if validated:
        return {
            "type": "result",
            "data": [m.dict() for m in validated]
        }

    return {
        "type": "chat",
        "message": reply
    }