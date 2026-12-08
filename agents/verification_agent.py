
import time

from agents.registry import registry
from services.verification_service import detect_conflicts


def run_verification(evidence_records):
    """Run ESG evidence conflict verification."""

    agent_name = "Verification"
    start_time = time.perf_counter()

    registry.update_status(agent_name, "running")

    try:
        result = detect_conflicts(evidence_records)

        duration = (time.perf_counter() - start_time) * 1000

        registry.update_status(agent_name, "completed")

        registry.log_execution(
            agent_name=agent_name,
            status="success",
            input_data={
                "total_evidence": len(evidence_records)
            },
            output_data={
                "total_conflicts": result["total_conflicts"]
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
            input_data={
                "total_evidence": len(evidence_records)
            },
            error=str(error),
            duration_ms=round(duration, 2)
        )

        raise
