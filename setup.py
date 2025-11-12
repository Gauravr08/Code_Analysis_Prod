"""
Setup script for Code Analyzer
"""

from setuptools import setup, find_packages

setup(
    name="code-analyzer",
    version="1.0.0",
    description="Code Analyzer with LangGraph",
    packages=find_packages(),
    install_requires=[
        "langgraph>=0.2.0",
        "langchain>=0.3.0",
        "langchain-openai>=0.2.0",
        "langchain-anthropic>=0.2.0",
        "langchain-core>=0.3.0",
        "langgraph-checkpoint-postgres>=0.2.0",
        "psycopg2-binary>=2.9.9",
        "tree-sitter>=0.21.0",
        "tree-sitter-python>=0.21.0",
        "jedi>=0.19.0",
        "pygments>=2.17.0",
        "GitPython>=3.1.40",
        "fastapi>=0.109.0",
        "uvicorn>=0.27.0",
        "pydantic>=2.5.0",
        "sse-starlette>=2.0.0",
        "e2b>=1.0.0",
        "redis>=5.0.0",
        "hiredis>=2.3.0",
        "python-dotenv>=1.0.0",
        "httpx>=0.26.0",
        "aiofiles>=23.2.0",
        "langsmith>=0.1.0",
    ],
    entry_points={
        "console_scripts": [
            "code-analyzer=src.cli.main:main",
        ],
    },
)

