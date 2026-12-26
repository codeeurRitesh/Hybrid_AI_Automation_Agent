
from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()

api_key = os.getenv("APINEX_API_KEY")

if not api_key:
    raise ValueError("APINEX_API_KEY not found in .env")

client = OpenAI(
    api_key=api_key,
    base_url=os.getenv("APINEX_BASE_URL")
)

response = client.chat.completions.create(
    model=os.getenv("APINEX_MODEL"),
    messages=[
        {
            "role": "user",
            "content": "Reply with: APInex cloud connection successful!"
        }
    ]
)

print(response.choices[0].message.content)
