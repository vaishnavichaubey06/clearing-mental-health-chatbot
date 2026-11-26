# Clearing — AI-Powered Mental Health Chatbot with Sentiment and Risk Analysis

## 1. Project Overview

**Clearing** is an AI-powered mental health support and self-reflection platform designed to help users express their thoughts, monitor emotional patterns and access supportive wellbeing activities.

The system combines conversational AI, emotion classification, sentiment analysis and risk-analysis components with personal wellbeing features such as mood tracking, journaling, activity management and yoga recommendations.

The application follows a frontend-backend architecture. The frontend is developed using HTML, CSS and JavaScript, while the backend uses Python and FastAPI. SQLAlchemy manages database interactions, and locally stored machine-learning models support emotion and sentiment analysis.

Clearing is intended as a supportive digital wellbeing tool. It is not a medical device and does not provide clinical diagnoses or replace professional mental healthcare.

## 2. Key Features

### 2.1 AI-Powered Chatbot
- Conversational mental health support.
- LLM-based response generation.
- Conversation creation and history management.
- Backend integration through dedicated chat and conversation services.

### 2.2 Emotion Detection
- Transformer-based emotion classification.
- Current implementation supports six emotion categories:
  - Sadness
  - Joy
  - Love
  - Anger
  - Fear
  - Surprise
- Returns a predicted emotion and confidence score.
- Uses a locally stored model.

### 2.3 Sentiment Analysis
- Uses a transformer-based sentiment-analysis model.
- Supports three sentiment categories: positive, neutral and negative.
- Provides sentiment information for the wellbeing-analysis pipeline.

### 2.4 Risk Analysis and Wellbeing Assessment
- Dedicated risk-analysis service.
- Wellbeing assessment data collection and analysis.
- Integration with journal and chatbot-related information.
- Persistent records through dedicated database models.

These components provide supportive indicators and should not be interpreted as clinical diagnoses or validated clinical risk assessments.

### 2.5 Mood Tracking
- Mood entry management.
- Retrieval and deletion of mood records.
- Mood analytics.

### 2.6 Journaling
- Personal journal entry management.
- Journal creation, retrieval, updating and deletion.
- Integration with journal emotion-analysis functionality.

### 2.7 Yoga and Wellbeing Activities
- Yoga-related backend integration.
- Individual pose-logic modules.
- Yoga pose image resources.
- Pose landmark data.
- Yoga session and similarity-log database models.

### 2.8 Reports and Insights
- Wellbeing report generation.
- PDF report service.
- Historical wellbeing information.

### 2.9 Authentication and User Settings
- User registration and login.
- Password hashing using Argon2.
- JWT-based authentication.
- Authenticated user information.
- User preferences for emotion visibility and wellbeing analysis.

### 2.10 Support
- Dedicated support API module.
- Support-location functionality.

## 3. System Architecture

Clearing uses a modular frontend-backend architecture.

```text
                 USER
                   |
                   v
          FRONTEND APPLICATION
          HTML / CSS / JavaScript
                   |
                   v
             API REQUESTS
                   |
                   v
             FASTAPI BACKEND
                   |
        +----------+-----------+
        |          |           |
        v          v           v
    API ROUTERS  SERVICES   AI MODULES
        |          |           |
        |          |           +---- LLM Integration
        |          |           +---- Prompt Management
        |          |
        |          +--------------- Emotion Analysis
        |          +--------------- Sentiment Analysis
        |          +--------------- Risk Analysis
        |          +--------------- Wellbeing Assessment
        |          +--------------- Report Generation
        |
        v
    SQLALCHEMY ORM
        |
        v
      DATABASE

    Additional integration:
    Yoga API + Pose Logic + Pose Assets
```

### Backend Architecture

The backend is organized into separate modules:

- `api/`: HTTP endpoints and request handling.
- `services/`: Application logic and analysis services.
- `models/`: SQLAlchemy database models.
- `schemas/`: Request and response validation.
- `core/`: Configuration and exception handling.
- `db/`: Database connection and base configuration.
- `ai/`: LLM integration and prompt management.
- `yoga/`: Yoga API, pose logic and pose resources.

The FastAPI application registers the API routers and initializes database tables through SQLAlchemy metadata during application startup.

## 4. Technology Stack

| Component | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, FastAPI |
| ASGI Server | Uvicorn |
| Database | SQLite |
| ORM | SQLAlchemy |
| Authentication | JWT, Argon2 |
| Data Validation | Pydantic |
| Emotion Classification | Transformer-based model |
| Sentiment Analysis | Hugging Face Transformers |
| LLM Integration | Configurable LLM service |
| API Documentation | FastAPI / Swagger UI |
| Testing | Pytest, HTTPX |

