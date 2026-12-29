import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

AUDIT_LOG_PATH = Path("audit_log.jsonl")
DEFAULT_DAILY_TOKEN_CAP = 50000


def log_audit_event(record: Dict) -> Dict:
    """Append a structured, PII-free JSON audit record to audit_log.jsonl."""
    entry = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        **record,
    }
    with AUDIT_LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def read_audit_logs() -> List[Dict]:
    if not AUDIT_LOG_PATH.exists():
        return []
    records: List[Dict] = []
    with AUDIT_LOG_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def compute_metrics(department: str | None = None) -> Dict:
    """Aggregate latency, escalation rate, and per-department token budget usage."""
    logs = read_audit_logs()
    if department and department != "all":
        logs = [r for r in logs if r.get("department") == department]

    total = len(logs)
    if total == 0:
        return {
            "total_queries": 0,
            "escalation_rate": 0.0,
            "avg_latency_ms": 0.0,
            "tokens_used_by_department": {},
            "daily_token_cap_per_dept": DEFAULT_DAILY_TOKEN_CAP,
        }

    escalations = sum(1 for r in logs if r.get("decision") == "ESCALATE_TO_HITL")
    avg_latency = round(sum(r.get("latency_ms", 0.0) for r in logs) / total, 2)

    tokens_by_dept: Dict[str, int] = {}
    for r in logs:
        dept = r.get("department", "unknown")
        tokens_by_dept[dept] = tokens_by_dept.get(dept, 0) + int(r.get("token_budget_used", 0))

    return {
        "total_queries": total,
        "escalation_rate": round(escalations / total, 4),
        "avg_latency_ms": avg_latency,
        "tokens_used_by_department": tokens_by_dept,
        "daily_token_cap_per_dept": DEFAULT_DAILY_TOKEN_CAP,
    }