"""Analyze impact of commits on forked repository."""
import os
from typing import List, Dict, Any, Set
from pathlib import Path
import git


class ImpactAnalyzer:
    def __init__(self, repo_b_path: str):
        """Initialize with path to local clone of repo B."""
        self.repo_b_path = Path(repo_b_path)
        self.repo = None
        if self.repo_b_path.exists():
            self.repo = git.Repo(repo_b_path)
    
    def ensure_repo_cloned(self, repo_url: str) -> None:
        """Clone repo B if not already present."""
        if not self.repo_b_path.exists():
            print(f"Cloning {repo_url} to {self.repo_b_path}...")
            self.repo_b_path.parent.mkdir(parents=True, exist_ok=True)
            self.repo = git.Repo.clone_from(repo_url, self.repo_b_path)
            print("Clone complete.")
        else:
            print(f"Repository already exists at {self.repo_b_path}")
            if self.repo is None:
                self.repo = git.Repo(self.repo_b_path)
    
    def update_repo(self) -> None:
        """Pull latest changes from remote."""
        if self.repo:
            print("Updating repository...")
            origin = self.repo.remotes.origin
            origin.pull()
            print("Update complete.")
    
    def find_affected_files(self, commit_files: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Identify which files from commit exist in repo B and their current state.
        Returns dict with affected files and their content.
        """
        affected = {
            'existing_files': [],
            'missing_files': [],
            'file_contents': {},
            'existing_dirs': set(),
            'missing_dirs': set()
        }
        
        for file_info in commit_files:
            filename = file_info['filename']
            file_path = self.repo_b_path / filename
            
            if file_path.exists():
                affected['existing_files'].append({
                    'filename': filename,
                    'status': file_info['status'],
                    'changes_in_a': file_info['changes'],
                    'additions': file_info['additions'],
                    'deletions': file_info['deletions']
                })
                parent_dir = str(Path(filename).parent)
                if parent_dir and parent_dir != '.':
                    affected['existing_dirs'].add(parent_dir)
                
                # Read current content from repo B
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        affected['file_contents'][filename] = f.read()
                except Exception as e:
                    affected['file_contents'][filename] = f"[Error reading file: {e}]"
            else:
                affected['missing_files'].append({
                    'filename': filename,
                    'status': file_info['status'],
                    'note': 'File does not exist in repo B'
                })
                parent_dir = str(Path(filename).parent)
                if parent_dir and parent_dir != '.':
                    affected['missing_dirs'].add(parent_dir)
        
        affected['existing_dirs'] = sorted(affected['existing_dirs'])
        affected['missing_dirs'] = sorted(affected['missing_dirs'])
        return affected
    
    def get_related_files(self, affected_files: List[str], max_depth: int = 2) -> Set[str]:
        """
        Find related files that might be impacted (imports, dependencies).
        Simple heuristic: find files in same directory and parent directories.
        """
        related = set()
        
        for filename in affected_files:
            file_path = Path(filename)
            
            # Add files in same directory
            dir_path = self.repo_b_path / file_path.parent
            if dir_path.exists() and dir_path.is_dir():
                for item in dir_path.iterdir():
                    if item.is_file():
                        rel_path = item.relative_to(self.repo_b_path)
                        related.add(str(rel_path))
        
        return related
