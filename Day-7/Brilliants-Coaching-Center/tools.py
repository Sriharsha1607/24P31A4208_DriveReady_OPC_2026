import csv
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2,
    max_retries=3
)

# Coaching center information
CENTER_NAME = "Brilliant's Coaching Center"

# Replace these placeholders with the actual details later.
COACHING_INFO = {
    "center_name": CENTER_NAME,
    "classes": "Details to be configured",
    "subjects": "Details to be configured",
    "fees": "Details to be configured",
    "timings": "Details to be configured",
}


def save_admission(enquiry: dict, path: str = "data/admissions.csv") -> None:
    """Save an enquiry only after owner approval."""

    os.makedirs("data", exist_ok=True)

    fields = [
        "student_name",
        "class_name",
        "subject",
        "contact",
        "enquiry_type",
        "message",
    ]

    is_new = not os.path.exists(path)

    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)

        if is_new:
            writer.writeheader()

        writer.writerow({field: enquiry.get(field, "") for field in fields})