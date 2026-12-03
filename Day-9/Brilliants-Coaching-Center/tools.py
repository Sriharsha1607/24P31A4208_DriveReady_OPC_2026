import smtplib
from email.message import EmailMessage
import csv
import logging
import os
from datetime import datetime
from pathlib import Path

import chromadb
import gspread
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

# Log integration errors in the project folder.
logging.basicConfig(
    filename=str(BASE_DIR / "team.log"),
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

# --------------------------------------------------
# LANGUAGE MODEL
# --------------------------------------------------

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY is missing. Add it to your .env file.")

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2,
    max_retries=3,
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

if faq_collection.count() == 0:
    faq_collection.add(
        documents=FAQS,
        ids=[f"faq_{i}" for i in range(len(FAQS))],
    )


def search_faq(question: str) -> str:
    """Retrieve relevant coaching center information."""

    results = faq_collection.query(
        query_texts=[question],
        n_results=3,
    )

    documents = results.get("documents", [[]])[0]

    if not documents:
        return "No relevant information found."

    return "\n".join(documents)


# --------------------------------------------------
# ADMISSION STORAGE CONFIGURATION
# --------------------------------------------------

ADMISSION_FIELDS = [
    "student_name",
    "class_name",
    "subject",
    "contact",
    "enquiry_type",
    "message",
    "created_at",
]


def _get_google_worksheet():
    """
    Connect to Google Sheets using the service account
    and return the admission records worksheet.
    """

    credentials_path = os.getenv(
        "GOOGLE_SERVICE_ACCOUNT_FILE",
        "credentials.json",
    )

    sheet_id = os.getenv("GOOGLE_SHEET_ID")

    if not sheet_id:
        raise ValueError("GOOGLE_SHEET_ID is missing from .env.")

    credentials_file = Path(credentials_path)

    if not credentials_file.is_absolute():
        credentials_file = BASE_DIR / credentials_file

    if not credentials_file.exists():
        raise FileNotFoundError(
            f"Google credentials file not found: {credentials_file}"
        )

    worksheet_name = os.getenv(
        "GOOGLE_WORKSHEET_NAME",
        "Sheet1",
    )

    client = gspread.service_account(
        filename=str(credentials_file)
    )

    spreadsheet = client.open_by_key(sheet_id)
    worksheet = spreadsheet.worksheet(worksheet_name)

    # Verify that the spreadsheet has the expected headings.
    existing_headers = worksheet.row_values(1)

    if not existing_headers:
        worksheet.append_row(
            ADMISSION_FIELDS,
            value_input_option="RAW",
        )
    elif existing_headers != ADMISSION_FIELDS:
        raise ValueError(
            "Google Sheet headers do not match the expected "
            "admission columns. Please check row 1."
        )

    return worksheet


# --------------------------------------------------
# CSV BACKUP ADAPTER
# --------------------------------------------------

def _save_admission_csv(
    record: dict,
    path: str | None = None,
) -> None:
    """Save an admission enquiry to the local CSV backup."""

    file_path = Path(path) if path else DATA_DIR / "admissions.csv"

    if not file_path.is_absolute():
        file_path = BASE_DIR / file_path

    file_path.parent.mkdir(parents=True, exist_ok=True)

    is_new = not file_path.exists()

    with file_path.open(
        "a",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=ADMISSION_FIELDS,
        )

        if is_new:
            writer.writeheader()

        writer.writerow(record)


# --------------------------------------------------
# GOOGLE SHEETS ADAPTER
# --------------------------------------------------

def _save_admission_to_google_sheets(record: dict) -> None:
    """Append an admission enquiry to Google Sheets."""

    worksheet = _get_google_worksheet()

    row = [
        str(record.get(field, ""))
        for field in ADMISSION_FIELDS
    ]

    worksheet.append_row(
        row,
        value_input_option="RAW",
    )


# --------------------------------------------------
# MAIN ADMISSION STORAGE FUNCTION
# --------------------------------------------------

def save_admission(
    enquiry: dict,
    path: str | None = None,
) -> None:
    """
    Save an owner-approved enquiry.

    The CSV backup is saved first, followed by Google Sheets.
    If Google Sheets fails, an error is raised so the caller
    does not incorrectly report a successful cloud save.
    """

    record = {
        field: enquiry.get(field, "")
        for field in ADMISSION_FIELDS
    }

    record["created_at"] = datetime.now().isoformat(
        timespec="seconds"
    )

    # First save a local backup.
    _save_admission_csv(record, path)

    logging.info(
        "Admission saved to CSV for student: %s",
        record["student_name"],
    )

    # Then save to Google Sheets.
    try:
        _save_admission_to_google_sheets(record)

        logging.info(
            "Admission saved to Google Sheets for student: %s",
            record["student_name"],
        )

    except Exception as error:
        logging.exception(
            "Google Sheets admission storage failed."
        )

        raise RuntimeError(
            "The admission was saved in the local CSV backup, "
            "but Google Sheets storage failed. Check team.log."
        ) from error


# --------------------------------------------------
# MARKETING SUPPORT
# --------------------------------------------------

def get_center_information() -> str:
    """Return the configured center information."""

    return "\n".join(
        f"{key}: {value}"
        for key, value in COACHING_INFO.items()
    )

# --------------------------------------------------
# GMAIL NOTIFICATION ADAPTER
# --------------------------------------------------

def send_admission_email(enquiry: dict) -> None:
    """Send an admission enquiry notification to the center owner."""

    sender = os.getenv("GMAIL_SENDER")
    app_password = os.getenv("GMAIL_APP_PASSWORD")
    owner_email = os.getenv("OWNER_EMAIL")

    if not sender or not app_password or not owner_email:
        raise ValueError(
            "Gmail configuration is incomplete. Check .env settings."
        )

    student_name = enquiry.get("student_name", "Not provided")
    class_name = enquiry.get("class_name", "Not provided")
    subject = enquiry.get("subject", "Not provided")
    contact = enquiry.get("contact", "Not provided")
    enquiry_type = enquiry.get("enquiry_type", "Not provided")
    message = enquiry.get("message", "Not provided")

    email = EmailMessage()

    email["Subject"] = (
        f"New Approved Admission Enquiry - {student_name}"
    )
    email["From"] = sender
    email["To"] = owner_email

    email.set_content(
        f"""
Hello,

A new admission enquiry has been approved by the owner
and saved to the Brilliant's Coaching Center records.

STUDENT DETAILS
-------------------------
Student Name: {student_name}
Class: {class_name}
Subject: {subject}
Contact: {contact}
Enquiry Type: {enquiry_type}

ENQUIRY MESSAGE
-------------------------
{message}

This is an automated notification from
Brilliant's Coaching Center AI Assistant.

Regards,
Brilliant's Coaching Center
"""
    )

    # Connect to Gmail SMTP and send the notification.
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
        server.starttls()
        server.login(sender, app_password.replace(" ", ""))
        server.send_message(email)

    logging.info(
        "Admission notification email sent for student: %s",
        student_name,
    )
