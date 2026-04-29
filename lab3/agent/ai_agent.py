import os
import json
import base64
import pandas as pd
from dotenv import load_dotenv

from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain.tools import tool
from langchain.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver

load_dotenv()

# 🧠 Model
llm = init_chat_model("gpt-4o-mini", temperature=0.5)


# 🔍 Tool 1
@tool
def search_food(query: str):
    """Search for healthy restaurants or nutrition info"""
    return f"Healthy places: Salad House, Fit Kitchen"


# 💾 Tool 2
@tool
def save_meal(data: str):
    """Save meal data (calories, summary) into CSV file"""
    try:
        record = json.loads(data)
        df = pd.DataFrame([record])

        if os.path.exists("meals.csv"):
            df.to_csv("meals.csv", mode="a", header=False, index=False)
        else:
            df.to_csv("meals.csv", index=False)

        return "Saved successfully"

    except Exception as e:
        return str(e)


# 👨‍🍳 Prompt (محسن 🔥)
system_prompt = """
You are a Nutrition AI Assistant 🥗

Tasks:
- Analyze meals from text or images
- Estimate calories and nutrients
- Provide short summary
- Suggest improvements
- Use tools when needed

Output format:
{
  "meal_analysis": "",
  "nutrition_summary": "",
  "recommendations": "",
  "search_results": "",
  "stored": ""
}

Rules:
- Be concise
- Do NOT give medical advice

Always include:
"This is not medical or dietary advice."
"""


# 🧠 Agent
agent = create_agent(
    llm,
    tools=[search_food, save_meal],
    system_prompt=system_prompt,
    checkpointer=InMemorySaver()
)


# 🔥 Function
def nutrition_chat(text=None, image=None, thread_id=1):

    content = []

    if text:
        content.append({"type": "text", "text": text})

    if image:
        content.append({
            "type": "image",
            "image": image
        })

    try:
        res = agent.invoke(
            {
                "messages": [
                    HumanMessage(content=content)
                ]
            },
            config={"configurable": {"thread_id": thread_id}}
        )

        return res["messages"][-1].content

    except Exception as e:
        return f"Error: {str(e)}"