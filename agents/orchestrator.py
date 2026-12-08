
import time
from agents.registry import registry
from agents.planner import run_planner


def run_orchestrator():
    agent_name = "Orchestrator"
    start = time.perf_counter()

    registry.update_status(agent_name, "running")

    try:
        plan = run_planner()

        result = {
            "status": "success",
            "message": "ESG workflow successfully planned.",
            "total_agents_registered": len(registry.list_agents()),
            "workflow_plan": plan["execution_plan"]
        }

        duration = (time.perf_counter() - start) * 1000

        registry.update_status(agent_name, "completed")
        registry.log_execution(
            agent_name=agent_name,
            status="success",
            input_data={"request": "Start ESG workflow"},
            output_data={"planned_tasks": plan["total_tasks"]},
            duration_ms=round(duration, 2)
        )

        return result

    except Exception as error:
        registry.update_status(agent_name, "failed")
        registry.log_execution(
            agent_name=agent_name,
            status="failed",
            error=str(error)
        )
        raise
