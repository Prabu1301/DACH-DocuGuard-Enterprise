\#\# 1\. Multi-Tenant RBAC & Department Isolation (Multi-Mandanten-Isolierung)

Department-scoped retrieval is enforced via mandatory X-Department and X-User-Role HTTP headers. Users in HR may only query hr\_policies.md; Legal may only query legal\_policies.md; IT may only query it\_policies.md. Admin role may audit cross-department metrics without bypassing audit logging.

&nbsp;

\#\# 2\. Token Budget & Cost Cap Policy (Token-Budget & Kostenlimit)

Each query is capped at a 450-token context window. Per-department daily token budgets are tracked in audit\_log.jsonl to prevent runaway inference costs before enabling external LLM endpoints.

&nbsp;