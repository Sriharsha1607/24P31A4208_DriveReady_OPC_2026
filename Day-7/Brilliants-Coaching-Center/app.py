# app.py

import uuid

from langgraph.types import Command
from graph import graph


print("=" * 55)
print("     BRILLIANT'S COACHING CENTER")
print("         AI STUDENT SUPPORT")
print("=" * 55)

while True:

    message = input("\nStudent/Parent enquiry (or 'quit'): ").strip()

    if message.lower() == "quit":
        print("AI Workforce closed.")
        break

    if not message:
        print("Please enter an enquiry.")
        continue

    config = {
        "configurable": {
            "thread_id": str(uuid.uuid4())
        }
    }

    try:

        result = graph.invoke(
            {"message": message},
            config
        )

        # Human approval hand-off
        if "__interrupt__" in result:

            enquiry = result["__interrupt__"][0].value["enquiry"]

            print("\n" + "=" * 45)
            print("         OWNER APPROVAL REQUIRED")
            print("=" * 45)

            print(f"Student   : {enquiry['student_name']}")
            print(f"Class     : {enquiry['class_name']}")
            print(f"Subject   : {enquiry['subject']}")
            print(f"Contact   : {enquiry['contact']}")
            print(f"Type      : {enquiry['enquiry_type']}")
            print(f"Message   : {enquiry['message']}")

            print("=" * 45)

            answer = input("Approve this enquiry? (yes/no): ").strip()

            result = graph.invoke(
                Command(resume=answer),
                config
            )

        print("\nAI Workforce:", result["reply"])

    except Exception as e:

        print("\nAI Workforce: Unable to process this enquiry.")
        print("Error:", e)