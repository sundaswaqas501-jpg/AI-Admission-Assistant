# Portfolio evidence

## Resume project entry
**AI Admissions Assistant** | Python, Streamlit, Groq LLM, SQLite, TF-IDF retrieval
- Built a tool-calling AI agent that answers course and admission questions from three documents, shows its sources, and says when information is missing.
- Implemented consultation booking with Python validation, database constraints against double booking, and an explicit Confirm step before any record is saved.
- Tested ten scenarios (normal, failure, prompt injection and data isolation) with automated pytest tests and a documented test matrix, including one failure found and fixed.

## LinkedIn post draft
I just finished my capstone for the Aicademy 360 AI Engineering course: an AI Admissions Assistant.

It answers questions about courses and fees from approved documents, shows which source it used, and helps a student book a consultation. The AI can only propose a booking. Nothing is saved until the student presses Confirm, and Python checks every rule.

The most useful lesson came from testing. One of my ten tests failed because a reply named the wrong student, so I fixed the access logic and documented both results.

Built with Python, Streamlit, Groq, SQLite and TF-IDF search, with help from AI coding assistants. This is a learning project with synthetic data, not a production system.

GitHub: https://github.com/sundaswaqas501-jpg/AI-Admission-Assistant

#AIEngineering #Python #RAG #Capstone
