# Technical portfolio walkthrough

These are original public portfolio prototypes using synthetic data. They are not representations of employer systems or production scale. Reproduce the commands, inspect the tests, and be ready to explain the trade-offs before discussing a project in an interview.

## 1. Enterprise RAG Platform

**Problem:** An employee needs a reliable policy answer and wants to see the source, not a plausible invented response.

**Walkthrough:** Ask about annual leave, inspect the returned quote and source location, ask an unrelated question, refresh the corpus, and inspect cache statistics. Enable optional Qdrant hybrid retrieval to compare dense and BM25 rankings. The browser version runs deterministic extraction; local Ollama can select quotes.

**Design:** Stable chunk identifiers, incremental parsed-document cache, immutable snapshot replacement, retrieval diagnostics, exact-substring citation validation. Qdrant provides local vector search; RRF combines lexical and dense rankings. Exact quote matching verifies provenance, not factual entailment.

**Trade-off:** Feature hashing is reproducible but does not model semantics. A local embedding model can be configured; latency and relevance must be measured before choosing it.

## 2. Agentic Enterprise Assistant

**Problem:** An HR-style tool needs to answer questions and safely handle workflow actions.

**Walkthrough:** Check employee-1's balance, request three weekdays of leave, preview the dates, explicitly confirm, attempt a decision as the incorrect manager, approve as the assigned manager, and replay the submission. Inspect the persisted audit trail.

**Design:** Conditional LangGraph nodes classify requests and select a read tool, preview gate, confirmed write, or clarification. SQLite transactions enforce manager scope, balance, and idempotency. Model planning is optional and the model does not own the authorization boundary.

**Trade-off:** The demo uses supplied synthetic principals, not production identity. Graph state is invocation-scoped; durable requests and decisions live in SQLite. A real deployment would require identity, authorization integration, appropriate concurrency controls and background tasks.

## 3. Conversational Data Analyst

**Problem:** Non-technical users want business metrics without unrestricted SQL access.

**Walkthrough:** Ask for revenue by region, inspect the semantic plan, parameterized SQL and results. Try an unsupported metric or an update and observe rejection. The optional DuckDB verification endpoint compares the same validated query over a bounded consistent snapshot.

**Design:** Allowlisted metrics, dimensions and filters; explicit date parsing; bound parameters; SQLite query-only connection with authorizer and instruction budget. The optional model emits a typed plan, never executable SQL.

**Trade-off:** The catalog is deliberately small. Supporting joins, business-specific definitions and row-level access would require expanding the semantic layer and validating authorization.

## 4. Financial Lakehouse

**Problem:** Late and duplicated financial events must not silently corrupt aggregate totals.

**Walkthrough:** Ingest 1,900 synthetic records, add 100 late records, replay 2,000 records, then quarantine a conflict and a malformed record. Check counts, net totals and the CSV output. Run the Kafka/Spark integration with a fresh database.

**Design:** Bronze records retain raw payload and digest; Silver records normalize time and signed integer cents; Gold aggregates are recomputed only for affected partitions. Kafka offset commit follows transaction commit so replay is safe. Spark independently aggregates a Silver snapshot.

**Trade-off:** At-least-once transport with idempotent domain effects is not a cluster-wide exactly-once guarantee. This uses bounded local micro-batches; Spark reconciliation is a batch computation, not Structured Streaming.

## 5. LLM Eval & Observability

**Problem:** A model can give a plausible answer and still be wrong, unsupported, or unsafe to use.

**Walkthrough:** Compare first-evidence and lexical adapters, examine positive quote accuracy, negative abstention, citation validity and latency. Run the 50-case holdout with an actual local model. Inspect false answers, abstention failures and the regression gate instead of reporting a single favorable accuracy number.

**Design:** Versioned gold cases and exact citation checking, separate answerable/unanswerable metrics, per-case trace logs and latency percentiles, cross-project RAG HTTP integration. Errors are never rewarded as correct abstentions.

**Trade-off:** Synthetic evaluation does not establish production performance. The new lexical holdout results expose low negative abstention (8%), even though answerable quote accuracy is 96%. Better relevance/entailment checks and a larger independent labeled dataset are next steps.

## How to describe this work accurately

- Say “portfolio prototype” or “public demonstration,” not production deployment.
- Discuss the exact integration path: what executes, where data persists, and what checks prevent incorrect actions.
- Explain why the failure cases matter. A verified negative result is a useful engineering finding.
- Prefer measured results from a named dataset and model to unsupported accuracy, throughput or cost claims.
- Be prepared to make a small code change, run the tests, and explain the design yourself.
