
import time
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel

from agents.registry import registry
from agents.agent_setup import register_all_agents
from agents.document_extraction_agent import run_document_extraction
from agents.esg_mapping_agent import map_question_to_evidence
from agents.verification_agent import run_verification
from agents.compliance_agent import run_compliance_check
from agents.report_generation_agent import run_report_generation

from services.rag_service import index_evidence, search_evidence
from services.evidence_service import normalize_document_evidence
from services.emissions_calculator import calculate_emissions
from services.emission_factor_registry import (
    register_emission_factor,
    list_emission_factors,
    find_applicable_factor
)

app = FastAPI(
    title="Impactree ESG Intelligence Platform",
    description="AI-powered ESG Sustainability Intelligence Platform",
    version="1.0.0"
)


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Store evidence during application runtime
document_evidence = []
calculation_results = []
compliance_results = []
verification_conflicts = []


# Register all 12 agents
if not registry.list_agents():
    register_all_agents()


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class QuestionnaireRequest(BaseModel):
    question: str


class CalculationRequest(BaseModel):
    activity_data: dict
    emission_factor: dict


# --------------------------------------------------
# HOME AND HEALTH ENDPOINTS
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Impactree ESG Intelligence Platform!",
        "status": "Running Successfully"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Impactree ESG Platform"
    }


# --------------------------------------------------
# AGENT MONITORING ENDPOINTS
# --------------------------------------------------

@app.get("/agents")
def get_all_agents():
    return {
        "total_agents": len(registry.list_agents()),
        "agents": registry.list_agents()
    }


@app.get("/agents/{agent_name}")
def get_agent_details(agent_name: str):
    agent = registry.get_agent(agent_name)

    if agent is None:
        raise HTTPException(
            status_code=404,
            detail=f"Agent '{agent_name}' not found"
        )

    return agent


@app.get("/logs")
def get_execution_logs():
    return {
        "total_logs": len(registry.get_logs()),
        "logs": registry.get_logs()
    }


# --------------------------------------------------
# --------------------------------------------------
# DOCUMENT UPLOAD AND EXTRACTION
# --------------------------------------------------

@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is missing."
        )

    allowed_extensions = [".pdf", ".xlsx", ".docx"]
    extension = Path(file.filename).suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, XLSX and DOCX files are supported."
        )

    saved_filename = f"{uuid4().hex}{extension}"
    file_path = UPLOAD_DIR / saved_filename

    try:
        content = await file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty."
            )

        file_path.write_bytes(content)

        # Step 1: Extract document contents
        result = run_document_extraction(file_path)
        result["original_filename"] = file.filename

        # Step 2: Normalize extracted content into ESG evidence
        evidence_result = normalize_document_evidence(result)

        # Step 3: Store evidence for questionnaire mapping
        document_evidence.extend(evidence_result["evidence"])

        # Step 4: Index evidence in ChromaDB for RAG
        rag_result = index_evidence(
            evidence_result["evidence"]
        )

        return {
            "message": "Document uploaded and processed successfully!",
            "document": result,
            "evidence": evidence_result,
            "rag_indexing": rag_result
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}"
        )

    finally:
        await file.close()


# --------------------------------------------------
# ESG QUESTIONNAIRE MAPPING
# --------------------------------------------------

@app.post("/questionnaire/map")
def map_question(request: QuestionnaireRequest):

    if not document_evidence:
        raise HTTPException(
            status_code=400,
            detail="Please upload an ESG document before mapping questions."
        )

    try:
        result = map_question_to_evidence(
            question=request.question,
            evidence_records=document_evidence
        )

        return result

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Question mapping failed: {str(error)}"
        )

    # --------------------------------------------------
# RAG SEARCH
# --------------------------------------------------

@app.get("/rag/search")
def rag_search(
    question: str,
    year: int = None,
    facility: str = None,
    top_k: int = 5
):
    try:
        result = search_evidence(
            question=question,
            year=year,
            facility=facility,
            top_k=top_k
        )

        return result

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"RAG search failed: {str(error)}"
        )

    # --------------------------------------------------
    # --------------------------------------------------
