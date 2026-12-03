
import uuid
import logging

from langgraph.types import Command
from langgraph.errors import GraphRecursionError

from team import graph


# LOGGING
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("team.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

logger = logging.getLogger(__name__)


def display_header():
    print("\n" + "=" * 60)
    print("          BRILLIANT'S COACHING CENTER")
    print("             AI WORKFORCE SYSTEM")
    print("=" * 60)
    print(" Admissions | Marketing | Operations | Supervisor")
    print("-" * 60)


def handle_approval(result, config):

    while "__interrupt__" in result:

        interruption = result["__interrupt__"][0]
        enquiry = interruption.value["enquiry"]

        print("\n" + "=" * 50)
        print("           OWNER APPROVAL REQUIRED")
        print("=" * 50)

        print(f"Student : {enquiry['student_name']}")
        print(f"Class   : {enquiry['class_name']}")
        print(f"Subject : {enquiry['subject']}")
        print(f"Contact : {enquiry['contact']}")
        print(f"Type    : {enquiry['enquiry_type']}")
        print(f"Message : {enquiry['message']}")

        print("=" * 50)

        decision = input(
            "Approve this enquiry? (yes/no): "
        ).strip().lower()

        if decision not in ("yes", "y", "no", "n"):
            print("Please enter yes or no.")
            continue

        result = graph.invoke(
            Command(resume=decision),
            config=config,
        )

    return result


def main():

    display_header()

    print("\nAvailable commands:")
    print("- Student enquiry: Ask about admission, fees or timings")
    print("- Marketing: Owner: Create a promotional post")
    print("- Exit: Type quit")

    # One thread for the entire interactive session.
    session_id = str(uuid.uuid4())

    config = {
        "configurable": {
            "thread_id": session_id
        },
        "recursion_limit": 15,
    }

    # Stores incomplete enquiry details between messages.
    pending_enquiry = {}

    while True:

        message = input(
            "\nEnter your request: "
        ).strip()

        if message.lower() == "quit":
            print("\nAI Workforce closed. Goodbye!")
            break

        if not message:
            print("Please enter a valid request.")
            continue

        # A marketing request should not inherit a
        # previous incomplete admission enquiry.
        if message.lower().startswith("owner:"):
            pending_enquiry = {}

        logger.info("New workforce request received.")

        try:

            result = graph.invoke(
                {
                    "message": message,
                    "enquiry": pending_enquiry,
                    "reply": "",
                    "next": "",
                    "needs_approval": False,
                    "approved": None,
                    "post": "",
                },
                config=config,
            )

            result = handle_approval(result, config)

            print("\n" + "-" * 50)
            print("AI WORKFORCE RESPONSE")
            print("-" * 50)

            print(result.get(
                "reply",
                "Request completed."
            ))

            if result.get("post"):
                print("\nGenerated Marketing Content:")
                print(result["post"])

            print("-" * 50)

            # Keep incomplete enquiries for the next message.
            if result.get("needs_approval"):
                pending_enquiry = {}
            elif result.get("enquiry"):
                pending_enquiry = result["enquiry"]

            logger.info("Workforce request completed.")

        except GraphRecursionError:

            print("Workflow limit reached. Please try again.")
            logger.warning("Workflow recursion limit reached.")

        except Exception:

            print("Unable to process this request.")
            logger.exception("Workforce execution failed.")


if __name__ == "__main__":
    main()