## 5. AI and Machine Learning Components

### 5.1 Emotion Classification

The current emotion-classification implementation uses a locally stored transformer model.

The model predicts one of six emotion classes:

1. Sadness
2. Joy
3. Love
4. Anger
5. Fear
6. Surprise

The emotion service processes input text and returns the predicted class, confidence score and model information.

The model's confidence score represents the confidence associated with an individual prediction. It should not be confused with overall model accuracy.

### 5.2 Sentiment Analysis

The sentiment-analysis component uses the Hugging Face model:

`cardiffnlp/twitter-roberta-base-sentiment-latest`

It provides three sentiment categories:

- Positive
- Neutral
- Negative

The service is designed to load the model from the local model directory.

### 5.3 LLM Integration

The backend contains a dedicated AI module:

- `app/ai/llm.py`
- `app/ai/prompts.py`

These modules provide the LLM integration and prompt-management layer used by the conversational system.

The actual LLM service and its configuration must be available for chatbot functionality.

### 5.4 Risk Analysis

The project contains a dedicated risk-analysis service and database model.

Relevant implementation files include:

- `app/services/risk_analysis_service.py`
- `app/models/risk_analysis.py`

The risk-analysis component forms part of the wider wellbeing-analysis pipeline. Its outputs should be treated as supportive indicators rather than clinical assessments.

## 6. Yoga Integration

The yoga component is organized separately from the primary API and service modules.

It includes:

- Yoga API integration.
- Individual pose-logic modules.
- Pose image resources.
- Pose landmark information.
- Yoga session records.
- Yoga similarity logs.

The main FastAPI application also serves pose assets through the `/yoga-poses` static resource mount.

The pose resources include bridge, cat, cobra, downward-facing dog, mountain, pigeon, tree and warrior variations, among others.

## 7. Database Architecture

SQLAlchemy is used as the ORM for database operations.

The current model modules include:

| Model | Purpose |
|---|---|
| `user.py` | User information |
| `conversation.py` | Conversation records |
| `emotion_log.py` | Emotion-related records |
| `mood.py` | Mood tracking records |
| `journal.py` | Journal entries |
| `activity.py` | Activity records |
| `risk_analysis.py` | Risk-analysis records |
| `wellbeing_assessment.py` | Wellbeing assessments |
| `yoga_session.py` | Yoga session records |
| `yoga_similarity_log.py` | Yoga similarity records |

Database tables are initialized through SQLAlchemy metadata when the FastAPI application starts.

## 8. Backend API Modules

The backend registers the following API modules:

| API module | Responsibility |
|---|---|
| `auth.py` | Registration, login and user authentication |
| `chat.py` | Chat requests and responses |
| `conversations.py` | Conversation management |
| `emotion.py` | Emotion analysis |
| `health.py` | Health-check endpoint |
| `yoga.py` | Yoga integration |
| `settings.py` | User settings |
| `support.py` | Support functionality |
| `moods.py` | Mood tracking |
| `journal.py` | Journal management |
| `activities.py` | Activity management |
| `reports.py` | Wellbeing reports |
| `assessments.py` | Wellbeing assessments |

The API documentation is available through FastAPI's Swagger interface when the backend is running.

### Emotion Analysis Endpoint

**Method:** POST

**Endpoint:** `/api/emotion/analyze`

Example request:

```json
{
  "text": "I am worried about my exams and feel overwhelmed."
}
```

The endpoint returns emotion-related information, including the predicted emotion, confidence score, model identifier and diagnostic-mode flag.

## 9. Project Structure

```text
clearing/
|
|-- backend/
|   |-- app/
|   |   |-- ai/
|   |   |   |-- llm.py
|   |   |   |-- prompts.py
|   |   |
|   |   |-- api/
|   |   |   |-- activities.py
|   |   |   |-- assessments.py
|   |   |   |-- auth.py
|   |   |   |-- chat.py
|   |   |   |-- conversations.py
|   |   |   |-- emotion.py
|   |   |   |-- health.py
|   |   |   |-- journal.py
|   |   |   |-- moods.py
|   |   |   |-- reports.py
|   |   |   |-- settings.py
|   |   |   |-- support.py
|   |   |   |-- yoga.py
|   |   |
|   |   |-- core/
|   |   |-- db/
|   |  -- models/
|   |  -- schemas/
|   |  -- services/
|   |  -- yoga/
|   |       |-- api/
|   |       |-- logic/
|   |      -- Poses/
|   |
|   |-- tests/
|   |-- requirements.txt
|   |-- .env.example
|   |
|  -- README.md
|
|-- css/
|-- js/
|-- activities.html
|-- chat.html
|-- dashboard.html
|-- insights.html
|-- journal.html
|-- mood.html
|-- support.html
|-- yoga.html
|
|-- index.html
|-- README.md
```

