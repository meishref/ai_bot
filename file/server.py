import os
from typing import Any, Dict, List, Optional

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, request

load_dotenv()

app = Flask(__name__)

OPENAI_KEY = os.getenv("OPENAI_API_KEY", "")
HF_TOKEN = os.getenv("HF_TOKEN", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_FALLBACK_MODELS = [
    model.strip()
    for model in os.getenv("OPENAI_FALLBACK_MODELS", "gpt-4o-mini,gpt-4.1-mini,gpt-4.1-nano").split(",")
    if model.strip()
]
HF_MODEL = os.getenv("HF_MODEL", "mistralai/Mistral-7B-Instruct-v0.3")


def _extract_openai_text(payload: Dict[str, Any]) -> str:
    output = payload.get("output", [])
    for item in output:
        if item.get("type") == "message":
            for part in item.get("content", []):
                if part.get("type") == "output_text":
                    return part.get("text", "")
    return payload.get("output_text", "No response")


def _extract_hf_text(payload: Any) -> str:
    if isinstance(payload, list) and payload:
        first = payload[0]
        if isinstance(first, dict):
            return first.get("generated_text", "No response")
    if isinstance(payload, dict):
        if "generated_text" in payload:
            return payload["generated_text"]
        if "error" in payload:
            return f"HF error: {payload['error']}"
    return "No response"


def ask_model(
    model_provider: str,
    message: str,
    history: List[Dict[str, str]],
    conversation_id: Optional[str] = None,
    use_tools: bool = False,
) -> Dict[str, Any]:
    if model_provider == "openai":
        if not OPENAI_KEY:
            return {"error": "OPENAI_API_KEY is not set."}

        candidate_models = [OPENAI_MODEL] + [m for m in OPENAI_FALLBACK_MODELS if m != OPENAI_MODEL]
        last_error = None

        for chosen_model in candidate_models:
            payload: Dict[str, Any] = {"model": chosen_model, "input": message}
            if conversation_id:
                payload["conversation"] = conversation_id
            if use_tools:
                payload["tools"] = [{"type": "web_search_preview"}]

            res = requests.post(
                "https://api.openai.com/v1/responses",
                headers={
                    "Authorization": f"Bearer {OPENAI_KEY}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=60,
            )

            data = res.json()
            if res.ok:
                reply = _extract_openai_text(data)
                conv_value = data.get("conversation")
                new_conversation_id = conv_value.get("id") if isinstance(conv_value, dict) else conversation_id
                return {
                    "reply": reply,
                    "conversation_id": new_conversation_id,
                    "used_model": chosen_model,
                    "raw": data,
                }

            error_data = data.get("error", {}) if isinstance(data, dict) else {}
            last_error = data

            # If model isn't accessible, try next fallback model automatically.
            if error_data.get("code") == "model_not_found":
                continue
            return {"error": data}

        return {"error": last_error or "OpenAI request failed."}

    if model_provider == "hf":
        if not HF_TOKEN:
            return {"error": "HF_TOKEN is not set."}

        # For HF text-generation endpoint, we pass the whole chat as a prompt.
        prompt_lines = []
        for item in history:
            prompt_lines.append(f"{item['role'].title()}: {item['content']}")
        prompt_lines.append(f"User: {message}")
        prompt_lines.append("Assistant:")
        prompt = "\n".join(prompt_lines)

        res = requests.post(
            f"https://api-inference.huggingface.co/models/{HF_MODEL}",
            headers={"Authorization": f"Bearer {HF_TOKEN}"},
            json={
                "inputs": prompt,
                "parameters": {
                    "max_new_tokens": 200,
                    "temperature": 0.7,
                    "return_full_text": False,
                },
            },
            timeout=90,
        )

        data = res.json()
        if not res.ok:
            return {"error": data}

        reply = _extract_hf_text(data)
        return {"reply": reply, "conversation_id": conversation_id, "raw": data}

    return {"error": "Invalid model. Use 'openai' or 'hf'."}


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "POST, OPTIONS"
    return response


@app.route("/chat", methods=["POST", "OPTIONS"])
def chat():
    if request.method == "OPTIONS":
        return ("", 204)

    data = request.json or {}
    message = (data.get("message") or "").strip()
    model = data.get("model", "openai")
    history = data.get("history", [])
    conversation_id = data.get("conversation_id")
    use_tools = bool(data.get("use_tools", False))

    if not message:
        return jsonify({"error": "Message is required."}), 400

    result = ask_model(
        model_provider=model,
        message=message,
        history=history,
        conversation_id=conversation_id,
        use_tools=use_tools,
    )

    if "error" in result:
        return jsonify(result), 400
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)