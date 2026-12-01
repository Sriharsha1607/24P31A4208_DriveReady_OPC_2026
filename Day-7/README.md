## Brilliant's Coaching Center – AI Workforce

The workflow is designed around Brilliant's Coaching Center, where an AI agent handles student and parent enquiries, prepares structured information, and passes it for owner approval.

# Workflow

The project uses a simple workflow with four nodes:

1. **Sales & Student Support** – Understands student or parent enquiries and extracts relevant details.
2. **Owner Approval** – Allows the owner to review and approve or reject the enquiry.
3. **Operations** – Records approved enquiries in a CSV file.
4. **Decline** – Handles rejected enquiries without saving them as approved records.

## Technologies Used

- Python
- LangGraph
- LangChain
- Groq
- Pydantic
- CSV

## Project Structure

```text
Brilliants-Coaching-Center/
├── app.py
├── graph.py
├── tools.py
├── requirements.txt
├── .env
├── .gitignore
└── data/
    └── admissions.csv
```

## How It Works

- A student or parent enters an enquiry through the terminal.
- The Sales & Student Support agent extracts the information.
- The enquiry is passed to the owner for approval.
- If approved, the Operations agent saves the information to `data/admissions.csv`.
- If rejected, the enquiry is not recorded as an approved admission.

## Setup

1. Clone or download the project.
2. Create a Python virtual environment:

   ```bash
   python -m venv .venv
   ```

3. Activate the environment on Windows:

   ```powershell
   .venv\Scripts\activate
   ```

4. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Add your Groq API key to the `.env` file:

   ```env
   GROQ_API_KEY=your_api_key
   ```

6. Run the application:

   ```bash
   python app.py
   ```

## Human Approval

Human approval is included to ensure that an enquiry is reviewed before it is recorded. The workflow uses LangGraph's interrupt and resume functionality to pause execution until the owner provides a decision.

As part of the Day 7 task, the save operation is temporarily moved above the interrupt in the approval node to observe what happens when an operation is performed before human approval.

The experiment helps demonstrate how interrupted nodes can be re-executed when a graph resumes and why side-effect operations should be placed carefully in an AI workflow.

---
