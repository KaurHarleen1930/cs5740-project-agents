"""
Built-in file operation tools for the agent.
All operations are sandboxed to the current working directory.
"""
import os
import re
from pathlib import Path
from typing import Dict, List, Union


class SecurityError(Exception):
    """Raised when a path validation fails"""
    pass


def validate_path(path_str: str) -> Path:
    """
    Validate that a path is within the current working directory.
    
    Args:
        path_str: Path string to validate
        
    Returns:
        Resolved Path object
        
    Raises:
        SecurityError: If path is outside working directory
    """
    try:
        resolved = Path(path_str).resolve()
        cwd = Path.cwd()
        
        # Check if resolved path starts with cwd
        if not str(resolved).startswith(str(cwd)):
            raise SecurityError(f"Access denied - path outside working directory: {path_str}")
        
        return resolved
    except Exception as e:
        if isinstance(e, SecurityError):
            raise
        raise SecurityError(f"Invalid path: {path_str} - {str(e)}")


def read_file(file_path: str) -> str:
    """
    Read and return the contents of a file.
    
    Args:
        file_path: Path to the file to read
        
    Returns:
        File contents as a string
    """
    try:
        safe_path = validate_path(file_path)
        
        if not safe_path.exists():
            return f"Error: File not found: {file_path}"
        
        if not safe_path.is_file():
            return f"Error: Path is not a file: {file_path}"
        
        # Read as text - may fail on binary files
        try:
            content = safe_path.read_text(encoding='utf-8')
            return content
        except UnicodeDecodeError:
            return f"Error: Cannot read binary file as text: {file_path}"
            
    except SecurityError as e:
        return f"Security Error: {str(e)}"
    except Exception as e:
        return f"Error reading file: {str(e)}"


def write_file(file_path: str, content: str) -> str:
    """
    Write content to a file, creating it if it doesn't exist.
    
    Args:
        file_path: Path to the file to write
        content: Content to write to the file
        
    Returns:
        Success message or error description
    """
    try:
        safe_path = validate_path(file_path)
        
        # Create parent directories if they don't exist
        safe_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write the content
        safe_path.write_text(content, encoding='utf-8')
        
        return f"Successfully wrote {len(content)} characters to {file_path}"
        
    except SecurityError as e:
        return f"Security Error: {str(e)}"
    except Exception as e:
        return f"Error writing file: {str(e)}"


def list_files(directory_path: str = ".", recursive: bool = False) -> str:
    """
    List files in a directory.
    
    Args:
        directory_path: Path to the directory to list (default: current directory)
        recursive: Whether to list files recursively
        
    Returns:
        Formatted list of files or error description
    """
    try:
        safe_path = validate_path(directory_path)
        
        if not safe_path.exists():
            return f"Error: Directory not found: {directory_path}"
        
        if not safe_path.is_dir():
            return f"Error: Path is not a directory: {directory_path}"
        
        files = []
        
        if recursive:
            # Recursive listing
            for item in safe_path.rglob("*"):
                if item.is_file():
                    rel_path = item.relative_to(safe_path)
                    files.append(str(rel_path))
        else:
            # Top-level listing only
            for item in safe_path.iterdir():
                if item.is_file():
                    files.append(item.name)
                elif item.is_dir():
                    files.append(f"{item.name}/")
        
        files.sort()
        
        if not files:
            return f"No files found in {directory_path}"
        
        result = f"Files in {directory_path}:\n"
        result += "\n".join(f"  - {f}" for f in files)
        return result
        
    except SecurityError as e:
        return f"Security Error: {str(e)}"
    except Exception as e:
        return f"Error listing files: {str(e)}"


def search_files(directory_path: str, pattern: str, case_sensitive: bool = False) -> str:
    """
    Search for a text pattern in files within a directory.
    
    Args:
        directory_path: Path to the directory to search in
        pattern: Text pattern to search for (plain text or regex)
        case_sensitive: Whether the search should be case-sensitive
        
    Returns:
        Formatted search results or error description
    """
    try:
        safe_path = validate_path(directory_path)
        
        if not safe_path.exists():
            return f"Error: Directory not found: {directory_path}"
        
        if not safe_path.is_dir():
            return f"Error: Path is not a directory: {directory_path}"
        
        # Compile regex pattern
        try:
            flags = 0 if case_sensitive else re.IGNORECASE
            regex = re.compile(pattern, flags)
        except re.error as e:
            return f"Error: Invalid regex pattern: {str(e)}"
        
        matches = []
        
        # Search all files recursively
        for file_path in safe_path.rglob("*"):
            if not file_path.is_file():
                continue
            
            try:
                content = file_path.read_text(encoding='utf-8')
                lines = content.split('\n')
                
                for line_num, line in enumerate(lines, 1):
                    if regex.search(line):
                        rel_path = file_path.relative_to(safe_path)
                        matches.append({
                            'file': str(rel_path),
                            'line': line_num,
                            'content': line.strip()
                        })
            except (UnicodeDecodeError, PermissionError):
                # Skip binary files or files we can't read
                continue
        
        if not matches:
            return f"No matches found for pattern '{pattern}' in {directory_path}"
        
        # Format results
        result = f"Found {len(matches)} match(es) for '{pattern}':\n\n"
        
        # Group by file
        current_file = None
        for match in matches:
            if match['file'] != current_file:
                current_file = match['file']
                result += f"\n{current_file}:\n"
            result += f"  Line {match['line']}: {match['content']}\n"
        
        return result
        
    except SecurityError as e:
        return f"Security Error: {str(e)}"
    except Exception as e:
        return f"Error searching files: {str(e)}"


# Tool schemas for OpenAI function calling
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file. The file must be within the current working directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the file to read, relative to current directory"
                    }
                },
                "required": ["file_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write content to a file, creating it if it doesn't exist. The file must be within the current working directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "Path to the file to write, relative to current directory"
                    },
                    "content": {
                        "type": "string",
                        "description": "Content to write to the file"
                    }
                },
                "required": ["file_path", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files in a directory. Default is current directory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory_path": {
                        "type": "string",
                        "description": "Path to the directory to list (default: current directory)",
                        "default": "."
                    },
                    "recursive": {
                        "type": "boolean",
                        "description": "Whether to list files recursively",
                        "default": False
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search for a text pattern in files within a directory. Supports regex patterns.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory_path": {
                        "type": "string",
                        "description": "Path to the directory to search in"
                    },
                    "pattern": {
                        "type": "string",
                        "description": "Text pattern to search for (plain text or regex)"
                    },
                    "case_sensitive": {
                        "type": "boolean",
                        "description": "Whether the search should be case-sensitive",
                        "default": False
                    }
                },
                "required": ["directory_path", "pattern"]
            }
        }
    }
]


# Tool dispatch dictionary for safe execution
TOOL_FUNCTIONS = {
    "read_file": read_file,
    "write_file": write_file,
    "list_files": list_files,
    "search_files": search_files
}
