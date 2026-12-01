# Clearing — AI-Powered Mental Health Chatbot with Sentiment and Risk Analysis

## 1. Project Overview

**Clearing** is an AI-powered mental health support and self-reflection platform designed to help users express their thoughts, understand emotional patterns, and access supportive wellbeing activities.

The system combines conversational AI, transformer-based emotion classification, sentiment analysis, rule-based distress-risk analysis, and personal wellbeing features. These include mood tracking, journaling, wellbeing assessments, activity management, yoga-related functionality, and reports.

Clearing follows a modular frontend-backend architecture. The frontend is developed using HTML, CSS, and JavaScript. The backend uses Python and FastAPI, with SQLAlchemy for database operations. Locally stored transformer models support emotion and sentiment analysis.

The platform is designed as a supportive digital wellbeing tool. It is not a medical device and does not provide clinical diagnoses or replace professional mental healthcare.

## 2. Key Features

### 2.1 AI-Powered Chatbot

- Conversational mental health support.
- LLM integration through a dedicated backend AI module.
- Prompt management for conversational responses.
- Conversation creation, retrieval, and history management.
- Message-level emotion and distress-risk analysis.
- Persistent storage of message-analysis information.

### 2.2 Emotion Detection

Clearing uses a transformer-based emotion-classification system built around a **25-emotion RoBERTa ensemble**.

The supported emotion categories are:

1. Admiration
2. Amusement
3. Anger
4. Annoyance
5. Approval
6. Caring
7. Confusion
8. Curiosity
9. Desire
10. Disappointment
11. Disapproval
12. Disgust
13. Embarrassment
14. Excitement
15. Fear
16. Gratitude
17. Joy
18. Love
19. Nervousness
20. Neutral
21. Optimism
22. Realization
23. Remorse
24. Sadness
25. Surprise

The implementation uses three model checkpoints (`m0`, `m1`, and `m2`). Their sigmoid probability outputs are combined through an ensemble approach. Per-label thresholds are applied to identify detected emotions, with a highest-probability fallback when necessary.

The service can return the primary emotion, confidence, detected emotions, top predictions, and related probability information.

The model's confidence score is not equivalent to classification accuracy.

### 2.3 Sentiment Analysis

Clearing uses the transformer checkpoint:

`cardiffnlp/twitter-roberta-base-sentiment-latest`

The sentiment component supports three categories:

- Positive
- Neutral
- Negative

The model is loaded from a local model directory. Sentiment information contributes to the wider wellbeing-analysis pipeline, including the analysis of available journal and chatbot text.

### 2.4 Distress-Risk Analysis

A dedicated risk-analysis service evaluates emotion-related distress indicators.

The message-level analysis considers:

- Detected high-distress emotions.
- Detected moderate-distress emotions.
- Emotion confidence and probability values.
- Combinations of distress-related emotions.
- Configured thresholds and risk rules.

The service produces supportive indicators such as:

- Risk level.
- Elevated-risk indicator.
- Risk flags.
- Distress score.
- High- and moderate-distress emotion information.

The distress score is derived from emotion probabilities. It is **not a calibrated probability of self-harm or an emergency prediction**.

The analysis is heuristic and non-clinical. It should not be interpreted as a validated clinical risk assessment.

### 2.5 Persistent Message-Analysis History

Emotion and distress-risk analysis results can be stored for later retrieval.

The `MessageAnalysis` database model stores information such as:

- Related message identifier.
- Source type and source identifier.
- Detected emotions.
- Risk level and elevated-risk indicator.
- Risk flags.
- Distress score.
- Model identifier.
- Creation timestamp.

This allows analysis information from supported sources, including chat and journal entries, to contribute to subsequent wellbeing assessments.

### 2.6 Wellbeing Assessment

The wellbeing assessment pipeline brings together available user wellbeing information.

Depending on user consent and data availability, the assessment can consider:

- Mood history.
- Emotion-analysis history.
- Journal entries and their analysis.
- Chat messages and their analysis.
- Sentiment-analysis results.
- Stored message-level distress-risk history.

