[![DACH-DocuGuard Enterprise CI/CE Gate](https://github.com/Prabu1301/DACH-DocuGuard-Enterprise/actions/workflows/ci_ce.yml/badge.svg)](https://github.com/Prabu1301/DACH-DocuGuard-Enterprise/actions)


\# DACH-DocuGuard Enterprise (v1)

&nbsp;

\> \*\*Building Approach:\*\* This repository is an \*\*AI-assisted ("vibe coded")\*\* reference architecture designed and validated by a \*\*CSPO® & SAFe® 6 POPM AI Product Owner\*\* (non-traditional software engineering background) to demonstrate enterprise RAG governance patterns at \*\*\$0 license cost\*\* using pure Python, ChromaDB, SentenceTransformers, and FastAPI.

\>

\> \*\*Timeline Note:\*\* Represents hands-on \*\*GenAI / AI-assisted prototyping (Feb 2024 – Present)\*\* built alongside 12+ years in enterprise IT (\~5 years in Agile AI/SaaS product ownership).

&nbsp;

\#\# Architecture & Enterprise Practices Simulated

1\. \*\*Discovery, GDPR & \*Betriebsrat\* Readiness (Checklist Below):\*\* Local-only embeddings, anonymized audit logs, and Works Council consultation gates before live rollout.

2\. \*\*Department RBAC / Multi-Tenant Entitlement Isolation:\*\* Mirrors enterprise workspace entitlement tiers—\`X-Department\` and \`X-User-Role\` headers strictly filter ChromaDB retrieval so HR, Legal, and IT cannot cross-read chunks.

3\. \*\*Live Document Sync (\`/ingest\`):\*\* Hot-reload policy markdown files into ChromaDB without restarting the API.

4\. \*\*Shadow Mode & Pilot Rollout (\`mode: "shadow" \| "live"\`):\*\* Evaluates and logs RAG decisions silently in \`shadow\` mode before surfacing answers to end users.

5\. \*\*Monitoring, Audit Logging & Cost Caps (\`audit\_log.jsonl\` & \`/metrics\`):\*\* Tracks latency (ms), escalation rate, similarity scores, and per-department token budgets.

6\. \*\*n8n / Multi-Agent Ready Payload & CI/CE Quality Gate:\*\* \`/query\` outputs structured JSON routing payloads (\`Compliance\_Policy\_Agent\` vs. \`HITL\_Reviewer\_Queue\`) gated by automated \`pytest\` checks in GitHub Actions.

&nbsp;

\#\# 1-Page DPO / GDPR & \*Betriebsrat\* Readiness Checklist (Simulated)

\- \[x\] \*\*Data Localization:\*\* Embeddings run locally (\`paraphrase-multilingual-MiniLM-L12-v2\`); zero PII sent to external APIs.

\- \[x\] \*\*Access Control:\*\* Department-level RBAC enforced prior to semantic retrieval.

\- \[x\] \*\*Human-in-the-Loop (HITL):\*\* Queries below the \`0.42\` confidence threshold escalate to \`HITL\_Reviewer\_Queue\`.

\- \[x\] \*\*Auditability:\*\* Structured JSONL log records every query decision, score, token count, and timestamp (no raw PII stored).

\- \[x\] \*\*Shadow Pilot:\*\* Supports \`shadow\` mode validation prior to \`live\` deployment.

\- \[ \] \*\*Production Sign-Off (Pre-Rollout):\*\* Formal DPO (DSB) approval and \*Betriebsrat\* consultation under BetrVG § 87 Abs. 1 Nr. 6 (simulated for portfolio demo).

&nbsp;

\#\# Quick Start (Local, \$0 Cost)

\`\`\`powershell

pip install \-r requirements.txt

uvicorn app.main:app \--reload

\# Open Swagger UI: http\://localhost:8000/docs

&nbsp;
