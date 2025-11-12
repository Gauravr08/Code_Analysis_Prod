"""
Debug utilities for troubleshooting analysis issues
"""

from pathlib import Path
from typing import Optional


def diagnose_repo(repo_path: str) -> dict:
    """Diagnose repository issues"""
    repo = Path(repo_path)
    
    diagnosis = {
        "repo_path": str(repo),
        "exists": repo.exists(),
        "is_directory": repo.is_dir() if repo.exists() else False,
        "files_found": {},
        "total_code_files": 0,
        "errors": []
    }
    
    if not repo.exists():
        diagnosis["errors"].append(f"Repository path does not exist: {repo_path}")
        return diagnosis
    
    if not repo.is_dir():
        diagnosis["errors"].append(f"Repository path is not a directory: {repo_path}")
        return diagnosis
    
    # Check for code files
    code_extensions = {
        'python': ['*.py'],
        'typescript': ['*.ts', '*.tsx'],
        'javascript': ['*.js', '*.jsx'],
        'java': ['*.java']
    }
    
    for lang, exts in code_extensions.items():
        count = 0
        files = []
        for ext in exts:
            try:
                found = list(repo.rglob(ext))
                count += len(found)
                files.extend([str(f.relative_to(repo)) for f in found[:5]])  # First 5
            except Exception as e:
                diagnosis["errors"].append(f"Error searching {ext}: {str(e)}")
        
        diagnosis["files_found"][lang] = {
            "count": count,
            "sample_files": files[:5]
        }
        diagnosis["total_code_files"] += count
    
    # List directory contents
    try:
        diagnosis["top_level_items"] = [item.name for item in repo.iterdir()][:10]
    except Exception as e:
        diagnosis["errors"].append(f"Error listing directory: {str(e)}")
    
    return diagnosis

