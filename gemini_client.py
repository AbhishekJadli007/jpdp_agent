# gemini_client.py
# Groq for text + vision + speech-to-text, and sentence-transformers for
# embeddings (100% local, no API key needed for embeddings).

import os
import io
import time
import json
import base64
from openai import OpenAI
from pypdf import PdfReader
from dotenv import load_dotenv

load_dotenv()

TEXT_MODEL    = "llama-3.1-8b-instant"                        # Groq text model
VISION_MODEL  = "meta-llama/llama-4-scout-17b-16e-instruct"   # Groq vision model
WHISPER_MODEL = "whisper-large-v3-turbo"                       # Groq speech-to-text
EMBED_MODEL   = "local"                                        # embeddings run locally

# Groq client (OpenAI-compatible API)
groq_client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)

# Local embedding model — loaded once, reused every call
_embedder = None

def _get_embedder():
    global _embedder
    if _embedder is None:
        print("  Loading local embedding model (one-time, ~30 seconds)...")
        from sentence_transformers import SentenceTransformer
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
        print("  Embedding model ready.")
    return _embedder


def seconds_to_wait(error):
    message = str(error)
    if "429" in message or "rate_limit" in message.lower():
        return 30
    if "503" in message or "500" in message or "overloaded" in message:
        return 10
    return 0


def generate_text(prompt):
    attempts = 0
    while True:
        try:
            response = groq_client.chat.completions.create(
                model=TEXT_MODEL,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.choices[0].message.content
        except Exception as error:
            wait = seconds_to_wait(error)
            attempts += 1
            if wait == 0 or attempts >= 6:
                raise error
            print("  Groq busy or rate-limited, waiting", wait, "seconds then retrying...")
            time.sleep(wait)


def generate_json(prompt):
    # Ask for JSON, then parse it into a Python dictionary.
    attempts = 0
    json_prompt = prompt + "\n\nIMPORTANT: Reply with valid JSON only. No extra text, no markdown, no code fences."
    while True:
        try:
            response = groq_client.chat.completions.create(
                model=TEXT_MODEL,
                messages=[{"role": "user", "content": json_prompt}],
            )
            text = response.choices[0].message.content.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            return json.loads(text.strip())
        except json.JSONDecodeError:
            attempts += 1
            if attempts >= 6:
                raise
            time.sleep(2)
        except Exception as error:
            wait = seconds_to_wait(error)
            attempts += 1
            if wait == 0 or attempts >= 6:
                raise error
            print("  Groq busy or rate-limited, waiting", wait, "seconds then retrying...")
            time.sleep(wait)


def embed_texts(list_of_texts, task_type=None):
    # task_type ignored — the local model handles all of them well.
    embedder = _get_embedder()
    vectors = embedder.encode(list_of_texts, convert_to_numpy=True)
    return [v.tolist() for v in vectors]


def read_file(file_bytes, mime_type, instruction):
    # Turn an uploaded file or a voice recording into text.
    #   image -> Groq vision model
    #   audio -> Groq Whisper (speech to text; English or Malay)
    #   pdf   -> text pulled out with pypdf
    attempts = 0
    while True:
        try:
            if mime_type.startswith("image/"):
                b64_data = base64.b64encode(file_bytes).decode("utf-8")
                response = groq_client.chat.completions.create(
                    model=VISION_MODEL,
                    messages=[{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": instruction},
                            {"type": "image_url", "image_url": {
                                "url": "data:" + mime_type + ";base64," + b64_data
                            }},
                        ],
                    }],
                )
                return response.choices[0].message.content

            if mime_type.startswith("audio/"):
                result = groq_client.audio.transcriptions.create(
                    file=("recording.wav", file_bytes),
                    model=WHISPER_MODEL,
                )
                return result.text

            if mime_type == "application/pdf":
                reader = PdfReader(io.BytesIO(file_bytes))
                text = ""
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text = text + page_text + "\n"
                return text

            # anything else: treat as plain text
            return file_bytes.decode("utf-8", errors="ignore")

        except Exception as error:
            wait = seconds_to_wait(error)
            attempts += 1
            if wait == 0 or attempts >= 6:
                raise error
            print("  Groq busy or rate-limited, waiting", wait, "seconds then retrying...")
            time.sleep(wait)