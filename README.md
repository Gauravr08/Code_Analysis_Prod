# Code Analyzer with LangGraph

A production-grade code analysis tool using LangGraph for orchestration, supporting both single-file snippets and full GitHub repository analysis.

## 🎯 Features

- **Multi-Model Analysis**: Dynamic routing between Claude Sonnet 4 and GPT-5 based on complexity
- **Comprehensive Analysis**: Security, quality, performance, architecture, and dependency analysis
- **Multiple Input Methods**: Code snippets or GitHub repository URLs
- **Multiple Output Formats**: JSON, Markdown, and SARIF
- **Streaming Support**: Real-time progress updates via Server-Sent Events
- **Production-Grade**: PostgreSQL checkpointing, Redis caching, error handling, retry logic
- **Security Isolation**: E2B sandbox integration for safe code execution

## 🏗️ Architecture

### Workflow
```
Input → Parser → Fetcher → Indexer → Router → [Parallel Analysis] → Aggregator → Report
```

### Analysis Nodes (Parallel Execution)
- **Security Analyzer**: Detects vulnerabilities (OWASP, CWE)
- **Quality Analyzer**: Code quality and maintainability
- **Performance Analyzer**: Performance bottlenecks
- **Architecture Analyzer**: Design patterns and architecture
- **Dependency Analyzer**: Dependency issues and conflicts

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd Code_analyzer

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys
```

### Configuration

Required environment variables:
- `OPENAI_API_KEY`: OpenAI API key for GPT-5
- `ANTHROPIC_API_KEY`: Anthropic API key for Claude Sonnet 4
- `POSTGRES_URL`: PostgreSQL connection string (for checkpointing)
- `REDIS_URL`: Redis connection string (for caching)
- `E2B_API_KEY`: E2B API key (optional, for secure GitHub cloning)

Optional configuration:
- `ROUTER_COMPLEXITY_LOW`: Complexity threshold for Claude (default: 0.3)
- `ROUTER_COMPLEXITY_HIGH`: Complexity threshold for both models (default: 0.7)
- `CACHE_TTL_SNIPPETS`: Cache TTL for snippets in seconds (default: 86400)
- `CACHE_TTL_REPOS`: Cache TTL for repos in seconds (default: 604800)

### Setup Database

```bash
python scripts/setup_db.py
```

### Usage

#### CLI Tool

```bash
# Analyze a code snippet
python -m src --snippet "def hello(): print('world')" --format json

# Analyze a file
python -m src --file path/to/file.py --format markdown

# Analyze a GitHub repository
python -m src --github https://github.com/user/repo --format sarif
```

#### API Server with Web Frontend

```bash
# Start the API server
python -m src.api.main

# Or use uvicorn directly
uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

Then open your browser to:
```
http://localhost:8000
```

The web interface provides:
- **Code Snippet Analysis**: Paste code directly into the editor
- **GitHub Repository Analysis**: Enter any public GitHub repository URL
- **Real-time Progress**: Watch analysis progress via Server-Sent Events (SSE)
- **Interactive Results**: Filter issues by severity (critical, high, medium, low) and category
- **Multiple Export Formats**: Download results as JSON, Markdown, or SARIF
- **Production UI**: Modern, responsive design with smooth animations

#### API Endpoints

```bash
# Analyze a snippet
curl -X POST http://localhost:8000/api/analyze/snippet \
  -H "Content-Type: application/json" \
  -d '{"code": "def hello(): print(\"world\")", "format": "json"}'

# Analyze a GitHub repository
curl -X POST http://localhost:8000/api/analyze/github \
  -H "Content-Type: application/json" \
  -d '{"github_url": "https://github.com/user/repo", "format": "json"}'

# Stream analysis progress
curl http://localhost:8000/api/analysis/{analysis_id}/stream

# Get analysis result
curl http://localhost:8000/api/analysis/{analysis_id}?format=json
```

## 📁 Project Structure

```
Code_analyzer/
├── src/
│   ├── api/              # FastAPI application
│   ├── cli/              # CLI tool
│   ├── fetchers/         # Code fetching (GitHub, snippets)
│   ├── graph/            # LangGraph state and builder
│   ├── nodes/            # LangGraph nodes
│   │   ├── input_parser.py
│   │   ├── code_fetcher.py
│   │   ├── code_indexer.py
│   │   ├── router.py
│   │   ├── security_analyzer.py
│   │   ├── quality_analyzer.py
│   │   ├── performance_analyzer.py
│   │   ├── architecture_analyzer.py
│   │   ├── dependency_analyzer.py
│   │   ├── aggregator.py
│   │   └── report_generator.py
│   ├── models/           # Data models
│   ├── utils/            # Utilities (models, cache, errors)
│   └── config.py         # Configuration
├── scripts/              # Setup scripts
├── tests/                # Test suite
├── requirements.txt      # Dependencies
└── README.md            # This file
```

## 🔧 Development

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black src/
ruff check src/
```

## 📊 Performance

- **Snippet Analysis**: 5-15 seconds (target: 10s)
- **Repository Analysis**: 30-90 seconds (target: 60s)
- **Cache Hit Rate**: 40-50% (saves ~$3,000/month at scale)
- **Cost Reduction**: 80% with caching + model routing

## 🔒 Security

- E2B sandbox isolation for untrusted code
- Input validation and sanitization
- Rate limiting
- Audit logging

## 📝 License

[To be determined]

## 🤝 Contributing

This project is in active development. See `ARCHITECTURE_DECISIONS.md` for architecture details.
