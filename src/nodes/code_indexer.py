"""
Code Indexer Node
Builds AST, dependency graph, and detects language
"""

import hashlib
import tree_sitter
from tree_sitter import Language, Parser
from pathlib import Path
from typing import TypedDict
import jedi
import pygments
from pygments.lexers import get_lexer_by_name, guess_lexer_for_filename


class IndexerState(TypedDict):
    """State for code indexing"""
    code_path: str | None
    cloned_repo_path: str | None
    file_hash: str | None
    ast_data: dict | None
    dependency_graph: dict | None
    language: str | None
    file_structure: dict | None


def calculate_file_hash(file_path: str) -> str:
    """Calculate SHA256 hash of file for caching"""
    with open(file_path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def detect_language(file_path: str, content: str | None = None) -> str:
    """Detect programming language from file"""
    path = Path(file_path)
    extension = path.suffix.lower()
    
    # Try pygments first
    if content:
        try:
            lexer = guess_lexer_for_filename(file_path, content)
            return lexer.name.lower()
        except:
            pass
    
    # Fallback to extension mapping
    lang_map = {
        '.py': 'python',
        '.js': 'javascript',
        '.jsx': 'javascript',
        '.ts': 'typescript',
        '.tsx': 'typescript',
        '.java': 'java',
        '.go': 'go',
        '.rs': 'rust',
        '.cpp': 'cpp',
        '.c': 'c',
        '.cs': 'csharp',
    }
    
    return lang_map.get(extension, 'unknown')


def build_ast_python(file_path: str) -> dict:
    """Build AST for Python using jedi (tree-sitter setup is complex)"""
    try:
        # Use jedi for Python AST analysis
        with open(file_path, 'r', encoding='utf-8') as f:
            code = f.read()
        
        script = jedi.Script(code, path=file_path)
        
        # Extract functions, classes, and imports
        functions = []
        classes = []
        imports = []
        
        for name in script.get_names(definition=True, all_scopes=True):
            if name.type == 'function':
                functions.append({
                    'name': name.name,
                    'line': name.line,
                    'column': name.column
                })
            elif name.type == 'class':
                classes.append({
                    'name': name.name,
                    'line': name.line,
                    'column': name.column
                })
        
        for imp in script.imports():
            imports.append({
                'name': imp.name,
                'module': imp.module_name,
                'line': imp.line
            })
        
        return {
            'functions': functions,
            'classes': classes,
            'imports': imports,
            'language': 'python'
        }
    except Exception as e:
        return {'error': str(e), 'language': 'python'}


def build_dependency_graph_python(file_path: str) -> dict:
    """Build dependency graph for Python files"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            code = f.read()
        
        script = jedi.Script(code, path=file_path)
        imports = script.imports()
        
        dependencies = {
            'imports': [],
            'from_imports': [],
            'local_imports': []
        }
        
        for imp in imports:
            if imp.type == 'import_name':
                dependencies['imports'].append(imp.name)
            elif imp.type == 'import_from':
                dependencies['from_imports'].append({
                    'module': imp.module_name,
                    'names': [n.name for n in imp.get_defined_names()]
                })
        
        return dependencies
    except Exception as e:
        return {'error': str(e)}


def get_file_structure(repo_path: str | None, code_path: str | None) -> dict:
    """Get file structure for repository or single file"""
    if repo_path:
        repo = Path(repo_path)
        structure = {
            'type': 'repository',
            'root': str(repo),
            'files': [],
            'directories': []
        }
        
        for item in repo.rglob('*'):
            if item.is_file() and item.suffix in ['.py', '.js', '.ts', '.java']:
                structure['files'].append({
                    'path': str(item.relative_to(repo)),
                    'size': item.stat().st_size
                })
            elif item.is_dir():
                structure['directories'].append(str(item.relative_to(repo)))
        
        return structure
    elif code_path:
        return {
            'type': 'single_file',
            'path': code_path,
            'size': Path(code_path).stat().st_size
        }
    return {}


def index_code(state: IndexerState) -> IndexerState:
    """
    Index code: build AST, dependency graph, detect language
    
    Args:
        state: Current state with code paths
        
    Returns:
        Updated state with AST, dependencies, language, and file hash
    """
    # Check for errors first
    if state.get("error"):
        return {
            "file_hash": None,
            "ast_data": None,
            "dependency_graph": None,
            "language": "unknown",
            "file_structure": {}
        }
    
    code_path = state.get("code_path")
    repo_path = state.get("cloned_repo_path")
    
    # Verify paths exist
    if code_path and not Path(code_path).exists():
        return {
            "file_hash": None,
            "ast_data": None,
            "dependency_graph": None,
            "language": "unknown",
            "file_structure": {}
        }
    
    if repo_path and not Path(repo_path).exists():
        return {
            "file_hash": None,
            "ast_data": None,
            "dependency_graph": None,
            "language": "unknown",
            "file_structure": {}
        }
    
    # Calculate file hash for caching
    file_hash = None
    if code_path:
        file_hash = calculate_file_hash(code_path)
    elif repo_path:
        # Hash the entire repo - support multiple languages
        repo = Path(repo_path)
        hashes = []
        code_extensions = ['*.py', '*.ts', '*.tsx', '*.js', '*.jsx', '*.java']
        for ext in code_extensions:
            for code_file in repo.rglob(ext):
                hashes.append(calculate_file_hash(str(code_file)))
        file_hash = hashlib.sha256("".join(hashes).encode()).hexdigest() if hashes else None
    
    # Detect language
    language = None
    if code_path:
        with open(code_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        language = detect_language(code_path, content)
    elif repo_path:
        # Detect from first code file (support multiple languages)
        repo = Path(repo_path)
        code_extensions = [('*.py', 'python'), ('*.ts', 'typescript'), ('*.tsx', 'typescript'), 
                          ('*.js', 'javascript'), ('*.jsx', 'javascript'), ('*.java', 'java')]
        for ext, lang in code_extensions:
            code_files = list(repo.rglob(ext))
            if code_files:
                try:
                    with open(code_files[0], 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    language = detect_language(str(code_files[0]), content) or lang
                    break
                except:
                    continue
        if not language:
            language = "unknown"
    
    # Build AST (currently only Python supported, but structure ready for others)
    ast_data = None
    if code_path and language == 'python':
        ast_data = build_ast_python(code_path)
    elif repo_path:
        # Build AST for first Python file (simplified - will expand for other languages)
        repo = Path(repo_path)
        py_files = list(repo.rglob("*.py"))
        if py_files:
            ast_data = build_ast_python(str(py_files[0]))
    
    # Build dependency graph (currently only Python supported)
    dependency_graph = None
    if code_path and language == 'python':
        dependency_graph = build_dependency_graph_python(code_path)
    elif repo_path:
        repo = Path(repo_path)
        py_files = list(repo.rglob("*.py"))
        if py_files:
            dependency_graph = build_dependency_graph_python(str(py_files[0]))
    
    # Get file structure
    file_structure = get_file_structure(repo_path, code_path)
    
    return {
        "file_hash": file_hash,
        "ast_data": ast_data,
        "dependency_graph": dependency_graph,
        "language": language or "python",
        "file_structure": file_structure
    }

