import json
import re

from typing import Literal

from langgraph.types import interrupt

from tools import (
    llm,
    COACHING_INFO,
    search_faq,
    get_center_information,
    save_admission,
)

from tools import (
    llm,
    COACHING_INFO,
    search_faq,
    get_center_information,
    save_admission,
    send_admission_email,
)

from pydantic import BaseModel, Field


class AdmissionEnquiry(BaseModel):
    student_name: str = Field(default="Not provided")
    class_name: str = Field(default="Not provided")
    subject: str = Field(default="Not provided")
    contact: str = Field(default="Not provided")
    enquiry_type: Literal[
        "admission", "fees", "timings", "general"
    ] = "general"
    message: str = Field(default="")


def extract_enquiry(prompt: str) -> dict:
    """Extract enquiry details using JSON instead of tool calling."""

    json_prompt = prompt + """

Return ONLY a valid JSON object.
Do not use Markdown or code fences.

Use exactly these keys:
{
    "student_name": "string",
    "class_name": "string",
    "subject": "string",
    "contact": "string",
    "enquiry_type": "admission, fees, timings, or general",
    "message": "string"
}

Use "Not provided" for missing details.
"""

    response = llm.invoke(json_prompt)
    content = response.content

    if isinstance(content, list):
        content = "".join(
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in content
        )

    content = str(content).strip()

    # Remove Markdown code fences if the model adds them.
    content = re.sub(r"^```(?:json)?\s*", "", content)
    content = re.sub(r"\s*```$", "", content)

    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, re.DOTALL)
        if not match:
            raise ValueError(
                f"Could not extract valid JSON from model response: {content}"
            )
        data = json.loads(match.group())

    return AdmissionEnquiry.model_validate(data).model_dump()



def classify_request(message: str, previous: dict) -> str:
    """Classify student requests using explicit rules."""

    text = message.lower().strip()

    # 1. Factual questions about fees
    if re.search(
        r"\b(fee|fees|cost|price|tuition|payment|scholarship|discount)\b",
        text
    ):
        return "fees"

    # 2. Factual questions about timings
    if re.search(
        r"\b(timing|timings|time|hours|schedule|when|opening|closing)\b",
        text
    ):
        return "timings"

    # 3. Explicit admission or joining intentions
    admission_patterns = [
        r"\b(admission|admit|enroll|enrol|register|enrollment|joining)\b",
        r"\b(join|take|attend|study|pursue)\b.{0,50}\b(course|class|coaching|tuition|program|programme)\b",
        r"\b(want|wish|like|interested|looking)\b.{0,50}\b(join|take|study|admission|course|enroll|enrol)\b",
        r"\b(apply|applying)\b.{0,30}\b(admission|course|class)\b",
    ]

    if any(re.search(pattern, text) for pattern in admission_patterns):
        return "admission"

    # 4. Recognise student details such as "Dhanush 10th class"
    class_pattern = (
        r"\b(?:class|grade|standard)\s*[-:]?\s*\d{1,2}\b"
        r"|\b\d{1,2}(?:st|nd|rd|th)?\s*(?:class|grade|standard)\b"
    )

    if re.search(class_pattern, text):
        return "admission"

    # 5. Recognise short replies during an incomplete enquiry
    if previous:
        # Explicit information questions should not become admissions.
        if re.search(
            r"\b(what|which|how|where|when|do you offer|is there|are there)\b",
            text
        ):
            return "general"

        return "admission"

    # 6. General course and centre information questions
    if re.search(
        r"\b(course|courses|subjects|classes|programs|programmes|available)\b",
        text
    ):
        return "general"

    return "general"

