# Architecture Decisions - Code Analyzer with LangGraph

## Finalized Architecture Decisions

Based on production-grade requirements and market analysis, the following decisions have been finalized:

---

## 1. Model Routing Strategy ✅

**Decision**: Dynamic model routing with configurable thresholds

**Implementation**:
- **Complexity < 0.3**: Claude Sonnet 4 (simple tasks, ~$0.02-0.10 per request)
- **Complexity 0.3-0.7**: GPT-5 (complex reasoning, cross-file dependencies)
- **Complexity > 0.7**: Both models (consensus for critical security audits)

**Configuration**: Environment variables `ROUTER_COMPLEXITY_LOW` and `ROUTER_COMPLEXITY_HIGH`

**Rationale**: Production data shows 87% cost reduction with model cascading while maintaining quality. Thresholds are configurable to optimize based on real usage patterns.

**Location**: `src/nodes/router.py`, `src/config.py`

---

## 2. Target Analysis Time & Parallelization ✅

**Decision**: 
- **Single files**: 5-15 seconds target (10s default)
- **Full repos**: 30-90 seconds target (60s default)

**Implementation**:
- Streaming responses via Server-Sent Events (SSE) for incremental feedback
- Parallel node execution (security, quality, performance, architecture run concurrently)
- Progressive disclosure: Stream high-priority findings first (critical security issues)

**Rationale**: User engagement drops significantly after 3 seconds without feedback. Streaming maintains responsiveness during long analyses.

**Location**: API endpoints with SSE support, parallel LangGraph nodes

---

## 3. Security Isolation ✅

**Decision**: E2B sandboxes for production

**Why E2B over Docker**:
- Firecracker micro-VMs: Hardware-level isolation (AWS Lambda technology)
- Managed service: No infrastructure management; auto-scaling included
- Stateful environments: Full Linux environment with file system access
- Automatic cleanup: Sandbox lifecycle management handled
- Integration: Works seamlessly with existing agent experience

**Alternative**: Self-hosted Docker with gVisor for cost-sensitive scenarios (requires infrastructure management)

**Rationale**: E2B is used by 88% of Fortune 100 companies for AI code execution. Given experience with e2b from game generation work, this is the natural choice.

**Location**: `src/fetchers/github_fetcher.py` (to be implemented)

---

## 4. Caching Strategy ✅

**Decision**: Multi-tier caching with Redis + in-memory LRU

**What to cache**:
- Analysis results keyed by `{file_hash}:{analysis_type}:{model}`
- AST trees for frequently analyzed files
- Model responses with semantic similarity search (Redis Vector Search)

**Invalidation rules**:
- File hash change → Invalidate all analyses for that file
- Model update → Selective invalidation by model key
- TTL: 24 hours for snippets, 7 days for repos

**Performance impact**: Production systems achieve 40% cache hit rate saving ~$3,000/month. With proper caching, expect 50-80% cost reduction and 5-200x faster responses.

**Location**: `src/utils/cache.py` (to be implemented)

---

## 5. API Design ✅

**Decision**: REST API + CLI tool + Streaming

**Endpoints**:
```
POST /api/analyze/snippet    # Single file/snippet analysis
POST /api/analyze/github     # GitHub URL analysis
GET  /api/analysis/{id}/stream  # SSE endpoint for progress
GET  /api/analysis/{id}      # Get completed analysis
GET  /api/analysis/{id}?format=json|markdown|sarif  # Format selection
```

**Why both**:
- REST API: Primary interface for web applications and integrations
- CLI tool: Developer workflow integration (CI/CD, pre-commit hooks)
- Streaming: Essential for responsive UX during long analyses

**Location**: `src/api/` (to be implemented)

---

## 6. MVP Scope ✅

**Phase 1 MVP (Weeks 1-3)**:
- ✅ Single Python file analysis (snippet or file upload)
- ✅ Core nodes: parser → AST indexer → router → security + quality analysis → report
- ✅ Claude Sonnet 4 only (simplify model routing initially)
- ✅ In-memory caching
- ✅ JSON output format

**Phase 2 (Weeks 4-6)**:
- Add GPT-5 with dynamic routing
- GitHub URL support with shallow clones
- Redis caching
- Streaming responses

**Phase 3 (Weeks 7-10)**:
- Multi-language support (JavaScript, TypeScript, Java) using tree-sitter
- Performance + architecture analysis nodes
- PostgreSQL checkpointing for resumable analysis
- SARIF output for security tool integration

**Rationale**: Python-first validates core LangGraph architecture quickly. Tree-sitter makes adding languages straightforward later.

---

## 7. Deployment Target ✅

**Decision**: Cloud service (primary) + self-hosted option

**Primary: Cloud deployment**:
- E2B Cloud for sandbox execution
- PostgreSQL checkpointing for state persistence
- Redis Cloud for distributed caching
- Docker containers for the LangGraph application

