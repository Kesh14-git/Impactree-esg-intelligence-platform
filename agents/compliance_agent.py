
import time

from agents.registry import registry
from services.compliance_service import check_compliance


def run_compliance_check(question, evidence_records):

    agent_name = "Compliance"
    start_time = time.perf_counter()

    registry.update_status(agent_name, "running")

    try:
        result = check_compliance(
            question=question,
            evidence_records=evidence_records
        )

        duration = (time.perf_counter() - start_time) * 1000

        registry.update_status(agent_name, "completed")

        registry.log_execution(
            agent_name=agent_name,
            status="success",
            input_data={
                "question": question,
                "evidence_count": len(evidence_records)
            },
            output_data={
                "status": result["status"],
                "compliance_conclusion": result[
                    "compliance_conclusion"
                ]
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
                "question": question
            },
            error=str(error),
            duration_ms=round(duration, 2)
        )

        raise
