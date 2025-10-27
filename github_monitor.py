"""GitHub repository monitor - fetches commits from repo A."""
import os
from typing import List, Dict, Any, Optional
from github import Github, Repository
from datetime import datetime, timedelta


class GitHubMonitor:
    def __init__(self, token: str = None):
        """Initialize GitHub monitor. Token is optional for public repos."""
        if token:
            self.github = Github(token)
        else:
            # No authentication - works for public repos with lower rate limits
            self.github = Github()
    
    def parse_repo_url(self, url: str) -> tuple:
        """Extract owner and repo name from GitHub URL."""
        parts = url.rstrip('/').split('/')
        return parts[-2], parts[-1].replace('.git', '')
    
    def get_repository(self, repo_url: str) -> Repository.Repository:
        """Get GitHub repository object."""
        owner, repo_name = self.parse_repo_url(repo_url)
        return self.github.get_repo(f"{owner}/{repo_name}")
    
    def get_recent_commits(self, repo_url: str, since_hours: int = 24) -> List[Dict[str, Any]]:
        """Fetch recent commits from repository."""
        repo = self.get_repository(repo_url)
        since_date = datetime.now() - timedelta(hours=since_hours)
        
        commits = []
        for commit in repo.get_commits(since=since_date):
            commit_data = {
                'sha': commit.sha,
                'message': commit.commit.message,
                'author': commit.commit.author.name,
                'date': commit.commit.author.date.isoformat(),
                'url': commit.html_url,
                'files': []
            }
            
            # Get files changed in this commit
            for file in commit.files:
                commit_data['files'].append({
                    'filename': file.filename,
                    'status': file.status,
                    'additions': file.additions,
                    'deletions': file.deletions,
                    'changes': file.changes,
                    'patch': file.patch if hasattr(file, 'patch') else None
                })
            
            commits.append(commit_data)
        
        return commits
    
    def get_commit_by_sha(self, repo_url: str, sha: str) -> Dict[str, Any]:
        """Get detailed information about a specific commit."""
        repo = self.get_repository(repo_url)
        commit = repo.get_commit(sha)
        
        commit_data = {
            'sha': commit.sha,
            'message': commit.commit.message,
            'author': commit.commit.author.name,
            'date': commit.commit.author.date.isoformat(),
            'url': commit.html_url,
            'files': []
        }
        
        for file in commit.files:
            commit_data['files'].append({
                'filename': file.filename,
                'status': file.status,
                'additions': file.additions,
                'deletions': file.deletions,
                'changes': file.changes,
                'patch': file.patch if hasattr(file, 'patch') else None
            })
        
        return commit_data

    def get_commits_ahead(
        self,
        repo_a_url: str,
        repo_b_url: str,
        branch_a: Optional[str] = None,
        branch_b: Optional[str] = None,
        max_commits: int = 20,
    ) -> Dict[str, Any]:
        """Compare repo A against repo B and return commits ahead on repo A."""
        repo_a = self.get_repository(repo_a_url)
        repo_b = self.get_repository(repo_b_url)

        branch_a = branch_a or repo_a.default_branch
        branch_b = branch_b or repo_b.default_branch

        base = f"{repo_b.owner.login}:{branch_b}"
        head = f"{repo_a.owner.login}:{branch_a}"

        comparison = repo_a.compare(base, head)

        commits = []
        for commit in comparison.commits[:max_commits]:
            commits.append(self.get_commit_by_sha(repo_a_url, commit.sha))

        comparison_url = (
            f"{repo_a.html_url}/compare/{repo_b.owner.login}:{branch_b}...{branch_a}"
        )

        return {
            'ahead_by': comparison.ahead_by,
            'behind_by': comparison.behind_by,
            'total_commits': comparison.total_commits,
            'branch_a': branch_a,
            'branch_b': branch_b,
            'comparison_url': comparison_url,
            'commits': commits,
        }
