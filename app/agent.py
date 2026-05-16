import json
import os
import google.generativeai as genai
from app import retriever
from app.prompts import SYSTEM_PROMPT

def configure_gemini():
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key:
        genai.configure(api_key=api_key)

async def get_reply(messages: list[dict]) -> dict:
    fallback = {
        "reply": "I encountered an error. Please try again.",
        "recommendations": [],
        "end_of_conversation": False
    }

    try:
        if not messages:
            return fallback

        last_message = messages[-1].get("content", "")

        # 1. Retrieve catalog entries
        entries = retriever.search(last_message, top_k=10)

        # 2. Build context string
        context_str = "CATALOG CONTEXT (use only these for recommendations):\n"
        for i, entry in enumerate(entries, 1):
            name = entry.get("name", "")
            url = entry.get("url", "")
            t_type = entry.get("test_type", "")
            desc = entry.get("description", "")
            context_str += f"{i}. Name: {name} | URL: {url} | Type: {t_type} | Description: {desc}\n"

        # 3. Prepend context to SYSTEM_PROMPT
        enriched_system_prompt = f"{context_str}\n\n{SYSTEM_PROMPT}"

        # 4. Convert messages to Gemini's format
        gemini_messages = []
        for msg in messages:
            role = "user" if msg.get("role") == "user" else "model"
            gemini_messages.append({"role": role, "parts": [msg.get("content", "")]})

        # 5. Call Gemini
        configure_gemini()
        model = genai.GenerativeModel("gemini-2.0-flash", system_instruction=enriched_system_prompt)

        # Ensure we request JSON output
        response = await model.generate_content_async(
            gemini_messages,
            generation_config=genai.GenerationConfig(
                response_mime_type="application/json",
            )
        )

        # 6. Parse JSON
        resp_text = response.text
        if resp_text.startswith("```json"):
            resp_text = resp_text.replace("```json\n", "", 1)
            if resp_text.endswith("```"):
                resp_text = resp_text[:-3]
        elif resp_text.startswith("```"):
            resp_text = resp_text.replace("```\n", "", 1)
            if resp_text.endswith("```"):
                resp_text = resp_text[:-3]

        resp_json = json.loads(resp_text.strip())

        # 7. Validate response keys
        if "reply" not in resp_json or "recommendations" not in resp_json or "end_of_conversation" not in resp_json:
            return fallback

        # 8. Validate recommendations
        for rec in resp_json["recommendations"]:
            if "name" not in rec or "url" not in rec or "test_type" not in rec:
                return fallback
            if not str(rec.get("url", "")).startswith("https://www.shl.com/"):
                return fallback

        return resp_json

    except Exception as e:
        print(f"Error in get_reply: {e}")
        return fallback
