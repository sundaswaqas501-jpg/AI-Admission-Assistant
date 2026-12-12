


AI Admissions Assistant

An AI-powered admissions assistant built with Python, Streamlit, Groq LLM, SQLite, and Retrieval-Augmented Generation (RAG).

Project Overview

The AI Admissions Assistant helps prospective students get information about courses, fees, admission policies, and consultation bookings.

It uses approved knowledge documents to retrieve relevant information and provides source-based answers.

Key Features

- AI-powered admission question answering
- Retrieval-Augmented Generation (RAG)
- Knowledge document retrieval
- Consultation slot checking
- Booking proposal and confirmation
- Booking status checking
- Inquiry escalation
- SQLite database storage
- Tool activity logging

Technology Stack

- Python
- Streamlit
- Groq LLM
- SQLite
- TF-IDF Retrieval
- Pytest

Project Structure

Admission_Agent/
│
├── agent/
├── knowledge/
├── .env.example
├── .gitignore
├── agent.py
├── app.py
├── database.py
├── retrieval.py
├── tools.py
├── test_tools.py
├── requirements.txt
└── README.md

Installation

1. Clone the repository:

git clone YOUR_GITHUB_REPOSITORY_URL

2. Open the project folder:

cd Admission_Agent

3. Install dependencies:

pip install -r requirements.txt

4. Create your ".env" file using ".env.example" and add your Groq API key.

5. Run the application:

streamlit run app.py

Run Automated Tests

python -m pytest -v test_tools.py

Database

The application uses SQLite for storing student information, consultation slots, bookings, escalations, and tool logs.

Project Track

Aicademy 360 Capstone Project

Track C — Education & Admissions Agent

Security

Never upload your real API key or private environment variables to GitHub.

Project Status

Core application structure and automated tests have been completed. Further verification and deployment are part of the final submission process.
