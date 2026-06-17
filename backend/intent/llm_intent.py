import os
from openai import OpenAI

def detect_intent_llm(message: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set")

    client = OpenAI(api_key=api_key)

    prompt = [
        {
            "role": "system",
            "content": (
                "You are an intent classification engine.\n"
                "Classify the user message into ONE of the following intents:\n"
                "- FAQ\n"
                "- ORDER_STATUS\n"
                "- ORDER_CANCELLATION\n"
                "- CANCEL_AFTER_SHIP\n"
                "- RETURN_REQUEST\n"
                "- REFUND_STATUS\n"
                "- PAYMENT_STATUS\n"
                "- DELIVERY_TIME\n"
                "- INVENTORY_CHECK\n"
                "- COMPLAINT\n"
                "- OUT_OF_SCOPE\n\n"
                "Respond with ONLY the intent name."
            )
        },
        {"role": "user", "content": message}
    ]

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=prompt
    )

    return response.choices[0].message.content.strip()
