# Technical portfolio walkthrough

These are original public portfolio prototypes using synthetic data. They are not representations of employer systems or production scale. Reproduce the commands, inspect the tests, and be ready to explain the trade-offs before discussing a project in an interview.

## 0. Smart LLM Gateway — infrastructure flagship

**Problem:** Several services need LLM access, but provider outages, rate limits, uncertain billing and unpredictable latency should not compromise every application.

**Walkthrough:** Open the [reliability lab](https://mygitmyth.github.io/MyGitmyth/demos/gateway/). Inject a 503 outage, see two failed attempts followed by successful backup, repeat to open the circuit, then run per-team budget and rate-limit scenarios. Explain the difference between the synthetic browser demo and the real Ollama CI path.

**Design:** FastAPI validates a bearer token to select a team; an atomic Redis Lua token bucket controls admission. A SQLite transaction reserves estimated daily usage before each attempt, settles known successful usage, and retains ambiguous usage. A circuit breaker bounds repeated attempts; OpenTelemetry spans and Prometheus counters capture provider metadata. OpenAI/Anthropic are optional adapters, not real cloud tests.

**Evidence:** The [first integration run](https://github.com/MyGitmyth/smart-llm-gateway/actions/runs/51247978540) accepted exactly 5 of 30 concurrent calls, isolated a separate team, completed real local Ollama after two injected 503 failures, and exported three spans. The [shared gateway test](https://github.com/MyGitmyth/enterprise-rag-platform/actions/runs/51249194111) recorded three real calls from RAG and HR. The first attempt at RAG selection failed safely; JSON-object mode fixed the observed case.

**Trade-off:** Estimated usage is not a guaranteed cost cap. Circuit state is local to one process and uncertain failures can incur multiple provider charges. Separate rate-limit and usage stores do not establish distributed exactly-once billing. The paid adapters are contract-tested but not exercised with real paid keys.

## 1. Enterprise RAG Platform

**Problem:** An employee needs a reliable policy answer and wants to see the source, not a plausible invented response.

**Walkthrough:** Ask about annual leave, inspect the returned quote and source location, ask an unrelated question, refresh the corpus, and inspect cache statistics. Enable optional Qdrant hybrid retrieval to compare dense and BM25 rankings. The browser version runs deterministic extraction and optional reranking; local Ollama can select quotes through the shared gateway.

**Design:** Stable chunk identifiers, incremental parsed-document cache, immutable snapshot replacement, retrieval diagnostics, exact-substring citation validation. The parser preserves small Markdown tables and fenced code blocks; versioned cache invalidation forces reparsing. Qdrant provides local vector search; RRF combines lexical and real dense embeddings. The optional coverage/bigram reranker works over a bounded candidate pool. Exact quote matching verifies provenance, not factual entailment.

**Trade-off:** Feature hashing is reproducible but does not model semantics. The real nomic-embed-text semantic run was verified, but the 20-case challenge stayed at 13/13 source recall, 9/13 expected quotes, and 3/7 negative abstention with or without the reranker. Report the limitation, not an imagined improvement.

## 2. Agentic Enterprise Assistant

**Problem:** An HR-style tool needs to answer questions and safely handle workflow actions.

**Walkthrough:** Check employee-1's balance, request three weekdays of leave, preview the dates, explicitly confirm, attempt a decision as the incorrect manager, approve as the assigned manager, and replay the submission. Inspect the persisted audit trail. In the [specialist lab](https://mygitmyth.github.io/MyGitmyth/demos/collaboration/), advance each specialist to review, reload the saved checkpoint, and confirm only after review.

**Design:** Conditional LangGraph nodes classify requests and select a read tool, preview gate, confirmed write, or clarification. SQLite transactions enforce manager scope, balance, and idempotency. A separate durable collaboration task checkpoints policy, employee balance and independent reviewer outputs. Optional model advice requests go through the shared gateway, but models do not own the authorization boundary.

**Trade-off:** The demo uses supplied synthetic principals, not production identity. Original LangGraph state is invocation-scoped; the new collaboration checkpoints, requests and decisions live in SQLite. Model advice can be inaccurate, and the deterministic checks remain authoritative. A real deployment would require identity, authorization integration, appropriate concurrency controls and background tasks.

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
