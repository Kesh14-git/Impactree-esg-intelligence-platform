
import time
from datetime import datetime, timezone
from agents.registry import registry


def run_report_generation(
    evidence_records=None,
    calculations=None,
    compliance_results=None,
    conflicts=None
):
    agent_name = "Report Generation"
    start = time.perf_counter()

    registry.update_status(agent_name, "running")

    try:
        evidence_records = evidence_records or []
        calculations = calculations or []
        compliance_results = compliance_results or []
        conflicts = conflicts or []

        report = f"""
# ESG Sustainability Intelligence Report

Generated: {datetime.now(timezone.utc).isoformat()}

## 1. Executive Summary

This report summarizes the ESG evidence and analysis
available in the uploaded documents.

## 2. Evidence Summary

Total evidence records: {len(evidence_records)}

## 3. Emissions Calculations

Total calculation records: {len(calculations)}

"""

        for item in calculations:
            report += (
                f"- {item.get('activity', 'Activity')}: "
                f"{item.get('emissions_tonnes_co2e', 'See calculation result')} "
                f"tonnes CO2e\n"
            )

        report += f"""
## 4. Compliance Review

Total compliance checks: {len(compliance_results)}

Compliance conclusions require further framework
and applicability assessment.

## 5. Verification

Total conflicts identified: {len(conflicts)}

"""

        for conflict in conflicts:
            report += (
                f"- {conflict.get('metric', 'Unknown metric')}: "
                f"{conflict.get('status', 'Review required')}\n"
            )

        report += """
## 6. Limitations

This report is generated from the evidence supplied to
the application. Missing evidence, unsupported disclosures
and unresolved conflicts require human review.
"""

        duration = (time.perf_counter() - start) * 1000

        registry.update_status(agent_name, "completed")
        registry.log_execution(
            agent_name=agent_name,
            status="success",
            input_data={
                "evidence_count": len(evidence_records),
                "calculation_count": len(calculations)
            },
            output_data={"report_generated": True},
            duration_ms=round(duration, 2)
        )

        return {
            "status": "success",
            "report": report
        }

    except Exception as error:
        registry.update_status(agent_name, "failed")
        registry.log_execution(
            agent_name=agent_name,
            status="failed",
            error=str(error)
        )
        raise
