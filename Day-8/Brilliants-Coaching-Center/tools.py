
import csv
import os
from datetime import datetime
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

CENTER_NAME = "Brilliant's Coaching Center"

COACHING_INFO = {
    "center_name": CENTER_NAME,
    "classes": os.getenv("CENTER_CLASSES", "Details to be configured"),
    "subjects": os.getenv("CENTER_SUBJECTS", "Details to be configured"),
    "fees": os.getenv("CENTER_FEES", "Details to be configured"),
    "timings": os.getenv("CENTER_TIMINGS", "Details to be configured"),
}

# --------------------------------------------------
# LANGUAGE MODEL
# --------------------------------------------------

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing. Add it to your .env file.")

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2,
    max_retries=3
)

# --------------------------------------------------
# PERSISTENT FAQ KNOWLEDGE BASE
# --------------------------------------------------

chroma_client = chromadb.PersistentClient(
    path=str(DATA_DIR / "chroma")
)

faq_collection = chroma_client.get_or_create_collection(
    name="brilliants_coaching_faq"
)

FAQS = [
    f"Coaching center name: {CENTER_NAME}.",
    f"Available classes: {COACHING_INFO['classes']}.",
    f"Available subjects: {COACHING_INFO['subjects']}.",
    f"Course fees: {COACHING_INFO['fees']}.",
    f"Class timings: {COACHING_INFO['timings']}.",
    "Students and parents can contact the center for admission enquiries.",
    "Admission enquiries are subject to confirmation by the center owner.",
    "The AI assistant must not promise admission or confirm enrollment.",
]

# Insert sample knowledge only when the collection is empty.
if faq_collection.count() == 0:
    faq_collection.add(
        documents=FAQS,
        ids=[f"faq_{i}" for i in range(len(FAQS))]
    )


def search_faq(question: str) -> str:
    """Retrieve relevant coaching center information."""

    results = faq_collection.query(
        query_texts=[question],
        n_results=3
    )

    documents = results.get("documents", [[]])[0]

    if not documents:
        return "No relevant information found."

    return "\n".join(documents)


# --------------------------------------------------
# ADMISSION ENQUIRY STORAGE
# --------------------------------------------------

def save_admission(
    enquiry: dict,
    path: str | None = None
) -> None:
    """Save an enquiry after explicit owner approval."""

    file_path = Path(path) if path else DATA_DIR / "admissions.csv"

    if not file_path.is_absolute():
        file_path = BASE_DIR / file_path

    file_path.parent.mkdir(parents=True, exist_ok=True)

    fields = [
        "student_name",
        "class_name",
        "subject",
        "contact",
        "enquiry_type",
        "message",
        "created_at",
    ]

    is_new = not file_path.exists()

    with file_path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)

        if is_new:
            writer.writeheader()

        record = {
            field: enquiry.get(field, "")
            for field in fields
        }

        record["created_at"] = datetime.now().isoformat(
            timespec="seconds"
        )

        writer.writerow(record)


# --------------------------------------------------
# MARKETING SUPPORT
# --------------------------------------------------

def get_center_information() -> str:
    """Return the configured center information."""

    return "\n".join(
        f"{key}: {value}"
        for key, value in COACHING_INFO.items()
    )
