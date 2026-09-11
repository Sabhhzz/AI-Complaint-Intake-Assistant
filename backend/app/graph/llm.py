import os
import json
import re
from langchain_groq import ChatGroq

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
extraction_llm = ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=GROQ_API_KEY,
    temperature=0,
)
reasoning_llm = ChatGroq(
    model="openai/gpt-oss-120b",
    api_key=GROQ_API_KEY,
    temperature=0.2,
)
def call_json(llm, system_prompt: str, user_prompt: str) -> dict:
    """Call an LLM and force-parse a JSON object out of the response.
    gemma2-9b-it doesn't reliably support strict JSON mode via Groq, so we
    instruct it hard in the prompt AND defensively strip markdown fences /
    grab the first {...} block. One retry on parse failure.
    """
    messages = [
        ("system", system_prompt + "\n\nRespond with ONLY a valid JSON object. "
                                    "No markdown fences, no preamble, no explanation."),
        ("human", user_prompt),
    ]
    for attempt in range(2):
        resp = llm.invoke(messages)
        text = resp.content.strip()
        text = re.sub(r"^```json\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(0))
                except json.JSONDecodeError:
                    pass
            if attempt == 0:
                # retry once with a sterner reminder
                messages.append(("human", "That was not valid JSON. Return ONLY the JSON object, nothing else."))
                continue
            raise ValueError(f"LLM did not return valid JSON after retry. Raw output: {text[:500]}")
