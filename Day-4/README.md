### Day-4 : Tools, structured output and Google Sheets


This documentation summarizes the implementation of a production-grade, conversational AI assistant designed to handle structured operations and client interactions. Below is a detailed breakdown of the task, system design, and empirical findings.

---

### Specialized Data Catalogues:
*   **`COURSES`**: Holds course offerings, tuition pricing, and available timeslots (e.g., *Intermediate MPC*, *Intermediate BiPC*, *Class 10 Mathematics*).
*   **`BATCH_CAPACITY_DEMO`**: Represents realistic placeholders for seat caps/slots in each class.

---

## Tools: Specialized Functions
To ensure deterministic execution and prevent hallucinations of prices and availability, the assistant is bounded to two strictly annotated `@tool` functions:

1.  **`get_course_fee(course: str, months: int = 1)`**:
    *   **Docstring**: *Look up the DEMONSTRATION monthly course fee and calculate a total. Use for fee questions.*
    *   **Behavior**: Maps raw strings to keys, flags missing courses cleanly, and prevents negative billing metrics.
2.  **`check_batch_availability(course: str, batch: str)`**:
    *   **Docstring**: *Check sample batch capacity. The numbers are DEMO placeholders, not live vacancies.*
    *   **Behavior**: Confirms nominal availability securely, clarifying that the result is an indicative benchmark.

---

## Your Record: Pydantic Schema & Structured Output Extraction
We defined a strongly typed `AdmissionEnquiry` Pydantic class to parse raw, colloquial expressions into database-compatible formats:

```python
class AdmissionEnquiry(BaseModel):
    student_name: str = Field(min_length=2, description="Student's name")
    course: str = Field(description="Course the student is enquiring about")
    current_class: str = Field(description="Current class or study level")
    preferred_batch: str = Field(description="Preferred batch, e.g. morning or evening")
    parent_name: Optional[str] = Field(default=None, description="Parent or guardian name, if supplied")
    contact_number: Optional[str] = Field(default=None, description="Contact number only if voluntarily supplied")
```

### Messy Input Test Suite (Using `with_structured_output`):
We tested extraction on 5 highly unstructured messages. The results verified consistent extraction:
1.  *"I'm Riya, currently in class 10. I want MPC next year, morning batch."*
    *   **Extracted**: `{'student_name': 'Riya', 'course': 'MPC', 'current_class': 'class 10', 'preferred_batch': 'morning'}`
2.  *"Student is Kiran; BiPC; he is in class 10; prefer evenings."*
    *   **Extracted**: `{'student_name': 'Kiran', 'course': 'BiPC', 'current_class': 'class 10', 'preferred_batch': 'evenings'}`
3.  *"My daughter Anu wants class 10 maths support. Evening would be better."*
    *   **Extracted**: `{'student_name': 'Anu', 'course': 'maths support', 'current_class': 'class 10', 'preferred_batch': 'evening'}`

---

## Your Sheet: Google Sheet Integration & Log Tool

### Google Sheet Connection
*   **Name**: `CoachAssist_Demo_Admission_Enquiries_Day4`
*   The sheet is prepared safely using `gspread` and `google.auth` credentials.
*   Headers: `created_at_utc`, `student_name`, `course`, `current_class`, `preferred_batch`, `parent_name`, `contact_number`.

### Consent Gated Save: `log_admission_enquiry`
This tool saves records **only** when the user provides explicit verbal agreement (which passes `consent_to_store=True` to the tool).
*   **Test Case 1 (Consent = False)**: returns `"Not saved. Ask the parent/admin for explicit permission..."`
*   **Test Case 2 (Consent = True)**: Appends a row in real-time, returning `"Saved demo enquiry for [Student]."`

---

## Break It: Tool Renaming Experiment
To audit the resiliency of model reasoning, we renamed the descriptive tool `get_course_fee` to an obscure, unhelpful signature:
```python
@tool("tool1")
def vague_course_lookup(course: str) -> str:
    """does stuff"""
```
### Findings:
*   **Robustness**: When asked *"What is the demo fee for intermediate MPC?"*, the LLM **successfully bound and called `tool1`** with the appropriate parameter structure (`course='intermediate MPC'`).
*   **Mechanism**: The LLM matches parameters and contextual naming keywords in the prompt to find semantic links despite low docstring specificity. Clean names are still highly encouraged to avoid catastrophic alignment drift during multi-tool scaling.

---

## Trace & Cost Metrics
An execution audit of a single multi-turn interaction shows the exact trace summary:
*   **User Question**: *"What is the demo fee for 2 months of MPC and is there a morning batch?"*
*   **Metric Tally**:
    *   **Tool Calls**: 1 (`get_course_fee`)
    *   **Tool Results**: 1
    *   **AI/Model Messages**: 2
*   The system accurately verified that "MPC" was a slight catalog mismatch, prompting a correction suggestion rather than risking inaccurate pricing.
