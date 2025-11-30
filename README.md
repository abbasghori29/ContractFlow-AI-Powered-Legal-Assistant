# ContractFlow: AI-Powered Legal Assistant

> Intelligent Contract Analysis Platform powered by Google Gemini AI

A modern, full-stack contract analysis application that helps users analyze, understand, and modify legal contracts using advanced AI. Built with FastAPI backend and a sleek dark-themed UI.

![Home Screen](SS/home-screen-with-chat-area.png)

## Features

### Authentication
Secure user authentication with a beautiful dark-themed login/signup interface.

![Login Screen](SS/login.png)

### Contract Analysis
Upload PDF contracts or paste text directly. The AI analyzes and identifies:
- Critical risks and red flags
- Financial obligations and terms
- Legal liabilities and responsibilities
- Termination and renewal terms
- Key obligations and requirements
- Actionable recommendations

![Contract Analysis](SS/contract-analysis.png)

### Contract Generation and Modification
Reply to any analysis to request modifications:
- Add new clauses (e.g., "Add a breach of trust clause")
- Modify existing clauses
- Get the complete updated contract with changes marked
- Full version history and branching support

![Contract Generation](SS/contract-generation.png)

### Chat-Style Interface
- Modern, intuitive chat interface
- Thread-based conversation management
- Reply to specific messages for context-aware responses
- PDF attachment support with custom prompts
- Auto-generated thread titles

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy, PostgreSQL
- **AI**: Google Gemini 2.5 Pro
- **Frontend**: Vanilla HTML/CSS/JavaScript
- **Authentication**: JWT tokens
- **PDF Processing**: PyPDF2, pdfplumber

## Quick Start

### 1. Clone and Install Dependencies

```bash
git clone <repository-url>
cd GenAI-project
pip install -r requirements.txt
```

### 2. Database Setup

Create a PostgreSQL database:

```sql
CREATE DATABASE "contract-bot";
```

### 3. Environment Variables

Create a `.env` file:

```env
GOOGLE_API_KEY=your_google_api_key_here
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/contract-bot
SECRET_KEY=your_secret_key_here
```

### 4. Run Migrations

```bash
alembic upgrade head
```

### 5. Start the Server

```bash
python main.py
```

Visit: http://localhost:8002

## Project Structure

```
.
├── app/
│   ├── api/v1/              # API routes
│   │   ├── auth.py          # Authentication endpoints
│   │   ├── threads.py       # Thread management
│   │   ├── versions.py      # Version/message endpoints
│   │   └── users.py         # User management
│   ├── core/                # Core configuration
│   │   ├── config.py        # App settings
│   │   ├── database.py      # Database setup
│   │   └── security.py      # JWT and password hashing
│   ├── models/              # SQLAlchemy models
│   ├── repositories/        # Data access layer
│   ├── schemas/             # Pydantic schemas
│   └── services/            # Business logic
│       ├── contract_service.py      # AI analysis
│       ├── version_service.py       # Version management
│       └── thread_title_service.py  # Auto title generation
├── static/
│   ├── auth.html            # Login/Signup page
│   └── chat.html            # Main chat interface
├── alembic/                 # Database migrations
├── main.py                  # Application entry point
└── requirements.txt
```

## API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/signup` | Create new account |
| POST | `/api/v1/auth/login` | Login and get JWT token |

### Threads
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/threads` | Get user's threads |
| POST | `/api/v1/threads` | Create new thread |
| POST | `/api/v1/threads/{id}/generate-title` | Auto-generate title |

### Versions (Messages)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/threads/{id}/versions` | Get all messages |
| POST | `/api/v1/threads/{id}/versions` | Send text message |
| POST | `/api/v1/threads/{id}/versions/upload` | Upload PDF |
| POST | `/api/v1/threads/{id}/versions/{vid}/reply` | Reply to message |
| GET | `/api/v1/threads/versions/{id}/download` | Download analysis |

## Usage Guide

### Analyzing a Contract

1. **Upload PDF**: Click the attach button and select your contract PDF
2. **Add Instructions** (optional): Type specific instructions like "Focus on liability clauses"
3. **Get Analysis**: Receive comprehensive risk analysis with recommendations

### Modifying a Contract

1. **Reply to Analysis**: Click the "Reply" button on any AI response
2. **Request Changes**: Type your modification (e.g., "Add a confidentiality clause")
3. **Get Updated Contract**: Receive the complete contract with changes marked as [NEW] or [MODIFIED]

### Version Control

- Every message creates a new version
- Reply to any previous version to branch
- Full history maintained for audit trails

## UI Features

- Dark Theme: Easy on the eyes, professional appearance
- Responsive Design: Works on desktop and tablet
- Real-time Feedback: Typing indicators, loading states
- Keyboard Shortcuts: Enter to send, Shift+Enter for new line

## Evaluation Metrics

The system has been evaluated using RAGAS (Retrieval Augmented Generation Assessment) metrics to ensure high-quality contract analysis. The evaluation covers various aspects of the AI's performance:

### Overall Metrics Comparison

![Overall Metrics Comparison](ragas_evaluation_results/1_overall_metrics_comparison.png)

### Metric Distributions

![Metric Distributions](ragas_evaluation_results/2_metric_distributions.png)

### Box Plot Comparison

![Box Plot Comparison](ragas_evaluation_results/3_box_plot_comparison.png)

### Metric Correlation Heatmap

![Metric Correlation Heatmap](ragas_evaluation_results/4_metric_correlation_heatmap.png)

### Score Trends

![Score Trends](ragas_evaluation_results/5_score_trends.png)

### Summary Statistics

![Summary Statistics](ragas_evaluation_results/6_summary_statistics_table.png)

### Radar Chart

![Radar Chart](ragas_evaluation_results/7_radar_chart.png)

## API Documentation

Once running, access interactive docs at:
- Swagger UI: http://localhost:8002/docs
- ReDoc: http://localhost:8002/redoc

## Security

- JWT-based authentication
- Password hashing with bcrypt
- Protected API endpoints
- Secure session management


Built with FastAPI and Google Gemini AI
