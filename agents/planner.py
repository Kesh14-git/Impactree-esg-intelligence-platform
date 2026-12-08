
import time
from agents.registry import registry


def run_planner():
    agent_name = "Planner"
    start = time.perf_counter()

    registry.update_status(agent_name, "running")

    tasks = [
        {"step": 1, "agent": "Document Extraction", "task": "Extract uploaded document data"},
        {"step": 2, "agent": "ESG Mapping", "task": "Map evidence to ESG questions"},
        {"step": 3, "agent": "RAG", "task": "Retrieve relevant supporting evidence"},
        {"step": 4, "agent": "Web Search", "task": "Find additional ESG information"},
        {"step": 5, "agent": "Web Scraping", "task": "Extract information from web sources"},
        {"step": 6, "agent": "Calculation", "task": "Calculate emissions and ESG metrics"},
        {"step": 7, "agent": "Compliance", "task": "Check evidence against requirements"},
        {"step": 8, "agent": "Verification", "task": "Detect conflicting evidence"},
        {"step": 9, "agent": "Report Generation", "task": "Generate the final ESG report"}
    ]

    duration = (time.perf_counter() - start) * 1000

    registry.update_status(agent_name, "completed")
    registry.log_execution(
        agent_name=agent_name,
        status="success",
        input_data={"request": "ESG reporting workflow"},
        output_data={"planned_tasks": len(tasks)},
        duration_ms=round(duration, 2)
    )

    return {
        "status": "success",
        "total_tasks": len(tasks),
        "execution_plan": tasks
    }
