# Brilliant's Coaching Center – AI Workforce System

An AI-powered workforce system designed to support a coaching center using multiple specialized AI agents coordinated by a supervisor.

The system handles student admission enquiries, generates promotional content, and manages admission records with owner approval.

## Features

- **Admissions Agent:** Collects student details such as name, class, subject, and contact information.
- **Student Support:** Answers questions about fees, timings, and coaching center information using a knowledge base.
- **Marketing Agent:** Generates promotional content for the coaching center.
- **Supervisor Agent:** Coordinates the workflow and directs requests to the appropriate agent.
- **Owner Approval:** Requires owner approval before saving admission enquiries.
- **Operations Agent:** Stores approved admission enquiries in a CSV file.
- **Conversation Handling:** Retains previously provided student details during an ongoing enquiry.

## Technologies Used

- Python
- LangGraph
- LangChain
- Groq LLM
- ChromaDB
- Pydantic
- CSV
- python-dotenv

## Project Structure

```text
Brilliants-Coaching-Center/
│
├── data/
│   └── chroma/
│
├── agents.py
├── app.py
├── graph.py
├── team.py
├── tools.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone <your-repository-url>
```

Navigate to the project folder:

```bash
cd Day-8/Brilliants-Coaching-Center
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project folder.

Add your Groq API key and coaching center information:

```env
GROQ_API_KEY=your_groq_api_key

CENTER_CLASSES=Add available classes
CENTER_SUBJECTS=Add available subjects
CENTER_FEES=Add verified fee details
CENTER_TIMINGS=Add coaching center timings
```

Replace the example values with actual information provided by the coaching center.

**Important:** Never upload your `.env` file or API key to GitHub.

### 5. Run the Application

```bash
python app.py
```

## How to Use

After starting the application, enter a request in the terminal.

### Student Enquiry

```text
Hello! I want to join your coaching center.
```

The Admissions Agent collects the required details and asks for any missing information.

### Student Support

```text
What are the coaching center timings?
```

The system searches its knowledge base for relevant information.

### Marketing Request

```text
Owner: Create a promotional post for our coaching center.
```

The Marketing Agent generates promotional content for review.

### Owner Approval

Once the required admission details are collected, the workflow pauses for owner approval.

- Enter `yes` to approve the enquiry.
- Enter `no` to reject the enquiry.

Only approved enquiries are saved to the admission records.

## Workflow

```text
              Student / Owner
                    |
                    v
              Supervisor
