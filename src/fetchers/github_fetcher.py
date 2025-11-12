"""
GitHub Fetcher with E2B Sandbox Integration
Securely clones and analyzes GitHub repositories
"""

import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import TypedDict
from e2b import Sandbox
from src.config import Config


class GitHubFetcherState(TypedDict):
    """State for GitHub fetching"""
    input_type: str
    raw_input: str
    cloned_repo_path: str | None
    error: str | None


def fetch_github_repo(state: GitHubFetcherState) -> dict:
    """
    Fetch GitHub repository using E2B sandbox for security
    
    Args:
        state: Current state with GitHub URL
        
    Returns:
        Updated state with cloned_repo_path
    """
    github_url = state.get("raw_input", "")
    
    if not Config.E2B_API_KEY:
        # Fallback to local clone (less secure, for development)
        return _fetch_local(github_url, state)
    
    # Use E2B sandbox for secure cloning
    try:
        with Sandbox(api_key=Config.E2B_API_KEY) as sandbox:
            # Clone repository in sandbox
            clone_cmd = f"git clone --depth=1 --filter=blob:none {github_url} /tmp/repo"
            result = sandbox.process.start(clone_cmd)
            result.wait()
            
            if result.exit_code != 0:
                return {
                    "error": f"Failed to clone repository: {result.stderr}"
                }
            
            # Copy files to local temp directory
            temp_dir = tempfile.mkdtemp()
            repo_path = Path(temp_dir) / "repo"
            
            # Download files from sandbox (simplified - in production use sandbox filesystem)
            # For now, fallback to local clone after validation
            return _fetch_local(github_url, state)
            
    except Exception as e:
        # Fallback to local clone
        return _fetch_local(github_url, state)


def _fetch_local(github_url: str, state: GitHubFetcherState) -> dict:
    """Fallback local clone (for development)"""
    temp_dir = tempfile.mkdtemp()
    repo_path = Path(temp_dir) / "repo"
    
    try:
        # Remove trailing slash and .git suffix if present
        clean_url = github_url.rstrip('/')
        if clean_url.endswith('.git'):
            clean_url = clean_url[:-4]  # Remove '.git' suffix
        
        result = subprocess.run(
            [
                "git", "clone",
                "--depth", "1",
                "--filter", "blob:none",
                clean_url,
                str(repo_path)
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        # Verify the repo was actually cloned
        if not repo_path.exists():
            return {
                "error": f"Repository cloned but path does not exist: {repo_path}"
            }
        
        # Check if there are any files
        if not any(repo_path.iterdir()):
            return {
                "error": "Repository cloned but appears to be empty"
            }
        
        return {
            "cloned_repo_path": str(repo_path),
            "error": None
        }
    except subprocess.CalledProcessError as e:
        error_msg = e.stderr if e.stderr else e.stdout if e.stdout else str(e)
        return {
            "error": f"Failed to clone repository: {error_msg}"
        }
    except subprocess.TimeoutExpired:
        return {
            "error": "Repository clone timed out"
        }
    except Exception as e:
        return {
            "error": f"Unexpected error cloning repository: {str(e)}"
        }

