# Day 6 – Intent Routing AI Agent

## Brilliants Coaching Center

### Overview
This project implements an intent-based AI agent workflow for Brilliants Coaching Center using LangGraph and Groq. The workflow identifies a student's intent and routes the message to the appropriate agent.

### Technologies Used
- Python
- Google Colab
- LangChain
- LangGraph
- Groq LLM (`openai/gpt-oss-20b`)
- Pydantic

### Workflow

The system classifies incoming messages into three categories:

- **Admission** – Students who want to join or register for a course.
- **FAQ** – Students asking about courses, fees, schedules, policies or center information.
- **Other** – Greetings and unrelated messages.

### Architecture

```mermaid
flowchart TD
    A[Student Message] --> B[Intent Classifier]
    B --> C{Detected Intent}
    C -->|Admission| D[Admission Agent]
    C -->|FAQ| E[FAQ Agent]
    C -->|Other| F[Welcome Response]
    D --> G[Response]
    E --> G
    F --> G
```

### Features Implemented
- Structured intent classification using Pydantic.
- Three intent categories: Admission, FAQ and Other.
- Separate agents for admission enquiries and FAQs.
- FAQ agent uses the Day 5 `search_faq` retrieval tool.
- Conditional routing using LangGraph.
- Graph visualization using Mermaid.
- Workflow testing using `graph.invoke()`.
- Streaming execution updates using `graph.stream()`.

### How It Works
1. A student submits a message.
2. The classifier identifies the message intent.
3. LangGraph routes the message to the corresponding node.
4. The appropriate agent generates a response.
5. The response is returned to the student.

### Sample Test Cases

| Student Message | Expected Intent |
|---|---|
| What courses do you offer? | FAQ |
| I want to join your coaching center. | Admission |
| Good morning! | Other |
| What are your course fees? | FAQ |
| I want to enroll for Mathematics. | Admission |

### Outcome
Built an intent-routing AI agent workflow that separates admission enquiries, FAQ questions and general messages into dedicated processing paths using LangGraph.