**Self-hosted option** (for enterprise customers):
- Docker Compose setup with all dependencies
- Document infrastructure requirements (PostgreSQL, Redis, e2b alternative)
- Use LangGraph checkpointing for durability across restarts

**Rationale**: SaaS model captures most users quickly, but enterprise contracts often require self-hosting for compliance.

---

## 8. Priority Optimization ✅

**Decision**: Cost optimization first, then accuracy, then speed

**Implementation priorities**:
1. Implement caching from day 1 (40% cost savings immediately)
2. Start with smaller models, escalate only when needed (87% cost reduction)
3. Optimize prompts to reduce token usage (up to 95% reduction with compression)
4. Use LangGraph's built-in observability to track cost per analysis

**Rationale**: Cost determines market viability. With proper optimization (caching, model routing, prompt engineering), achieve 80% cost reduction.

---

## 9. Integration Strategy ✅

**Decision**: Standalone tool first, GitHub/GitLab integration Phase 2

**Phase 1: Standalone web application + CLI**:
- Users manually trigger analysis via web UI or command line
- Provides maximum flexibility for all use cases
- Validates product-market fit before investing in integrations

**Phase 2: CI/CD integration** (once MVP validated):
- GitHub Actions workflow for pull request analysis
- GitLab CI pipeline integration
- Pre-commit hooks via CLI tool
- Status checks with pass/fail criteria

**Rationale**: Standalone tool has lower development complexity and allows iteration on core value proposition. Integrations are feature enhancements, not MVP requirements.

---

## 10. State Management & Error Handling ✅

**Decision**: PostgreSQL checkpointing with retry logic

**Implementation**:
```python
from langgraph.checkpoint.postgres import PostgresSaver

checkpointer = PostgresSaver.from_conn_string(
    "postgresql://user:pass@host:5432/langgraph"
)

graph = create_analysis_graph().compile(
    checkpointer=checkpointer,
    interrupt_before=["human_feedback"]  # Human-in-the-loop
)
```

**Key benefits**:
- Resume interrupted analyses after API failures
- Pause/resume for human review of findings
- State inspection for debugging production issues
- Survives process restarts (critical for cloud deployments)

**Error handling patterns**:
- Retry with exponential backoff for API rate limits
- Graceful degradation: If GPT-5 fails, fall back to Claude
- Circuit breaker pattern to avoid cascading failures
- Log errors to LangSmith for observability

**Location**: `src/graph/builder.py`

---

## 11. Output Format Flexibility ✅

**Decision**: JSON (primary) + Markdown + SARIF

**Formats**:
- **JSON**: Programmatic access, API responses
- **Markdown**: Human-readable reports, email summaries
- **SARIF**: Security tool integration (SonarQube, GitHub Security)

**Implementation**: Format selection via query parameter: `GET /api/analysis/{id}?format=json|markdown|sarif`

**Location**: `src/nodes/report_generator.py` (to be implemented)

---

## 12. Strict Use of LangGraph Framework ✅

**CRITICAL**: All orchestration, state management, and agent coordination MUST be implemented using LangGraph:

- ✅ **State definition**: Use TypedDict with annotated reducers for parallel aggregation
- ✅ **Node structure**: Each analysis component as a LangGraph node (no custom orchestration logic)
- ✅ **Graph compilation**: Use `StateGraph.compile()` with PostgreSQL checkpointer
- ✅ **Parallel execution**: Fan-out/fan-in via LangGraph's built-in edge routing
- ✅ **Human-in-the-loop**: Use `interrupt_before` for user feedback points
- ✅ **Observability**: LangSmith tracing for all node executions
- ✅ **Persistence**: LangGraph checkpointing, not custom database logic
- ✅ **Memory**: Use LangGraph's memory system for conversation history

**NO custom state machines, NO manual coordination**—LangGraph provides production-grade primitives for all agent orchestration needs.

**Location**: `src/graph/builder.py`, `src/graph/state.py`

---

## Configuration Reference

All thresholds and settings are configurable via environment variables (see `src/config.py`):

- `ROUTER_COMPLEXITY_LOW`: Default 0.3
- `ROUTER_COMPLEXITY_HIGH`: Default 0.7
- `CACHE_TTL_SNIPPETS`: Default 86400 (24 hours)
- `CACHE_TTL_REPOS`: Default 604800 (7 days)
- `TARGET_TIME_SNIPPET`: Default 10 seconds
- `TARGET_TIME_REPO`: Default 60 seconds
- `POSTGRES_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis connection string
- `E2B_API_KEY`: E2B sandbox API key
- `LANGSMITH_API_KEY`: LangSmith observability key

---

**Status**: Architecture Finalized
**Last Updated**: Based on production-grade recommendations
**Next Steps**: Begin Phase 1 MVP implementation

