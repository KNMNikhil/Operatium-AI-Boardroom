"""Load documents from rag_training_data/ into the knowledge base.

Drop PDF, Markdown or text files in that folder, or list web pages one per line
in urls.txt, then run: python scripts/ingest_rag_data.py
"""

import asyncio
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.append(str(BACKEND))

import requests
from bs4 import BeautifulSoup

from app.config import GOOGLE_API_KEY
from app.constants import EXECUTIVE_ROLES
from app.db.document_processor import extract_text_from_file, source_slug_from_filename
from app.db.vector_store import add_documents

DATA_DIR = BACKEND.parent / "rag_training_data"
ROLE_OPTIONS = [*EXECUTIVE_ROLES, "all"]
CLASSIFIER_MODEL = "gemini-2.5-flash"
SUPPORTED = {".pdf", ".md", ".txt"}


def pick_role(text: str, name: str, retries: int = 3) -> str:
    from google import genai

    client = genai.Client(api_key=GOOGLE_API_KEY)
    prompt = f"""Which executive role is the document "{name}" best suited for?
Options: {", ".join(ROLE_OPTIONS)}
General startup advice that applies to everyone is "all". Answer with the role name only.

Preview:
{text[:2500]}"""

    for _ in range(retries):
        try:
            answer = client.models.generate_content(model=CLASSIFIER_MODEL, contents=prompt).text.lower()
            return next((role for role in ROLE_OPTIONS if role.lower() in answer), "all")
        except Exception as e:
            if "429" not in str(e) and "RESOURCE_EXHAUSTED" not in str(e):
                print(f"  could not classify {name}, using 'all': {e}")
                break
            print("  rate limited, waiting 60s")
            time.sleep(60)
    return "all"


def fetch_page(url: str) -> str:
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    for element in soup(["script", "style", "nav", "footer", "header"]):
        element.extract()
    return soup.get_text(separator="\n", strip=True)


async def ingest(text: str, name: str) -> None:
    if not text.strip():
        print(f"  skipped {name}: no text")
        return
    role = pick_role(text, name)
    count = await add_documents(texts=[text], role=role, source=source_slug_from_filename(name))
    print(f"  {name}: {count} chunks for {role}")


async def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    done = DATA_DIR / "ingested"
    done.mkdir(exist_ok=True)

    urls_file = DATA_DIR / "urls.txt"
    if urls_file.exists():
        for url in urls_file.read_text().split():
            if url.startswith("http"):
                try:
                    await ingest(fetch_page(url), url.split("://")[-1].replace("/", "_")[:60] + ".html")
                except Exception as e:
                    print(f"  failed {url}: {e}")
        urls_file.rename(done / f"urls_{int(time.time())}.txt")

    files = [f for f in DATA_DIR.iterdir() if f.is_file() and f.suffix.lower() in SUPPORTED]
    for path in files:
        try:
            await ingest(extract_text_from_file(path.read_bytes(), path.name), path.name)
            path.rename(done / path.name)
        except Exception as e:
            print(f"  failed {path.name}: {e}")
    print(f"Finished. Put more files in {DATA_DIR} and run again to add them.")


if __name__ == "__main__":
    asyncio.run(main())