The assessment service collects and aggregates available information, identifies patterns and contributing signals, and generates supportive recommendations.

It also reports source coverage so that the availability of different data sources can be understood.

Assessment classifications such as `insufficient_data`, `no_clear_concerning_pattern`, `signals_to_review`, and `elevated_signals` are application-defined indicators, not clinical diagnoses.

### 2.7 Mood Tracking

- Mood-entry management.
- Retrieval and deletion of mood records.
- Historical mood information.
- Mood data used in wellbeing assessments.

### 2.8 Journaling

- Journal-entry creation, retrieval, updating, and deletion.
- Journal-related emotion analysis.
- Consent-aware wellbeing-analysis processing.
- Storage of supported journal analysis and distress indicators.
- Journal history used by the wellbeing assessment pipeline.

### 2.9 Yoga and Wellbeing Activities

The project includes a separate yoga-related integration containing:

- Yoga API functionality.
- Individual pose-logic modules.
- Pose image resources.
- Pose landmark information.
- Yoga session database records.
- Yoga similarity-log records.

The main application serves yoga pose resources through the `/yoga-poses` static resource mount.

The available pose resources include bridge, cat, cobra, downward-facing dog, mountain, pigeon, tree, and warrior variations, among others.

### 2.10 Reports and Insights

- Wellbeing report generation.
- PDF report service.
- Historical wellbeing information.
- Assessment findings and recommendations.
- Visual summaries of available wellbeing data.

### 2.11 Authentication and User Settings

- User registration and login.
- Password hashing using Argon2.
- JWT-based authentication.
- Authenticated user information.
- User preferences for emotion visibility and wellbeing analysis.
- Consent-aware processing of wellbeing information.

### 2.12 Support

- Dedicated support API module.
- Support-related functionality.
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
              +------------+-------------+
              |            |             |
              v            v             v
          API ROUTERS   SERVICES     AI MODULES
              |            |             |
              |            |             +--- LLM Integration
              |            |             +--- Prompt Management
              |            |
              |            +---------------- Emotion Analysis
              |            +---------------- Sentiment Analysis
              |            +---------------- Distress-Risk Analysis
              |            +---------------- Wellbeing Assessment
              |            +---------------- Journal Analysis
              |            +---------------- Report Generation
              |
              v
        SQLALCHEMY ORM
              |
              v
           DATABASE

       Additional integration:
       Yoga API + Pose Logic + Pose Assets
```

### 3.1 Frontend Architecture

The frontend uses:

- HTML5 for page structure.
- CSS3 for styling and responsive presentation.
- JavaScript for application logic and API communication.

The frontend communicates with the backend through HTTP API requests.

### 3.2 Backend Architecture

The backend is divided into modular components:

| Directory | Responsibility |
|---|---|
| `api/` | HTTP endpoints and request handling |
| `services/` | Application logic, analysis, and processing |
| `models/` | SQLAlchemy database models |
| `schemas/` | Request and response validation |
| `core/` | Configuration and shared application functionality |
| `db/` | Database connection and base configuration |
| `ai/` | LLM integration and prompt management |
| `yoga/` | Yoga API, pose logic, and pose resources |

FastAPI registers the API routers, while SQLAlchemy manages database interactions. Database schema changes are also maintained through the project's Alembic migration system.

## 4. Technology Stack

| Component | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, FastAPI |
| ASGI server | Uvicorn |
| Database | SQLite |
| ORM | SQLAlchemy |
| Database migrations | Alembic |
| Authentication | JWT, Argon2 |
| Data validation | Pydantic |
| Emotion classification | RoBERTa-based ensemble |
| Sentiment analysis | Hugging Face Transformers |
| LLM integration | Configurable LLM service |
| API documentation | FastAPI / Swagger UI |
| Testing | Pytest, HTTPX |

## 5. AI and Machine-Learning Components

### 5.1 Emotion Classification Architecture

The emotion service uses a locally stored RoBERTa-based ensemble consisting of three checkpoints:

- `m0`
- `m1`
- `m2`

Each checkpoint processes the input text and produces sigmoid-based emotion probabilities. The service combines the probability outputs and applies per-emotion thresholds to determine the detected emotion categories.

The resulting analysis includes a primary emotion, confidence information, detected emotions, and top predictions.

The active model directory is:

```text
backend/
└── models/
    └── emotion_model_25/
        ├── m0/
        ├── m1/
        ├── m2/
        ├── tokenizer/
        ├── labels.json
        └── thresholds.json