# COMPLIANCE CHECK
# --------------------------------------------------
@app.post("/compliance/check")
def compliance_check(request: QuestionnaireRequest):

    if not document_evidence:
        raise HTTPException(
            status_code=400,
            detail="Please upload ESG documents before compliance checking."
        )

    try:
        result = run_compliance_check(
            question=request.question,
            evidence_records=document_evidence
        )

        compliance_results.append(result)
        return result

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Compliance check failed: {str(error)}"
        )


# --------------------------------------------------
# ESG EVIDENCE VERIFICATION
# --------------------------------------------------

@app.post("/verification/check")
def verify_uploaded_evidence():

    if not document_evidence:
        raise HTTPException(
            status_code=400,
            detail="Please upload ESG documents before verification."
        )

    try:
        result = run_verification(document_evidence)

        verification_conflicts[:] = result.get("conflicts", [])
        return result

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Verification failed: {str(error)}"
        )


# --------------------------------------------------
# EMISSIONS CALCULATION
# --------------------------------------------------

@app.post("/calculations/emissions")
def calculate_emissions_endpoint(request: CalculationRequest):

    agent_name = "Calculation"
    start_time = time.perf_counter()

    registry.update_status(agent_name, "running")

    try:
        result = calculate_emissions(
            activity_data=request.activity_data,
            emission_factor=request.emission_factor
        )

        duration = (time.perf_counter() - start_time) * 1000

        registry.update_status(agent_name, "completed")

        registry.log_execution(
            agent_name=agent_name,
            status="success",
            input_data={
                "activity_data": request.activity_data,
                "emission_factor": request.emission_factor
            },
            output_data=result,
            duration_ms=round(duration, 2)
        )

        calculation_results.append(result)
        return result

    except Exception as error:

        duration = (time.perf_counter() - start_time) * 1000

        registry.update_status(agent_name, "failed")

        registry.log_execution(
            agent_name=agent_name,
            status="failed",
            input_data={
                "activity_data": request.activity_data
            },
            error=str(error),
            duration_ms=round(duration, 2)
        )

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
# --------------------------------------------------
# EMISSION FACTOR REGISTRY
# --------------------------------------------------

@app.post("/emission-factors")
def create_emission_factor(factor: dict):

    try:
        result = register_emission_factor(factor)

        return {
            "message": "Emission factor registered successfully",
            "factor": result
        }

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@app.get("/emission-factors")
def get_emission_factors():

    factors = list_emission_factors()

    return {
        "total_factors": len(factors),
        "factors": factors
    }


# --------------------------------------------------
# CALCULATE USING A REGISTERED EMISSION FACTOR
# --------------------------------------------------

@app.post("/calculations/emissions/registered")
def calculate_with_registered_factor(request: dict):

    agent_name = "Calculation"
    start_time = time.perf_counter()

    try:
        activity_data = request.get("activity_data", {})
        period_type = request.get("period_type")
        reporting_period = request.get("reporting_period")

        if not period_type or not reporting_period:
            raise ValueError(
                "Period type and reporting period are required."
            )

        if not activity_data:
            raise ValueError("Activity data is required.")

        method = activity_data.get("method")

        registry.update_status(agent_name, "running")

        factor = find_applicable_factor(
            activity=activity_data["activity"],
            scope=activity_data["scope"],
            period_type=period_type,
            reporting_period=reporting_period,
            method=method
        )

        result = calculate_emissions(
            activity_data=activity_data,
            emission_factor=factor
        )

        result["emission_factor_id"] = factor["factor_id"]

        duration = (time.perf_counter() - start_time) * 1000

        registry.update_status(agent_name, "completed")

        registry.log_execution(
            agent_name=agent_name,
            status="success",
            input_data=request,
            output_data=result,
            duration_ms=round(duration, 2)
        )

        calculation_results.append(result)
        return result

    except Exception as error:

        duration = (time.perf_counter() - start_time) * 1000

        registry.update_status(agent_name, "failed")

        registry.log_execution(
            agent_name=agent_name,
            status="failed",
            input_data=request,
            error=str(error),
            duration_ms=round(duration, 2)
        )

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@app.get("/reports/generate")
def generate_report():
    try:
        return run_report_generation(
            evidence_records=document_evidence,
            calculations=calculation_results,
            compliance_results=compliance_results,
            conflicts=verification_conflicts
        )
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))