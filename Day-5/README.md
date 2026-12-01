# Day 5 – Memory and RAG AI Agent

## Brilliants Coaching Center

This project is part of the **Drive Ready – AI Agents | One Person Company (OPC)** learning program. On Day 5, I extended the AI agent by adding a knowledge base using ChromaDB and conversation memory using LangGraph.

The agent helps students with basic enquiries about Brilliants Coaching Center, such as courses, admissions, fees, demo classes and other centre-related information.

## Technologies Used

- Python
- Google Colab
- Groq API
- LangChain
- LangGraph
- ChromaDB

## What I Implemented

### 1. Knowledge Base

Created a ChromaDB collection for Brilliants Coaching Center containing 15 business-related facts. These facts are stored as individual documents and used to retrieve information when students ask questions.

### 2. FAQ Search Tool

Created a `search_faq` tool that searches the knowledge base for relevant information.

The tool covers topics such as:

- Courses
- Admissions
- Fees
- Class timings
- Demo classes
- Faculty
- Study materials
- Exams and assessments
- Attendance
- Holidays
- Online classes
- Refund policies
- Contact details
- Location
- Certificates

### 3. AI Agent

Connected the FAQ search tool to an AI agent powered by Groq. The agent uses the retrieved information to answer student queries and avoids inventing details when information is unavailable.

### 4. Conversation Memory

Added a checkpointer using `InMemorySaver` to maintain conversation history.

Different `thread_id` values are used to maintain separate conversations for different students.

### 5. Testing

Tested the agent with questions related to courses, admissions, demo classes, fees, conversation history and unsupported information.

## Sample Test Results

| Test Case | Result |
|---|---|
| Course enquiry | Passed |
| Admission enquiry | Passed |
| Demo class enquiry | Passed |
| Fee enquiry | Passed |
| Conversation history | Passed |
| Unsupported question | Passed |

**Observed test results: 6/6 (100%)**

## How It Works

1. A student asks a question.
2. The AI agent identifies whether the question requires coaching centre information.
3. The `search_faq` tool retrieves relevant information from ChromaDB.
4. The agent generates an answer using the retrieved information.
5. Conversation history is maintained using the thread ID.
6. If the information is unavailable, the agent is instructed not to make up an answer.

## Project Outcome

This implementation helped me understand how Retrieval-Augmented Generation (RAG), vector databases, tools and conversation memory can be combined to build a
