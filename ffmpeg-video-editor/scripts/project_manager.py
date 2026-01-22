#!/usr/bin/env python3
"""
Project Manager - State persistence for video editing sessions.
Maintains project state across commands for seamless multi-step workflows.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Any

DEFAULT_OUTPUT_DIR = r"D:\Edited_Videos"
STATE_FILE = "project_state.json"

DEFAULT_PRESETS = {
    "youtube-ready": [
        "silence_trim", "normalize_audio", "chapter_detect",
        "youtube_encode", "generate_metadata", "extract_thumbnails"
    ],
    "quick-cleanup": [
        "silence_trim", "normalize_audio", "remove_clicks"
    ],
    "screen-recording-pro": [
        "remove_clicks", "reduce_keyboard_noise", "silence_trim",
        "add_intro", "add_outro", "chapter_detect", "youtube_encode"
    ]
}


class ProjectManager:
    """Manages project state for video editing sessions."""
    
    def __init__(self, output_dir: str = DEFAULT_OUTPUT_DIR):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = self.output_dir / STATE_FILE
        self.state = self._load_state()
    
    def _load_state(self) -> Dict[str, Any]:
        """Load existing state or create new."""
        if self.state_path.exists():
            try:
                with open(self.state_path, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return self._default_state()
    
    def _default_state(self) -> Dict[str, Any]:
        """Return default project state."""
        return {
            "source_file": None,
            "output_dir": str(self.output_dir),
            "working_files": [],
            "operations_applied": [],
            "current_preview": None,
            "presets": DEFAULT_PRESETS.copy(),
            "last_modified": None,
            "metadata": {}
        }
    
    def save_state(self) -> None:
        """Persist state to disk."""
        self.state["last_modified"] = datetime.now().isoformat()
        with open(self.state_path, 'w') as f:
            json.dump(self.state, f, indent=2)
    
    def set_source(self, source_path: str) -> None:
        """Set the current source file."""
        self.state["source_file"] = str(Path(source_path).resolve())
        self.state["operations_applied"] = []
        self.state["working_files"] = []
        self.save_state()
    
    def get_source(self) -> Optional[str]:
        """Get current source file path."""
        return self.state.get("source_file")
    
    def add_operation(self, operation: str, params: Dict = None) -> None:
        """Record an applied operation."""
        self.state["operations_applied"].append({
            "operation": operation,
            "params": params or {},
            "timestamp": datetime.now().isoformat()
        })
        self.save_state()
    
    def add_working_file(self, file_path: str) -> None:
        """Track an intermediate working file."""
        self.state["working_files"].append(str(file_path))
        self.save_state()
    
    def get_latest_working_file(self) -> Optional[str]:
        """Get the most recent working file (or source if none)."""
        if self.state["working_files"]:
            return self.state["working_files"][-1]
        return self.state.get("source_file")
    
    def set_preview(self, preview_path: str) -> None:
        """Set current preview file."""
        self.state["current_preview"] = str(preview_path)
        self.save_state()
    
    def get_preview(self) -> Optional[str]:
        """Get current preview file path."""
        return self.state.get("current_preview")
    
    def add_preset(self, name: str, operations: List[str]) -> None:
        """Add or update a preset."""
        self.state["presets"][name] = operations
        self.save_state()
    
    def get_preset(self, name: str) -> Optional[List[str]]:
        """Get operations for a preset."""
        return self.state["presets"].get(name)
    
    def list_presets(self) -> Dict[str, List[str]]:
        """List all available presets."""
        return self.state["presets"]
    
    def set_metadata(self, key: str, value: Any) -> None:
        """Store metadata about the project."""
        self.state["metadata"][key] = value
        self.save_state()
    
    def get_metadata(self, key: str) -> Any:
        """Retrieve project metadata."""
        return self.state["metadata"].get(key)
    
    def generate_output_path(self, original_name: str, suffix: str = "final") -> str:
        """Generate output filename with date prefix."""
        date_str = datetime.now().strftime("%Y%m%d")
        base_name = Path(original_name).stem
        return str(self.output_dir / f"{date_str}_{base_name}_{suffix}.mp4")
    
    def reset(self) -> None:
        """Reset project state."""
        self.state = self._default_state()
        self.save_state()
    
    def cleanup_working_files(self, keep_final: bool = True) -> List[str]:
        """Remove intermediate working files."""
        removed = []
        for f in self.state["working_files"]:
            if keep_final and f == self.state["working_files"][-1]:
                continue
            try:
                Path(f).unlink()
                removed.append(f)
            except OSError:
                pass
        self.state["working_files"] = [f for f in self.state["working_files"] if f not in removed]
        self.save_state()
        return removed
    
    def get_summary(self) -> str:
        """Get a human-readable project summary."""
        lines = ["=== Project State ==="]
        lines.append(f"Source: {self.state.get('source_file', 'Not set')}")
        lines.append(f"Output Dir: {self.state.get('output_dir')}")
        lines.append(f"Working Files: {len(self.state.get('working_files', []))}")
        lines.append(f"Operations Applied: {len(self.state.get('operations_applied', []))}")
        for op in self.state.get("operations_applied", []):
            lines.append(f"  - {op['operation']}")
        lines.append(f"Current Preview: {self.state.get('current_preview', 'None')}")
        lines.append(f"Last Modified: {self.state.get('last_modified', 'Never')}")
        return "\n".join(lines)


def main():
    """CLI interface for project manager."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Video Project Manager")
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR, help="Output directory")
    subparsers = parser.add_subparsers(dest="command")
    
    # Status command
    subparsers.add_parser("status", help="Show project status")
    
    # Set source command
    set_source = subparsers.add_parser("set-source", help="Set source file")
    set_source.add_argument("file", help="Source video file")
    
    # Reset command
    subparsers.add_parser("reset", help="Reset project state")
    
    # List presets command
    subparsers.add_parser("presets", help="List available presets")
    
    args = parser.parse_args()
    pm = ProjectManager(args.output_dir)
    
    if args.command == "status":
        print(pm.get_summary())
    elif args.command == "set-source":
        pm.set_source(args.file)
        print(f"Source set to: {args.file}")
    elif args.command == "reset":
        pm.reset()
        print("Project state reset.")
    elif args.command == "presets":
        for name, ops in pm.list_presets().items():
            print(f"{name}: {', '.join(ops)}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
