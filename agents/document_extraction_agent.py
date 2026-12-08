
import time

from agents.registry import registry
from services.document_processor import extract_document


def run_document_extraction(file_path):
    agent_name = "Document Extraction"
    start_time = time.perf_counter()

    registry.update_status(agent_name, "running")

    try:
        result = extract_document(file_path)

        duration = (time.perf_counter() - start_time) * 1000

        registry.update_status(agent_name, "completed")

        registry.log_execution(
            agent_name=agent_name,
            status="success",
            input_data={"file_path": str(file_path)},
            output_data={
                "filename": result["filename"],
                "total_sections": result["total_sections"]
            },
            duration_ms=round(duration, 2)
        )

        return result

    except Exception as error:
        duration = (time.perf_counter() - start_time) * 1000

        registry.update_status(agent_name, "failed")

        registry.log_execution(
            agent_name=agent_name,
            status="failed",
            input_data={"file_path": str(file_path)},
            error=str(error),
            duration_ms=round(duration, 2)
        )

        raise