def admissions_agent(state: dict) -> dict:
    """Handle admissions and factual coaching-centre questions."""

    message = state["message"].strip()
    previous = state.get("enquiry") or {}

    intent = classify_request(message, previous)

    # ------------------------------------------
    # 1. HANDLE FEES, TIMINGS AND GENERAL FAQS
    # ------------------------------------------

    if intent in ("fees", "timings", "general"):

        faq_context = search_faq(message)

        if not faq_context:
            answer = (
                "I don't have verified information about that yet. "
                "Please contact the coaching centre directly."
            )
        else:
            prompt = f"""
You are the Student Support Agent at
{COACHING_INFO['center_name']}.

STUDENT QUESTION:
{message}

VERIFIED KNOWLEDGE BASE RESULTS:
{faq_context}

STRICT RULES:
1. Answer using ONLY the information in the knowledge base.
2. Never invent fees, discounts, timings, courses or facilities.
3. If the answer is not explicitly supported by the results,
   say that the information is not currently available.
4. Do not make admission promises.
5. Keep the answer simple and professional.
6. Do not invent contact details.

Write the answer directly to the student.
"""

            response = llm.invoke(prompt)
            answer = response.content

        return {
            "enquiry": previous,
            "reply": answer,
            "needs_approval": False,
        }

    # ------------------------------------------
    # 2. HANDLE ADMISSION ENQUIRIES
    # ------------------------------------------

    previous_message = previous.get("message", "")

    if previous_message:
        conversation = previous_message + "\n" + message
    else:
        conversation = message

    faq_context = search_faq(message)

    prompt = f"""
You are the Admissions Agent at
{COACHING_INFO['center_name']}.

CENTRE INFORMATION:
{get_center_information()}

RELEVANT KNOWLEDGE:
{faq_context}

PREVIOUSLY COLLECTED DETAILS:
{previous}

COMPLETE CONVERSATION:
{conversation}

LATEST STUDENT MESSAGE:
{message}

Extract the student's admission enquiry.

RULES:
1. Preserve all previously provided details.
2. Extract only information explicitly provided.
3. A short reply such as Mathematics may fill the missing subject.
4. Do not confuse a subject with a student's name.
5. Do not invent contact information.
6. Do not promise admission or enrollment.
7. Keep the original student name and class when they are known.
8. Return the complete updated enquiry.
"""

    enquiry_data = extract_enquiry(prompt)

    # ------------------------------------------
    # 3. PRESERVE PREVIOUS DETAILS
    # ------------------------------------------

    fields = [
        "student_name",
        "class_name",
        "subject",
        "contact",
    ]

    for field in fields:
        new_value = enquiry_data.get(field)
        old_value = previous.get(field, "Not provided")

        if (
            not new_value
            or str(new_value).strip().lower()
            in ("not provided", "unknown", "none", "")
        ):
            enquiry_data[field] = old_value

    # Preserve the entire conversation.
    enquiry_data["message"] = conversation
    enquiry_data["enquiry_type"] = "admission"

    # ------------------------------------------
    # 4. VALIDATE REQUIRED DETAILS
    # ------------------------------------------

    required_fields = [
        "student_name",
        "class_name",
        "subject",
    ]

    missing = [
        field for field in required_fields
        if enquiry_data.get(field, "Not provided") == "Not provided"
    ]

    if missing:
        labels = {
            "student_name": "student's name",
            "class_name": "class or grade",
            "subject": "subject or course of interest",
        }

        missing_text = ", ".join(
            labels[field] for field in missing
        )

        return {
            "enquiry": enquiry_data,
            "reply": (
                f"Thank you. I have recorded the details provided. "
                f"Please provide: {missing_text}."
            ),
            "needs_approval": False,
        }

    # ------------------------------------------
    # 5. SEND COMPLETE ENQUIRY FOR APPROVAL
    # ------------------------------------------

    return {
        "enquiry": enquiry_data,
        "reply": (
            "Thank you. The required admission details "
            "have been collected. The enquiry is ready "
            "for owner approval."
        ),
        "needs_approval": True,
    }


def marketing_agent(state: dict) -> dict:
    """Generate coaching centre promotional content."""

    prompt = f"""
Create a short, professional promotional post for
{COACHING_INFO['center_name']}.

Available centre information:
{get_center_information()}

Owner's request:
{state['message']}

Rules:
- Do not invent results, rankings, faculty credentials or guarantees.
- Do not invent fees, schedules or course offerings.
- Use clear and attractive language.
- Include a suitable call to action.
"""

    response = llm.invoke(prompt)

    return {
        "post": response.content,
        "reply": "Marketing content has been generated for owner review.",
    }


def owner_approval(state: dict) -> dict:
    """Pause the workflow until the owner approves or rejects."""

    decision = interrupt({
        "message": "Owner approval required",
        "enquiry": state.get("enquiry", {}),
    })

    approved = str(decision).strip().lower() in ("yes", "y")

    return {
        "approved": approved,
        "reply": (
            "Enquiry approved by the owner."
            if approved
            else "Enquiry rejected by the owner. No record was saved."
        ),
    }




def operations_agent(state: dict) -> dict:
    """Save an enquiry after owner approval and notify the owner."""

    if state.get("approved") is not True:
        return {
            "reply": "Operation cancelled. Owner approval was not received."
        }

    enquiry = state.get("enquiry", {})

    try:
        # Save to CSV and Google Sheets first.
        save_admission(enquiry)

    except Exception:
        import logging
        logging.exception("Admission storage failed.")

        return {
            "reply": (
                "Your enquiry received owner approval, but saving it "
                "to Google Sheets failed. The local CSV backup has "
                "been retained. The center team will investigate."
            )
        }

    try:
        # Send Gmail notification only after successful storage.
        send_admission_email(enquiry)

    except Exception:
        import logging
        logging.exception("Admission email notification failed.")

        return {
            "reply": (
                "Your enquiry has been approved and saved successfully "
                "to our admission records. However, the email notification "
                "could not be sent."
            )
        }

    return {
        "reply": (
            "Your admission enquiry has been approved and saved "
            "successfully. The center owner has also been notified."
        )
    }




def decline_agent(state: dict) -> dict:
    """Handle rejected enquiries."""

    return {
        "reply": (
            "The owner rejected this enquiry. "
            "No admission record has been created."
        ),
    }
