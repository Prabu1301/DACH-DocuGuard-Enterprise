\#\# 1\. Hallucination Control & Confidence Gate (Konfidenzwert-Steuerung)

All automated policy retrieval responses must meet or exceed the calibrated cosine-similarity confidence threshold of 0.42 before generating a grounded answer. Queries scoring below 0.42 must return ESCALATE\_TO\_HITL and route to the HITL\_Reviewer\_Queue for human compliance sign-off.

&nbsp;

\#\# 2\. GDPR & Data Minimization (DSGVO Datenminimierung)

Personal data (PII) must not be embedded or stored in external third-party vector stores. All policy RAG pipelines operate with local embeddings (paraphrase-multilingual-MiniLM-L12-v2) and log only anonymized metadata (tenant, department, latency, token count, and decision).

&nbsp;