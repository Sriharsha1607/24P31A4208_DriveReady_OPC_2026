# Brilliant's Coaching Center – AI-Powered Admission Assistant

## Project Overview

Brilliant's Coaching Center is an AI-powered admission assistance system developed as part of the Drive Ready – AI Agents program.

The system uses multiple AI agents to handle student enquiries, answer frequently asked questions, collect admission details, and request owner approval before saving admission records.

Students interact with the assistant through Telegram, while the coaching center owner can review and approve or reject admission enquiries directly through Telegram.

## Features

- **Telegram Bot:** Provides an interface for students to interact with the coaching center.
- **AI Agent Workforce:** Uses LangGraph to coordinate admissions, marketing, operations, and supervisor agents.
- **FAQ Assistance:** Retrieves coaching center information using ChromaDB.
- **Admission Enquiry Collection:** Collects student name, class, subject, contact details, and enquiry information.
- **Owner Approval:** Sends admission requests to the owner through Telegram inline buttons.
- **Google Sheets Integration:** Stores owner-approved admission enquiries in Google Sheets.
- **CSV Backup:** Maintains a local backup of admission records.
- **Gmail Notifications:** Sends email notifications to the coaching center owner.
- **Asynchronous Execution:** Uses Python async functions and `asyncio.to_thread()` to execute the synchronous LangGraph workflow without blocking Telegram
