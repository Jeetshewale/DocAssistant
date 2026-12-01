import os

from dotenv import load_dotenv
from google import genai

load_dotenv()  # read .env into environment variables

model = os.environ["GEMINI_MODEL"]  # crashes loudly if missing

if not os.environ.get("GEMINI_API_KEY"):
    raise SystemExit("GEMINI_API_KEY is missing. Check your .env file.")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

response = client.models.generate_content(
    model=model,
    contents="Say hello in one sentence.",
)

print(response.text)
