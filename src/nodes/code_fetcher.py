"""
Code Fetcher Node
Fetches code from GitHub or processes snippets
"""

from typing import TypedDict
import subprocess
import tempfile
import shutil
from pathlib import Path


class FetcherState(TypedDict):
    """State for code fetching"""
    input_type: str
    raw_input: str
    code_path: str | None
    cloned_repo_path: str | None
    error: str | None


def fetch_code(state: FetcherState) -> dict:
    """
    Fetch code based on input type
    
    For snippets: Store in temp file
    For GitHub: Clone repository (shallow clone)
    
    Args:
        state: Current state with input_type and raw_input
        
    Returns:
        Updated state with code_path or cloned_repo_path (only changed fields)
    """
    input_type = state.get("input_type")
    raw_input = state.get("raw_input", "")
    
    if input_type == "snippet":
        # Store snippet in temporary file
        temp_file = tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.py',
            delete=False
        )
        temp_file.write(raw_input)
        temp_file.close()
        
        return {
            "code_path": temp_file.name,
            "error": None
        }
    
    elif input_type == "github_url":
        # Use GitHub fetcher with E2B support
        from src.fetchers.github_fetcher import fetch_github_repo
        result = fetch_github_repo(state)
        
        # Check for errors
        if result.get("error"):
            return {"error": result["error"]}
        
        # Verify the repo was actually cloned
        cloned_path = result.get("cloned_repo_path")
        if cloned_path:
            repo_path = Path(cloned_path)
            if not repo_path.exists():
                return {"error": f"Cloned repository path does not exist: {cloned_path}"}
            
            # Check if there are any files in the repo
            code_extensions = ['*.py', '*.ts', '*.tsx', '*.js', '*.jsx', '*.java']
            total_files = 0
            file_counts = {}
            for ext in code_extensions:
                try:
                    count = len(list(repo_path.rglob(ext)))
                    file_counts[ext] = count
                    total_files += count
                except Exception as e:
                    file_counts[ext] = f"Error: {str(e)}"
            
            if total_files == 0:
                # Try to see what files ARE in the repo
                try:
                    all_files = list(repo_path.rglob("*"))
                    sample_files = [str(f.relative_to(repo_path)) for f in all_files[:10] if f.is_file()]
                    return {
                        "error": f"No code files found in repository. Checked extensions: {', '.join(code_extensions)}. Found {len(all_files)} total items. Sample files: {', '.join(sample_files[:5])}"
                    }
                except:
                    return {"error": f"No code files found in repository. Checked extensions: {', '.join(code_extensions)}"}
        
        # Only return changed fields
        return {k: v for k, v in result.items() if k not in ["input_type", "raw_input"]}
    
    else:
        return {
            "error": "Invalid input type for code fetching"
        }

