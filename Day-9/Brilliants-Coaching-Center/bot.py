
import os
import asyncio
import logging

from dotenv import load_dotenv

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

from langgraph.types import Command
from team import graph


load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

OWNER_CHAT_ID = int(os.getenv("OWNER_CHAT_ID", "0"))

# Stores the student chat associated with each pending approval.
pending_approvals = {}


# --------------------------------------------------
# 1. START COMMAND
# --------------------------------------------------

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    await update.message.reply_text(
        "Welcome to Brilliant's Coaching Center! 🎓\n\n"
        "I am your AI coaching assistant.\n"
        "Ask me about admissions, courses, fees and timings."
    )


# --------------------------------------------------
# 2. GET CHAT ID
# --------------------------------------------------

async def myid(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    await update.message.reply_text(
        f"Your chat ID is: {update.effective_chat.id}"
    )


# --------------------------------------------------
# 3. RUN LANGGRAPH WORKFORCE
# --------------------------------------------------

def run_team(message: str, thread_id: str):

    config = {
        "configurable": {
            "thread_id": thread_id,
        },
        "recursion_limit": 15,
    }

    # Clear previous response/approval flags while
    # retaining the student's existing enquiry details.
    input_state = {
        "message": message,
        "reply": "",
        "needs_approval": False,
        "approved": None,
    }

    return graph.invoke(input_state, config)


# --------------------------------------------------
# 4. HANDLE STUDENT MESSAGES
# --------------------------------------------------

async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    student_chat_id = update.effective_chat.id
    thread_id = str(student_chat_id)
    message = update.message.text

    if thread_id in pending_approvals:
        await update.message.reply_text(
            "Your admission enquiry is currently awaiting "
            "the owner's decision. Please wait."
        )
        return

    await update.message.chat.send_action("typing")

    try:
        result = await asyncio.to_thread(
            run_team,
            message,
            thread_id,
        )

        # Check whether LangGraph paused for approval.
        interrupts = result.get("__interrupt__", [])

        if interrupts:

            interrupt_data = interrupts[0].value
            enquiry = interrupt_data.get(
                "enquiry",
                result.get("enquiry", {}),
            )

            pending_approvals[thread_id] = student_chat_id

            details = (
                "🔔 NEW ADMISSION APPROVAL REQUEST\n\n"
                f"Student: {enquiry.get('student_name', 'Not provided')}\n"
                f"Class: {enquiry.get('class_name', 'Not provided')}\n"
                f"Subject: {enquiry.get('subject', 'Not provided')}\n"
                f"Contact: {enquiry.get('contact', 'Not provided')}\n\n"
                f"Enquiry: {enquiry.get('message', '')}\n\n"
                "Please review this enquiry."
            )

            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "✅ Approve",
                        callback_data=f"approve:{thread_id}",
                    ),
                    InlineKeyboardButton(
                        "❌ Decline",
                        callback_data=f"decline:{thread_id}",
                    ),
                ]
            ])

            await context.bot.send_message(
                chat_id=OWNER_CHAT_ID,
                text=details,
                reply_markup=keyboard,
            )

            await update.message.reply_text(
                result.get(
                    "reply",
                    "Your enquiry has been sent to the owner for approval.",
                )
            )

        else:
            await update.message.reply_text(
                result.get(
                    "reply",
                    "I couldn't generate a response. Please try again.",
                )
            )

    except Exception:
        logging.exception("Error processing student message")

        await update.message.reply_text(
            "Sorry, something went wrong while processing "
            "your request. Please try again."
        )


# --------------------------------------------------
# 5. OWNER APPROVAL BUTTONS
# --------------------------------------------------

async def handle_approval(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):

    query = update.callback_query

    await query.answer()

    # Only the configured owner can approve or decline.
    if query.from_user.id != OWNER_CHAT_ID:
        await query.answer(
            "You are not authorised to approve this enquiry.",
            show_alert=True,
        )
        return

    action, thread_id = query.data.split(":", 1)

    student_chat_id = pending_approvals.get(thread_id)

    if student_chat_id is None:
        await query.edit_message_text(
            "This approval request has already been handled "
            "or is no longer available."
        )
        return

    decision = "yes" if action == "approve" else "no"

    config = {
        "configurable": {
            "thread_id": thread_id,
        },
        "recursion_limit": 15,
    }

    try:
        result = await asyncio.to_thread(
            graph.invoke,
            Command(resume=decision),
            config,
        )

        student_reply = result.get(
            "reply",
            "Your admission enquiry has been processed.",
        )

        # Remove the pending request after processing.
        pending_approvals.pop(thread_id, None)

        await context.bot.send_message(
            chat_id=student_chat_id,
            text=student_reply,
        )

        status = (
            "✅ ENQUIRY APPROVED"
            if decision == "yes"
            else "❌ ENQUIRY DECLINED"
        )

        await query.edit_message_text(
            query.message.text + "\n\n" + status
        )

    except Exception:
        logging.exception("Error handling owner approval")

        await query.message.reply_text(
            "Unable to process this decision. "
            "Please check the bot terminal."
        )


# --------------------------------------------------
# 6. MAIN APPLICATION
# --------------------------------------------------

def main():

    token = os.getenv("TELEGRAM_BOT_TOKEN")

    if not token:
        raise ValueError(
            "TELEGRAM_BOT_TOKEN is missing from .env"
        )

    if OWNER_CHAT_ID == 0:
        raise ValueError(
            "OWNER_CHAT_ID is missing from .env"
        )

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myid", myid))

    app.add_handler(
        CallbackQueryHandler(handle_approval)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message,
        )
    )

    print(
        "Brilliant's Coaching Center AI Telegram "
        "Workforce is running..."
    )

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()