```

The exact files within each checkpoint are maintained in the local model directory.

### 5.2 Sentiment Analysis Architecture

The sentiment service uses the checkpoint:

`cardiffnlp/twitter-roberta-base-sentiment-latest`

The service loads its tokenizer and sequence-classification model from the local sentiment-model directory.

The sentiment output provides positive, neutral, or negative classification information. These results are used as one of the inputs to the broader wellbeing assessment process.

The sentiment model is stored separately from the emotion-classification ensemble.

### 5.3 Distress-Risk Analysis Logic

The message-level distress-risk service uses configured emotion groups and threshold-based rules.

The implementation distinguishes between high-distress and moderate-distress emotion categories.

The configured thresholds include:

| Parameter | Value |
|---|---:|
| High-distress confidence threshold | 0.70 |
| Fallback high-distress probability | 0.45 |
| Moderate-distress escalation threshold | 0.50 |
| Negative sentiment threshold | 60.0 |

The message-level service evaluates detected emotion probabilities and applies its rules to produce a risk level, elevated indicator, risk flags, and distress score.

The assessment-level risk analysis is a separate stage. It examines aggregated wellbeing information, including available stored risk history, rather than treating a single message result as a complete assessment.

These thresholds are implementation parameters, not clinically validated cut-offs.

### 5.4 LLM Integration

The backend contains a dedicated AI module:

```text
app/ai/
├── llm.py
└── prompts.py
```

These modules provide the LLM integration and prompt-management layer for conversational responses.

The actual LLM provider, model, credentials, and service configuration depend on the application's environment and configuration. They should be verified before documenting a specific LLM model name.

## 6. Persistent Risk History and Wellbeing Integration

A key part of the current implementation is the connection between message-level analysis and the wider wellbeing assessment pipeline.

### 6.1 Message-Analysis Storage

The `MessageAnalysis` model stores analysis records associated with supported source types.

Stored information includes the detected emotion data, risk indicators, distress score, model identifier, and timestamps.

This makes it possible to retrieve previously generated analysis results instead of relying only on the current message.

### 6.2 Chat Integration

When supported chat messages are processed, the backend performs emotion and distress-risk analysis.

The analysis results are stored alongside the relevant message information through the application's database models and conversation services.

Conversation retrieval can include the associated analysis information so that the frontend can display the available emotion and risk indicators.

### 6.3 Journal Integration

Journal analysis is consent-aware. The journal analysis service checks the user's wellbeing-analysis preference before processing entries for this purpose.

Supported journal analysis results are stored and can be retrieved as part of the user's wellbeing history.

### 6.4 Wellbeing Assessment Integration

The wellbeing assessment service collects stored chat and journal risk history when wellbeing consent is enabled.

It aggregates information such as:

- Total stored analysis records.
- Distribution by source type.
- Risk-level distribution.
- Elevated-risk record count.
- Frequency of risk flags.
- Average distress score.
- Maximum distress score.

The assessment combines these results with other available wellbeing information to produce findings, detected signals, safety indicators, source coverage, and recommendations.

The number of chat messages, journal entries, emotion records, sentiment analyses, and risk-history records represent different types of data. They should not be added together as if they were independent observations.

## 7. Yoga Integration

The yoga component is organized separately from the primary API and service modules.

It includes:

- Yoga API integration.
- Individual pose-logic modules.
- Pose image resources.
- Pose landmark information.
- Yoga session records.
- Yoga similarity logs.

The main FastAPI application serves pose assets through the `/yoga-poses` static resource mount.

The available pose resources include bridge, cat, cobra, downward-facing dog, mountain, pigeon, tree, and warrior variations, among others.

The yoga functionality is an additional wellbeing component and is maintained separately from the main emotion and sentiment classification pipeline.

## 8. Database Architecture

SQLAlchemy is used as the ORM for database operations, with SQLite as the configured database.

The application maintains models for user information, conversations, messages, emotional analysis, mood tracking, journal entries, activities, wellbeing assessments, and yoga-related records.

Important model modules include:

| Model / module | Purpose |
|---|---|
| `user.py` | User information |
| `conversation.py` | Conversation records |
| `emotion_log.py` | Emotion-related records |
| `message_analysis.py` | Persistent message-analysis and distress-risk history |
| `mood.py` | Mood tracking records |
| `journal.py` | Journal entries |
| `activity.py` | Activity records |
| `wellbeing_assessment.py` | Wellbeing assessment records |
| `yoga_session.py` | Yoga session records |
| `yoga_similarity_log.py` | Yoga similarity records |

Database schema changes are maintained using Alembic migrations. The current integrated message-analysis functionality includes a migration for the `message_analyses` table.

## 9. Backend API Modules

The backend registers API modules for the application's major features.

| API module | Responsibility |
|---|---|
| `auth.py` | Registration, login, and user authentication |
| `chat.py` | Chat requests and responses |
| `conversations.py` | Conversation management and history |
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

### 9.1 Emotion Analysis Endpoint

**Method:** POST

**Endpoint:** `/api/emotion/analyze`

Example request:

```json
{
  "text": "I am worried about my exams and feel overwhelmed."
}
```

The endpoint provides emotion-analysis information and associated distress-risk information according to the configured API response schema.

The response may include the primary emotion, confidence, detected emotions, model information, and risk-related indicators.

The exact response structure should be checked against the current Pydantic response schema.

## 10. Project Structure

The following is a simplified representation of the repository:

```text
clearing/
│
├── backend/
│   ├── app/
│   │   ├── ai/
│   │   │   ├── llm.py
│   │   │   └── prompts.py
│   │   │
│   │   ├── api/
│   │   │   ├── activities.py
│   │   │   ├── assessments.py
│   │   │   ├── auth.py
│   │   │   ├── chat.py
│   │   │   ├── conversations.py
│   │   │   ├── emotion.py
│   │   │   ├── health.py
│   │   │   ├── journal.py
│   │   │   ├── moods.py
│   │   │   ├── reports.py
│   │   │   ├── settings.py
│   │   │   ├── support.py
│   │   │   └── yoga.py
│   │   │
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── yoga/
│   │       ├── api/
│   │       ├── logic/
│   │       └── Poses/
│   │
│   ├── alembic/
│   │   └── versions/
│   ├── tests/
│   ├── models/                 # Locally supplied model files
│   ├── requirements.txt
│   ├── .env.example
│   └── README.md
│
├── css/
├── js/
│
├── activities.html
├── chat.html
├── dashboard.html
├── insights.html
├── journal.html
├── mood.html
├── support.html
├── yoga.html
├── index.html
└── README.md
```

This structure is representative rather than exhaustive. Additional configuration files, services, schemas, static resources, and frontend assets are maintained in their respective directories.

## 11. Installation and Configuration

### 11.1 Prerequisites

- Python 3.12 or another version supported by the project's dependencies.
- Git.
- A compatible web browser.
- Access to the required local machine-learning model files.
- An operational LLM service if the configured chatbot depends on an external or separately hosted LLM.

### 11.2 Clone the Repository

```powershell
git clone https://github.com/vaishnavichaubey06/clearing-mental-health-chatbot.git

