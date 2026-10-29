# Clearing — AI-Powered Mental Health Support Chatbot

Clearing is an AI-supported mental health reflection platform designed to encourage emotional awareness, self-reflection, and healthy daily habits through conversational support and personal wellness tools.

The project combines a web-based frontend, a FastAPI backend, an LLM-powered chatbot, and an emotion detection model.

**Important:** Clearing is a supportive reflection tool, not a medical device. It does not replace professional mental health care or provide a clinical diagnosis.

## Features

- **AI Chatbot (Talk):** Conversational support through an LLM integration.
- **Emotion Detection:** Text-based emotion prediction using the `emotion_model_v2` model.
- **Authentication:** User registration, login, password hashing, and token-based authentication.
- **Conversation History:** Retrieval of saved conversations and messages.
- **Mood Tracking:** Interface for recording and reviewing moods.
- **Journal:** Personal journaling interface.
- **Small Steps:** Small, actionable activities that encourage healthy habits.
- **Insights:** Interface for viewing personal wellness information.
- **Profile:** User profile and account interface.

Feature availability and backend integration may vary by module. Refer to the current implementation before assuming that every feature is fully operational.

## Technology Stack

### Frontend
- HTML5
- CSS3
- Vanilla JavaScript

### Backend
- Python
- FastAPI
- Uvicorn
- SQLAlchemy
- SQLite
- Argon2 password hashing
- JWT-based authentication

### AI Components
- LLM integration through a local OpenAI-compatible API service
- DistilBERT-based emotion classification
- Hugging Face Transformers model artifacts

## Project Structure

```text
clearing/
├── assets/
├── backend/
│   ├── app/
│   │   ├── ai/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── css/
├── js/
├── index.html
├── login.html
├── signup.html
├── dashboard.html
├── chat.html
├── mood.html
├── journal.html
├── activities.html
├── insights.html
├── profile.html
├── .gitignore
└── README.md
```

The structure above summarizes the main components; consult the repository for the complete file listing.

## Running Locally

### Prerequisites

- Python installed
- VS Code or another code editor
- A local LLM service compatible with the application's configured API, if required by the chatbot
- The project's Python dependencies

### 1. Start the backend

Open a terminal and navigate to the backend directory:

```powershell
cd backend
```

Create and activate a virtual environment if one does not already exist, then install the dependencies:

```powershell
python -m pip install -r requirements.txt
```

Configure the required environment variables using the provided `.env.example` as a reference. Never commit real API keys or secrets.

Start the FastAPI server:

```powershell
python -m uvicorn app.main:app --reload --port 8000
```

Open the API documentation at:

http://127.0.0.1:8000/docs

### 2. Start the frontend

Open a second terminal in the project root:

```powershell
python -m http.server 3002
```

Open the website at:

http://127.0.0.1:3002

Use the frontend and backend configurations appropriate to your local environment. The LLM service must also be running and configured if the chat feature depends on it.

## API Components

The backend includes API modules for:

- Authentication
- Chat
- Conversations
- Emotion analysis
- Health checks

The emotion analysis endpoint is:

`POST /api/emotion/analyze`

Example request:

```json
{
  "text": "I am worried about my exams and feel overwhelmed."
}
```

The endpoint returns a predicted emotion, a confidence score, the model identifier, and a diagnostic-mode flag.

The confidence score for an individual prediction should not be interpreted as the model's overall accuracy.

## Testing

The backend automated test suite was executed locally using:

```powershell
python -m pytest -v
```

**Recorded result:** 17 tests passed in 0.99 seconds.

The tests covered authentication, password security, token validation, chat-service behavior, and the health endpoint.

Additional manual checks demonstrated:

- Successful HTTP responses from the emotion analysis endpoint.
- Successful chat API requests and chatbot responses.
- Retrieval of conversation history through the conversations API.

These are recorded local test results, not a guarantee that every feature is error-free. Overall emotion model accuracy has not been established in this report.

## Security and Privacy

- Never commit `.env` files, API keys, passwords, or authentication secrets.
- Exclude Python virtual environments, caches, local databases, and temporary files from version control.
- Review database contents before sharing any data.
- Do not publish private conversations or personally identifiable information.
- Protect authentication credentials and review authorization rules before deployment.

## Limitations and Future Work

Potential future improvements include:

- Quantitative emotion model evaluation using labelled test data.
- Further validation of emotion and risk analysis.
- More comprehensive frontend and backend integration tests.
- Improved chatbot response quality and formatting.
- Additional privacy, security, and deployment validation.

Only features that are implemented and verified should be described as completed.

## Disclaimer

Clearing provides supportive conversation and self-reflection tools. It is not a substitute for a qualified mental health professional, emergency service, or clinical assessment.
