# Impactree ESG Intelligence Platform

### Autonomous Multi-Agent AI for ESG Reporting

An AI-powered ESG intelligence platform designed to extract sustainability information from documents, map evidence to ESG questions, retrieve supporting records, calculate greenhouse gas emissions, identify conflicting evidence, and generate structured ESG reports.

## Project Overview

The platform uses a modular, multi-agent architecture to support an ESG reporting workflow. It combines document processing, hybrid Retrieval-Augmented Generation (RAG), web research, deterministic emissions calculations, compliance evidence checks, and verification.

## Key Features

- **Multi-Agent Architecture:** Registry of 12 specialized agents with status tracking and execution logs.
- **Document Extraction:** Extracts information from PDF, Excel and Word documents.
- **ESG Evidence Mapping:** Uses TF-IDF word and character similarity to map questions to relevant evidence.
- **Hybrid RAG:** Combines semantic retrieval and keyword similarity using ChromaDB.
- **Web Research:** Searches ESG-related sources using Tavily.
- **Web Scraping:** Retrieves webpage content with robots.txt checks and request delays.
- **Emissions Calculation:** Deterministic Scope 1, Scope 2 and Scope 3 calculation support using traceable emission factors.
- **Compliance Evidence Review:** Identifies available or missing evidence without automatically declaring non-compliance.
- **Verification:** Detects conflicting numerical evidence for review.
- **Report Generation:** Generates structured ESG sustainability reports.
- **REST API:** FastAPI endpoints with interactive Swagger documentation.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Document Processing | PyMuPDF, pandas, openpyxl, python-docx |
| RAG | ChromaDB, Sentence Transformers |
| Similarity Matching | Scikit-learn, TF-IDF |
| Web Research | Tavily API, Requests, BeautifulSoup |
| Data Validation | Pydantic |
| API Testing | FastAPI Swagger UI |

## Architecture

```text
                 User / ESG Documents
                         |
                         v
                   FastAPI Backend
                         |
                         v
                  Agent Orchestrator
                         |
                         v
                    Agent Registry
                         |
       +-----------------+-----------------+
       |                 |                 |
       v                 v                 v
 Document            ESG Mapping       Web Research
 Extraction              |             & Scraping
       |                 v                 |
       +------------> Hybrid RAG <---------+
                         |
             +-----------+-----------+
             |           |           |
             v           v           v
         Emissions   Compliance   Verification
         Calculation   Review       Checks
             |           |           |
             +-----------+-----------+
                         |
                         v
                  Report Generation
                         |
                         v
                   ESG Report
```

## Project Structure

```text
impactree-esg-platform/
├── agents/
│   ├── orchestrator.py
│   ├── planner.py
│   ├── registry.py
│   ├── agent_setup.py
│   └── specialized agent modules
├── services/
│   ├── document_processor.py
│   ├── evidence_service.py
│   ├── rag_service.py
│   ├── emissions_calculator.py
│   ├── emission_factor_registry.py
│   ├── compliance_service.py
│   ├── verification_service.py
│   └── web_research_service.py
├── models/
├── uploads/
├── database/
├── main.py
├── requirements.txt
├── .env
└── README.md
```

## Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/Kesh14-git/Impactree-esg-intelligence-platform.git
cd Impactree-esg-intelligence-platform
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Windows PowerShell**
```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
TAVILY_API_KEY=your_tavily_api_key
```

Keep API keys private. Do not commit `.env` to GitHub.

### 5. Run the application

```bash
uvicorn main:app
```

### 6. Open API documentation

Visit:

http://127.0.0.1:8000/docs

## API Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | Root endpoint |
| `/health` | GET | Application health |
| `/agents` | GET | List registered agents |
| `/agents/{agent_name}` | GET | Agent details |
| `/logs` | GET | Execution logs |
| `/documents/upload` | POST | Upload and extract documents |
| `/questionnaire/map` | POST | Map ESG questions to evidence |
| `/rag/search` | GET | Hybrid evidence retrieval |
| `/compliance/check` | POST | Review evidence availability |
| `/verification/check` | POST | Detect conflicting evidence |
| `/calculations/emissions` | POST | Calculate emissions |
| `/emission-factors` | GET/POST | Manage emission factors |
| `/calculations/emissions/registered` | POST | Calculate using registered factors |
| `/reports/generate` | GET | Generate ESG report |

## Testing

The application was tested using sample ESG workbook data containing water consumption, renewable electricity, waste, employee headcount and energy consumption records.

Verified test cases include:

- Excel extraction and evidence indexing.
- ESG questionnaire matching.
- Hybrid semantic and keyword retrieval.
- Compliance evidence availability checks.
- Verification of conflicting evidence.
- Scope 1 diesel emissions calculation.
- ESG report generation.
- Tavily web search and webpage scraping.

Illustrative emissions test: 1,000 litres of diesel × 2.68 kg CO₂e/litre = 2,680 kg CO₂e (2.68 tonnes CO₂e). This factor is for testing only and is not an official emission factor.

## Current Limitations

- OCR for scanned documents is not yet implemented.
- Evidence and execution logs are currently maintained in application memory.
- Full automated execution of all 12 agents is not yet implemented; the orchestrator currently creates a workflow plan.
- Compliance conclusions require framework-specific applicability and materiality assessment.
- Emission factors must be verified against authoritative sources before real-world reporting.
- Advanced dashboard, approval workflow and production deployment remain future enhancements.

## Future Enhancements

- OCR support for scanned documents.
- Persistent evidence and audit-log storage.
- Full autonomous agent orchestration.
- Expanded ESG framework mapping.
- Interactive monitoring dashboard.
- Human approval and audit workflows.
- Docker-based deployment.

## Author

Keshika D 
Artificial Intelligence and Data Science  
St. Joseph's College of Engineering  
2027 Batch



Developed as an individual internship assignment for Impactree Data Technologies Pvt. Ltd.