cd clearing
```

### 11.3 Create and Activate a Virtual Environment

```powershell
cd backend

python -m venv .venv
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 11.4 Install Backend Dependencies

```powershell
python -m pip install --upgrade pip

pip install -r requirements.txt
```

The locally stored transformer models also require compatible versions of PyTorch, Transformers, Tokenizers, and Safetensors.

The exact compatible dependency versions should be taken from the project's tested environment and dependency configuration.

### 11.5 Configure Environment Variables

Create a local `.env` file using `.env.example` as a reference.

Configure the required database, authentication, CORS, and LLM settings according to the project's configuration.

Do not commit real API keys, passwords, database credentials, or authentication secrets.

## 12. Machine-Learning Model Setup

The application uses locally stored machine-learning model files.

The expected model directories are:

```text
backend/
└── models/
    ├── emotion_model_25/
    │   ├── m0/
    │   ├── m1/
    │   ├── m2/
    │   ├── tokenizer/
    │   ├── labels.json
    │   └── thresholds.json
    │
    └── sentiment_model/
        ├── config.json
        ├── model weights
        ├── tokenizer files
        └── other required model files
```

The emotion service uses the `emotion_model_25` directory. The sentiment service uses the local `sentiment_model` directory.

**Important model-management note:**

Large model-weight files are excluded from the normal Git repository to avoid uploading large binaries to GitHub.

