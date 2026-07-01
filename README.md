# AI Airport Helpdesk Assistant with Human Escalation

This project is a prototype for an airport passenger support scenario.

The goal is to help passengers get answers faster and reduce repeated questions at physical service counters. Passengers can ask airport-related questions through a simple web interface. The assistant can answer common questions or escalate sensitive cases to human staff or video concierge support.

---

## 1. Features

- Passenger-facing Streamlit web interface
- FastAPI backend service
- Controlled airport helpdesk agent
- Local airport knowledge base for stable answers
- LightRAG service support for retrieval-based answers
- English and Chinese question support
- Human escalation for sensitive or urgent cases
- Simple analytics and debugging information
- Docker Compose setup for local deployment

---

## 2. Example Questions

The prototype can answer common airport questions such as:

- Where is the taxi stand?
- How do I get to baggage claim?
- Where is the nearest toilet?
- How do I transfer to another terminal?
- 出租车乘车点在哪里？

The system can also detect sensitive cases, for example:

- I lost my passport. What should I do?
- I need medical help.
- I want to make a complaint.
- I need special assistance.

For these cases, the assistant suggests human staff or video concierge support.

---

## 3. System Architecture

```text
Passenger Question
        ↓
Streamlit Frontend
        ↓
FastAPI Backend
        ↓
Controlled Airport Helpdesk Agent
        ↓
Language Detection / Question Classification
        ↓
Escalation Check
        ↓
LightRAG Retrieval or Local Knowledge Base Fallback
        ↓
Passenger-Friendly Answer
        ↓
Human / Video Escalation if needed
```

---

## 4. Technical Approach

The system uses a controlled agent workflow instead of allowing the AI model to answer freely.

When a passenger asks a question, the backend first detects the language and classifies the question category. Then it checks whether the question should be escalated to human staff.

Sensitive or urgent cases are not handled as normal FAQ questions. These cases include:

- Lost passport
- Medical help
- Security concern
- Complaint
- Special assistance request
- Low-confidence answer

For normal airport questions, the system retrieves relevant airport knowledge.

The prototype supports LightRAG as a retrieval service. If LightRAG does not return useful context, the system falls back to a local airport knowledge base. This fallback design makes the demo more stable and ensures that passengers can still receive a useful answer.

The frontend is built with Streamlit. The backend is built with FastAPI. The services are packaged together using Docker Compose, so the full prototype can be started locally with one command.

---

## 5. AI Model / Framework Used

This prototype uses the following frameworks and services:

- Streamlit: frontend web interface
- FastAPI: backend API service
- LightRAG: retrieval-augmented generation service
- Docker Compose: local multi-service deployment
- Local knowledge base: fallback retrieval for stable demo responses
- Optional LLM provider: configured through environment variables
- Optional embedding model: configured through environment variables

The LightRAG service can be connected to an OpenAI-compatible LLM API and an embedding API.

API keys should be stored in local environment files and should not be committed to GitHub.

---

## 6. Setup Instructions

### 6.1 Clone the Repository

```bash
git clone <your-repository-url>
cd airport_ai_agent_helpdesk
```

---

### 6.2 Create Environment Files

Copy the example environment files:

```bash
cp .env.example .env
cp .env.lightrag.example .env.lightrag
```

Then update the values in `.env.lightrag` if you want to use LightRAG with an external LLM or embedding provider.

Do not commit real API keys.

---

### 6.3 Start Docker Desktop

Make sure Docker Desktop is running before starting the project.

---

### 6.4 Start the System with Docker Compose

Run the following command:

```bash
docker compose up --build
```

This command starts the main services:

- Streamlit frontend
- FastAPI backend
- LightRAG service

---

### 6.5 Open the Application

After the services start, open the Streamlit frontend:

```text
http://localhost:8501
```

You can also check the backend health endpoint:

```text
http://localhost:8000/health
```

LightRAG service page:

```text
http://localhost:9621
```

---

### 6.6 Stop the System

To stop all services:

```bash
docker compose down
```

---

## 7. Local Demo Flow

A simple demo flow is:

1. Open the Streamlit app at `http://localhost:8501`
2. Ask: `Where is the taxi stand?`
3. Switch to Chinese and ask: `出租车乘车点在哪里？`
4. Ask: `How do I get to baggage claim?`
5. Ask: `I lost my passport. What should I do?`

The first few questions show normal airport helpdesk support.

The lost passport question shows human escalation.

---

## 8. Project Structure

```text
airport_ai_agent_helpdesk/
├── backend/
│   ├── main.py
│   ├── agent.py
│   ├── escalation.py
│   └── lightrag_client.py
├── data/
│   └── airport_knowledge.json
├── scripts/
│   └── index_lightrag.py
├── tests/
├── streamlit_app.py
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── .env.lightrag.example
└── README.md
```

---

## 9. Notes on Deployment

This project is designed mainly for local Docker deployment.

The full prototype includes multiple services:

- Streamlit frontend
- FastAPI backend
- LightRAG service

Because of this multi-service design, Docker Compose is used to run the full system locally.

A simplified Streamlit-only cloud demo could be created later by using only the local knowledge base fallback mode.

---

## 10. Limitations

This is a prototype, not a production airport system.

Current limitations include:

- Sample airport data only
- No real-time flight data integration
- No real indoor map or live location system
- No real video concierge integration
- No production authentication or monitoring
- Limited multilingual support

In a real deployment, the system could be connected to official airport maps, live flight systems, service counter workflows, and real customer service tools.

---

## 11. Summary

This prototype shows how an AI-powered airport helpdesk assistant can support passengers with common enquiries, reduce repeated counter questions, and escalate sensitive cases to human staff when needed.

The system combines a simple passenger interface, a FastAPI backend, retrieval-based airport knowledge, local fallback logic, and human escalation rules to create a practical airport support prototype.
