"""
file_assistant.py - File scanning and organization.
ONLY touches directories the user has explicitly approved.
Never reads file contents - only metadata (name, size, type, date).
"""

import os
import shutil
from datetime import datetime
from pathlib import Path
from collections import defaultdict

from backend.database import upsert_file, search_files, get_files_by_type
from backend.transparency import tlog


# File type categories for organization suggestions
FILE_CATEGORIES = {
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".md", ".tex"},
    "Spreadsheets": {".xlsx", ".xls", ".csv", ".ods"},
    "Presentations": {".pptx", ".ppt", ".odp"},
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico", ".tiff"},
    "Videos": {".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm"},
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"},
    "Code": {".py", ".js", ".ts", ".java", ".cpp", ".c", ".h", ".html", ".css", ".json", ".xml", ".yaml", ".yml"},
    "Executables": {".exe", ".msi", ".bat", ".cmd", ".ps1"},
}


class FileAssistant:
    def __init__(self, allowed_directories: list[str] = None):
        self.allowed_directories = set(allowed_directories or [])

    def add_directory(self, directory: str) -> bool:
        """Add a directory to the allowed list (user must approve this)."""
        path = Path(directory)
        if path.exists() and path.is_dir():
            self.allowed_directories.add(str(path.resolve()))
            tlog.log(
                tlog.DIRECTORY_ACCESS,
                f"User approved directory access: {path.resolve()}",
            )
            return True
        return False

    def remove_directory(self, directory: str):
        """Remove a directory from the allowed list."""
        self.allowed_directories.discard(str(Path(directory).resolve()))

    def _is_allowed(self, path: str) -> bool:
        """Check if a path falls within an allowed directory."""
        resolved = str(Path(path).resolve())
        return any(resolved.startswith(d) for d in self.allowed_directories)

    def scan_directory(self, directory: str) -> dict:
        """
        Scan a directory and index file metadata.
        Returns a summary of what was found.
        """
        if not self._is_allowed(directory):
            tlog.log_error(
                "Directory access denied",
                f"Attempted to scan non-approved directory: {directory}",
            )
            return {"error": f"Directory not in approved list: {directory}"}

        path = Path(directory)
        if not path.exists():
            return {"error": f"Directory does not exist: {directory}"}

        tlog.log_file_scan(directory, 0)  # Will update count

        file_count = 0
        type_counts = defaultdict(int)
        total_size = 0

        try:
            for item in path.iterdir():
                if item.is_file():
                    ext = item.suffix.lower()
                    stat = item.stat()
                    file_size = stat.st_size
                    last_modified = datetime.fromtimestamp(stat.st_mtime).isoformat()

                    # Categorize
                    category = "Other"
                    for cat, extensions in FILE_CATEGORIES.items():
                        if ext in extensions:
                            category = cat
                            break

                    # Index metadata (NOT contents)
                    upsert_file(
                        file_path=str(item.resolve()),
                        file_name=item.name,
                        file_type=category,
                        file_size=file_size,
                        directory=directory,
                        last_modified=last_modified,
                    )

                    type_counts[category] += 1
                    total_size += file_size
                    file_count += 1

        except PermissionError as e:
            tlog.log_error("Permission denied during scan", str(e))
            return {"error": f"Permission denied: {e}"}

        # Update the audit log with actual count
        tlog.log_file_scan(directory, file_count)

        return {
            "directory": directory,
            "total_files": file_count,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "by_type": dict(type_counts),
        }

    def suggest_organization(self, directory: str) -> dict:
        """
        Analyze a directory and suggest how to organize files.
        Does NOT move anything - just suggests.
        """
        if not self._is_allowed(directory):
            return {"error": f"Directory not in approved list: {directory}"}

        path = Path(directory)
        if not path.exists():
            return {"error": f"Directory does not exist: {directory}"}

        suggestions = []
        files_by_category = defaultdict(list)

        for item in path.iterdir():
            if item.is_file():
                ext = item.suffix.lower()
                category = "Other"
                for cat, extensions in FILE_CATEGORIES.items():
                    if ext in extensions:
                        category = cat
                        break
                files_by_category[category].append(item.name)

        for category, files in files_by_category.items():
            if len(files) >= 2:  # Only suggest folders for 2+ files
                suggestions.append({
                    "action": f"Create '{category}' folder",
                    "files": files,
                    "reason": f"{len(files)} {category.lower()} files could be grouped together",
                })

        tlog.log(
            tlog.TOOL_CALL,
            f"Generated {len(suggestions)} organization suggestions for {directory}",
        )

        return {
            "directory": directory,
            "suggestions": suggestions,
            "total_categories": len(files_by_category),
        }

    def execute_organization(self, directory: str, category: str) -> dict:
        """
        Actually move files into category subfolders.
        Only executes with explicit user approval.
        """
        if not self._is_allowed(directory):
            return {"error": f"Directory not in approved list: {directory}"}

        path = Path(directory)
        target_dir = path / category
        moved = []

        extensions = FILE_CATEGORIES.get(category, set())
        if not extensions:
            return {"error": f"Unknown category: {category}"}

        target_dir.mkdir(exist_ok=True)

        for item in path.iterdir():
            if item.is_file() and item.suffix.lower() in extensions:
                dest = target_dir / item.name
                shutil.move(str(item), str(dest))
                tlog.log_file_move(str(item), str(dest))
                moved.append(item.name)

        return {
            "category": category,
            "moved_count": len(moved),
            "moved_files": moved,
            "destination": str(target_dir),
        }

    def search(self, query: str) -> list[dict]:
        """Search indexed files by name."""
        tlog.log(tlog.FILE_READ, f"File search: {query}", "")
        return search_files(query)

    def get_allowed_directories(self) -> list[str]:
        """Return the list of approved directories."""
        return list(self.allowed_directories)
