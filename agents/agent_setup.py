
from agents.registry import registry


AGENT_DEFINITIONS = [
    ("Orchestrator", "Coordinates the complete ESG workflow"),
    ("Planner", "Creates tasks and execution plans"),
    ("Research", "Researches ESG information"),
    ("Web Search", "Finds relevant online ESG sources"),
    ("Web Scraping", "Extracts information from web pages"),
    ("Document Extraction", "Extracts data from uploaded documents"),
    ("ESG Mapping", "Maps evidence to ESG questionnaire questions"),
    ("RAG", "Retrieves relevant evidence from the knowledge base"),
    ("Calculation", "Calculates emissions and ESG metrics"),
    ("Compliance", "Checks applicable ESG framework requirements"),
    ("Verification", "Identifies conflicts and validates evidence"),
    ("Report Generation", "Generates evidence-backed ESG reports")
]


def register_all_agents():
    for name, description in AGENT_DEFINITIONS:
        registry.register_agent(
            name=name,
            description=description,
            input_schema={"type": "object"},
            output_schema={"type": "object"}
        )

    return registry.list_agents()


if __name__ == "__main__":
    agents = register_all_agents()

    print(f"Successfully registered {len(agents)} agents!")

    for agent in agents:
        print("-", agent["name"], "| Status:", agent["status"])