This is a simplified representation of the project structure. Additional frontend pages, configuration files, schemas, services and test resources are maintained in their respective directories.

## 10. Installation and Configuration

### Prerequisites

- Python installed.
- Git.
- A compatible browser.
- Access to the required locally stored machine-learning models.
- An operational LLM service if chatbot responses depend on an external or separately hosted LLM.

### Step 1: Clone the Repository

```powershell
git clone https://github.com/vaishnavichaubey06/clearing-mental-health-chatbot.git

cd clearing
```

### Step 2: Create a Virtual Environment

```powershell
cd backend

python -m venv .venv
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install Backend Dependencies

```powershell
python -m pip install --upgrade pip

pip install -r requirements.txt
```

**Machine-learning dependency note:** The current `requirements.txt` does not list all packages required by the locally loaded transformer models. Install compatible versions of PyTorch, Transformers, Tokenizers and Safetensors according to the project's tested Python environment before running emotion and sentiment analysis.

### Step 4: Configure Environment Variables

Create a local `.env` file using `.env.example` as a reference.

Configure the required database, authentication, CORS and LLM settings according to the project's configuration.

Never commit real API keys, passwords or authentication secrets.

## 11. Machine-Learning Model Setup

The current application expects locally available model files.

The model directories used by the existing implementation are:

```text
backend/
|
|-- models/
|   |-- emotion_model_v2/
|   |   |-- emotion_model_v2/
|   |       |-- config.json
|   |       |-- model.safetensors
|   |       |-- tokenizer.json
|   |       |-- tokenizer_config.json
|   |
|  -- models/
       |-- sentiment_model/
```

The sentiment model directory must contain the required model configuration, tokenizer files and model weights.

**Important:** Model weights are not included in the normal Git repository because of their large file sizes. They must be obtained separately and placed in the expected local directories before running the corresponding analysis services.

The current model-loading implementation uses local model files rather than requiring model downloads at application runtime.

## 12. Running the Application

### Start the Backend

Open a terminal:

```powershell
cd backend

.\.venv\Scripts\Activate.ps1

python -m uvicorn app.main:app --reload --port 8000
```

The API documentation can then be accessed at:

`http://127.0.0.1:8000/docs`

### Start the Frontend

Open another terminal in the project root:

```powershell
python -m http.server 3002
```

Open the frontend at:

`http://127.0.0.1:3002`

Ensure that the frontend API configuration, backend environment variables and required LLM service are configured correctly.

## 13. Testing and Evaluation

The project includes a backend automated test suite using Pytest.

Run the tests from the backend directory:

```powershell
python -m pytest -v
```

A previously recorded local test run reported 17 passing tests in 0.99 seconds. This is a historical result and should not be interpreted as a fresh test result for the current repository version.

Additional evaluation should include:

- Authentication and authorization testing.
- Chat API integration testing.
- Emotion-classification testing.
- Sentiment-analysis testing.
- Risk-analysis validation.
- Journal and mood-management testing.
- Yoga integration testing.
- Report-generation testing.
- Frontend-backend integration testing.

Quantitative model evaluation using labelled datasets is required before reporting overall emotion or sentiment model accuracy.

## 14. Security and Privacy

Security considerations include:

- Password hashing using Argon2.
- JWT-based authentication.
- Environment-based configuration.
- Exclusion of secrets from version control.
- Database and user-data protection.
- Review of API authorization and access controls.

Before deployment, additional security testing should be conducted for authentication, authorization, input validation, CORS configuration, data protection and error handling.

Users should not submit sensitive personal information unless the application has appropriate safeguards.

## 15. Limitations and Future Scope

Potential future improvements include:

1. Expanding the emotion-classification model beyond the current six emotion categories.
2. Quantitative evaluation using labelled emotion and sentiment datasets.
3. Further validation of risk-analysis functionality.
4. Improved conversational response quality.
5. More comprehensive automated integration tests.
6. Additional privacy and security validation.
7. Improved deployment and model-management procedures.
8. Further enhancement of yoga recommendations and pose analysis.

## 16. Disclaimer

Clearing is designed as a supportive mental health reflection and wellbeing platform.

It is not a substitute for professional mental healthcare, clinical assessment, diagnosis or emergency services. Its AI-generated responses and analysis results should not be treated as medical advice.