
from datetime import datetime
from typing import Any
from uuid import uuid4


class AgentRegistry:
    def __init__(self):
        self.agents = {}
        self.execution_logs = []

    def register_agent(
        self,
        name: str,
        description: str,
        input_schema: dict,
        output_schema: dict
    ):
        if name in self.agents:
            raise ValueError(f"Agent '{name}' is already registered")

        self.agents[name] = {
            "name": name,
            "description": description,
            "input_schema": input_schema,
            "output_schema": output_schema,
            "status": "idle"
        }

    def get_agent(self, name: str):
        return self.agents.get(name)

    def list_agents(self):
        return list(self.agents.values())

    def update_status(self, name: str, status: str):
        if name not in self.agents:
            raise ValueError(f"Agent '{name}' is not registered")

        self.agents[name]["status"] = status

    def log_execution(
        self,
        agent_name: str,
        status: str,
        input_data: Any = None,
        output_data: Any = None,
        error: str = None,
        duration_ms: float = 0
    ):
        log = {
            "execution_id": str(uuid4()),
            "agent_name": agent_name,
            "status": status,
            "input": input_data,
            "output": output_data,
            "error": error,
            "duration_ms": duration_ms,
            "timestamp": datetime.utcnow().isoformat()
        }

        self.execution_logs.append(log)
        return log

    def get_logs(self):
        return self.execution_logs


registry = AgentRegistry()