Therefore, cloning the repository alone is not sufficient to run the local emotion and sentiment models. The required model files must be obtained separately and placed in the expected directories.

The model files should match the model-loading configuration used by the backend. The application should not be assumed to download all required weights automatically at runtime.

## 13. Running the Application

### 13.1 Start the Backend

Open a terminal in the project directory:

```powershell
cd backend

.\.venv\Scripts\Activate.ps1

python -m uvicorn app.main:app --reload --port 8000
```

FastAPI's Swagger documentation is available at:

`http://127.0.0.1:8000/docs`

### 13.2 Start the Frontend

Open another terminal in the project root:

```powershell
python -m http.server 3002
```

Open the frontend at:

`http://127.0.0.1:3002`

Ensure that the frontend API configuration, backend environment variables, local model directories, database configuration, and required LLM service are set up correctly.

## 14. Testing and Evaluation

The backend includes an automated test suite using Pytest.

Run the tests from the backend directory:

```powershell
python -m pytest -v
```

A previously recorded test run for the integrated implementation reported:

**17 passed, 2 warnings.**

The result represents a local automated test run. It does not establish complete end-to-end correctness or clinical validity.

Additional evaluation should include:

- Authentication and authorization testing.
- Chat API integration testing.
- Emotion-classification testing using labelled data.
- Sentiment-analysis testing using labelled data.
- Distress-risk rule testing.
- Journal and mood-management testing.
- Wellbeing assessment testing.
- Yoga integration testing.
- Report-generation testing.
- Frontend-backend integration testing.
- Deployment and model-loading verification.

Quantitative evaluation using suitable labelled datasets is necessary before reporting emotion or sentiment model accuracy, precision, recall, F1-score, or other performance metrics.

## 15. Security and Privacy

Security and privacy considerations include:

- Password hashing using Argon2.
- JWT-based authentication.
- Environment-based configuration.
- Exclusion of secrets from version control.
- User-specific data access.
- Consent-aware wellbeing-analysis processing.
- Database and user-data protection.

Before production deployment, additional security testing should be performed for authentication, authorization, input validation, CORS configuration, data protection, dependency vulnerabilities, and error handling.

Users should avoid submitting sensitive personal information unless the application has appropriate safeguards.

## 16. Limitations and Future Scope

Potential future improvements include:

1. Quantitative evaluation of the 25-emotion ensemble using labelled datasets.
2. Quantitative evaluation of sentiment classification.
3. Further validation and calibration of distress-risk rules.
4. Improved conversational response quality.
5. More comprehensive automated integration and end-to-end tests.
6. Additional privacy and security validation.
7. Improved deployment and model-management procedures.
8. Further enhancement of yoga recommendations and pose analysis.
9. Evaluation of the system with appropriate usability and wellbeing measures.

## 17. Disclaimer

Clearing is designed as a supportive mental health reflection and wellbeing platform.

It is not a substitute for professional mental healthcare, clinical assessment, diagnosis, or emergency services. Its AI-generated responses, emotion classifications, sentiment outputs, and distress-risk indicators should not be treated as medical advice or validated clinical predictions.
