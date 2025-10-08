from __future__ import annotations

import os
import re
from typing import List

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Loading environment variables from a .env file (useful for local dev)
try:
    from dotenv import load_dotenv  # type: ignore
    load_dotenv()
except Exception:
    # dotenv is optional in production (Render, Vercel) where env vars are injected
    pass

import google.generativeai as genai


APP_NAME = "smart-caption-generator-backend"
GEMINI_MODEL = "gemini-1.5-flash"


def get_api_key() -> str:
    """Read the Gemini API key from the environment.

    Returns:
        str: The API key value.

    Raises:
        RuntimeError: If the environment variable is missing.
    """
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Provide it via environment variable."
        )
    return api_key


def parse_captions(text: str) -> List[str]:
    """Parse a free-form text response into up to three short captions.

    The model will be prompted to return three lines. This parser is resilient to
    bullet points or numbering.
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    captions: List[str] = []
    for ln in lines:
        # remove optional numbering/bullets like "1.", "- ", "• "
        cleaned = re.sub(r"^(?:[-•]\s*|\d+[\).]\s*)", "", ln).strip()
        if cleaned:
            captions.append(cleaned)
        if len(captions) == 3:
            break
    return captions[:3]


app = FastAPI(title=APP_NAME)

# Enable CORS for ease of mobile/web integration; tighten in production as needed
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    """Simple health check endpoint."""
    return {"status": "ok", "model": GEMINI_MODEL}


@app.post("/generate-captions")
async def generate_captions(file: UploadFile = File(...)) -> JSONResponse:
    """Generate 3 creative, short Instagram captions for an uploaded image.

    Request: multipart/form-data with one field named `file` containing an image.
    Response: { "captions": ["...", "...", "..."] }
    """
    # Basic validation for presence and content type
    if file is None or not file.filename:
        raise HTTPException(status_code=400, detail="No file uploaded.")
    if not (file.content_type and file.content_type.startswith("image/")):
        raise HTTPException(status_code=400, detail="Unsupported file type. Please upload an image.")

    try:
        api_key = get_api_key()
        genai.configure(api_key=api_key)

        image_bytes = await file.read()
        if not image_bytes:
            raise HTTPException(status_code=400, detail="Empty file provided.")

        # Prepare prompt and parts (text + image) for Gemini 1.5 Flash
        prompt = (
            "Generate 3 unique, short, trendy Instagram captions for this photo. "
            "Return them as a plain text list with each caption on a new line. "
            "Avoid numbering or bullets. Keep each under 8 words."
        )

        model = genai.GenerativeModel(GEMINI_MODEL)
        result = model.generate_content([
            prompt,
            {"mime_type": file.content_type, "data": image_bytes},
        ])

        if not result or not result.text:
            raise HTTPException(status_code=502, detail="Model did not return a response.")

        captions = parse_captions(result.text)
        if len(captions) < 3:
            # Fall back: try to split by punctuation if fewer than expected
            alt = [c.strip() for c in re.split(r"[\n\r]+|\s*;\s*|\s*•\s*", result.text) if c.strip()]
            captions = alt[:3] if len(alt) >= 3 else (captions or alt)

        if not captions:
            raise HTTPException(status_code=502, detail="Unable to parse captions from model output.")

        # Ensure exactly three items (pad by truncation or duplication as last resort)
        while len(captions) < 3 and captions:
            captions.append(captions[-1])
        captions = captions[:3]

        return JSONResponse({"captions": captions})

    except HTTPException:
        raise
    except RuntimeError as e:
        # Missing API key or similar configuration issue
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        # Log in production; surface concise error to client
        raise HTTPException(status_code=502, detail=f"Generation failed: {e}")


# Local dev entrypoint: uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

