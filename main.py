#!/usr/bin/env python3
"""
Git Commit Impact Analyzer
Monitors commits in Repo A and analyzes their impact on forked Repo B using LLM.
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import argparse
import json
from datetime import datetime

from typing import Optional

from github_monitor import GitHubMonitor
from impact_analyzer import ImpactAnalyzer
from llm_analyzer import LLMAnalyzer


def load_config():
    """Load configuration from .env file."""
    load_dotenv()
    
    config = {
        'github_token': os.getenv('GITHUB_TOKEN'),  # Optional for public repos
        'repo_a_url': os.getenv('REPO_A_URL'),
        'repo_b_url': os.getenv('REPO_B_URL'),
        'llm_base_url': os.getenv('LLM_BASE_URL'),
        'llm_api_key': os.getenv('LLM_API_KEY'),
        'llm_model': os.getenv('LLM_MODEL'),
        'repo_a_path': os.getenv('REPO_A_PATH', './clones/repo-a'),
        'repo_b_path': os.getenv('REPO_B_PATH', './clones/repo-b'),
    }
    
    # Validate required fields (github_token and llm_api_key are optional)
    required = ['repo_a_url', 'repo_b_url', 'llm_base_url', 'llm_model']
    missing = [k for k in required if not config[k]]
    
    if missing:
        print(f"❌ Missing required configuration: {', '.join(missing)}")
        print("Please create a .env file based on .env.example")
        sys.exit(1)
    
    # Warn if no GitHub token (lower rate limits)
    if not config['github_token']:
        print("⚠️  No GitHub token provided - using unauthenticated access")
        print("   Rate limit: 60 requests/hour (vs 5000 with token)")
        print("   This works fine for public repos with light usage\n")
    
    return config


def print_separator():
    """Print a visual separator."""
    print("\n" + "="*80 + "\n")


def analyze_commit(commit_sha: str, config: dict):
    """Analyze a specific commit by SHA."""
    print(f"🔍 Analyzing commit: {commit_sha[:8]}...")
    
    # Initialize components
    monitor = GitHubMonitor(config['github_token'])
    analyzer = ImpactAnalyzer(config['repo_b_path'])
    llm = LLMAnalyzer(config['llm_base_url'], config['llm_api_key'], config['llm_model'])
    
    # Ensure repo B is cloned
    analyzer.ensure_repo_cloned(config['repo_b_url'])
    analyzer.update_repo()
    
    # Get commit details
    print(f"📥 Fetching commit details from Repo A...")
    commit_data = monitor.get_commit_by_sha(config['repo_a_url'], commit_sha)
    
    print(f"\n📋 Commit: {commit_data['message'][:60]}...")
    print(f"👤 Author: {commit_data['author']}")
    print(f"📅 Date: {commit_data['date']}")
    print(f"📁 Files changed: {len(commit_data['files'])}")
    
    # Analyze impact on repo B
    print(f"\n🔎 Analyzing impact on Repo B...")
    affected = analyzer.find_affected_files(commit_data['files'])
    
    print(f"✅ Files existing in Repo B: {len(affected['existing_files'])}")
    print(f"❌ Files not in Repo B: {len(affected['missing_files'])}")
    
    if affected['existing_files']:
        print("\n📂 Affected files in Repo B:")
        for file in affected['existing_files']:
            print(f"  - {file['filename']} ({file['status']}, {file['changes_in_a']} changes)")
    
    # Get LLM analysis
    print(f"\n🤖 Requesting LLM analysis...")
    analysis = llm.analyze_impact(commit_data, affected)
    
    print_separator()
    print("📊 LLM IMPACT ANALYSIS")
    print_separator()
    print(analysis)
    print_separator()
    
    # Save report
    report = {
        'timestamp': datetime.now().isoformat(),
        'commit': commit_data,
        'affected_files': affected,
        'llm_analysis': analysis
    }
    
    report_file = f"report_{commit_sha[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"💾 Report saved to: {report_file}")


def monitor_recent_commits(hours: Optional[int], config: dict):
    """Monitor commits, either by hours window or comparison vs repo B."""
    run_started = datetime.now()
    run_mode = 'comparison' if hours is None or hours <= 0 else 'recent'
    # Normalize hours (<=0 treated as None)
    if hours is not None and hours <= 0:
        hours = None

    monitor = GitHubMonitor(config['github_token'])
    analyzer = ImpactAnalyzer(config['repo_b_path'])
    llm = LLMAnalyzer(config['llm_base_url'], config['llm_api_key'], config['llm_model'])
    
    # Ensure repo B is cloned and up to date
    analyzer.ensure_repo_cloned(config['repo_b_url'])
    analyzer.update_repo()

    commits = []
    comparison_info = None
    
    if hours is None:
        print("🔍 Comparing Repo A against Repo B to find new commits...")
        comparison_info = monitor.get_commits_ahead(
            config['repo_a_url'],
            config['repo_b_url'],
        )
        ahead = comparison_info['ahead_by']
        behind = comparison_info['behind_by']
        print(
            f"📈 Repo A is {ahead} commits ahead of Repo B | Repo B ahead by {behind}"
        )
        print(f"🔗 Compare view: {comparison_info['comparison_url']}")
        commits = comparison_info['commits']
        if ahead == 0:
            print("✅ Repo B is already up to date with Repo A.")
            if behind > 0:
                print("ℹ️ Repo B has commits not yet in Repo A (behind).")
            return
        print(f"📋 Analyzing {len(commits)} commit(s) that Repo B is missing\n")
        if comparison_info['ahead_by'] > len(commits):
            print(
                f"⚠️ Showing first {len(commits)} commits (limit). Total ahead: {comparison_info['ahead_by']}"
            )
    else:
        print(f"🔍 Monitoring commits from last {hours} hour(s)...")
        print("📥 Fetching commits from Repo A...")
        commits = monitor.get_recent_commits(config['repo_a_url'], since_hours=hours)
        if not commits:
            print(f"✅ No commits found in the last {hours} hour(s).")
            return
        print(f"📋 Found {len(commits)} commit(s)\n")
    
    commit_reports = []

    for idx, commit_data in enumerate(commits, 1):
        print_separator()
        print(f"COMMIT {idx}/{len(commits)}: {commit_data['sha'][:8]}")
        print_separator()
        
        print(f"📝 Message: {commit_data['message'][:100]}...")
        print(f"👤 Author: {commit_data['author']}")
        print(f"📅 Date: {commit_data['date']}")
        print(f"📁 Files: {len(commit_data['files'])}")
        
        # Analyze impact
        affected = analyzer.find_affected_files(commit_data['files'])
        
        print(f"\n🔎 Impact on Repo B:")
        print(f"   Existing files: {len(affected['existing_files'])}")
        print(f"   Missing files: {len(affected['missing_files'])}")

        if affected['existing_files']:
            print(f"\n   Existing files impacted (up to 5):")
            for file in affected['existing_files'][:5]:
                print(f"    - {file['filename']} ({file['status']})")

        if affected['missing_files']:
            print(f"\n   Files absent in Repo B (up to 5):")
            for file in affected['missing_files'][:5]:
                print(f"    - {file['filename']} ({file['status']})")

        if affected.get('existing_dirs'):
            print(f"\n   Directories present in Repo B:")
            for directory in affected['existing_dirs'][:5]:
                print(f"    - {directory}")

        if affected.get('missing_dirs'):
            print(f"\n   Directories missing in Repo B:")
            for directory in affected['missing_dirs'][:5]:
                print(f"    - {directory}")

        # Always request LLM analysis for high-level summary
        print(f"\n   Getting LLM analysis...")
        analysis = llm.analyze_impact(commit_data, affected)
        print(f"\n{analysis}\n")

        # Save report
        report = {
            'timestamp': datetime.now().isoformat(),
            'commit': commit_data,
            'affected_files': affected,
            'llm_analysis': analysis
        }

        commit_reports.append(report)
        print("  📎 Added to run report")

    if not commit_reports:
        return

    run_metadata = {
        'run_started': run_started.isoformat(),
        'mode': run_mode,
        'repo_a': config['repo_a_url'],
        'repo_b': config['repo_b_url'],
        'commit_count': len(commit_reports)
    }

    if hours is not None:
        run_metadata['hours_window'] = hours

    if comparison_info:
        run_metadata['comparison'] = {
            key: comparison_info[key]
            for key in ['ahead_by', 'behind_by', 'total_commits', 'branch_a', 'branch_b', 'comparison_url']
        }

    aggregate_report = {
        'metadata': run_metadata,
        'commits': commit_reports
    }

    run_file = f"monitor_run_{run_started.strftime('%Y%m%d_%H%M%S')}.json"
    with open(run_file, 'w', encoding='utf-8') as f:
        json.dump(aggregate_report, f, indent=2, ensure_ascii=False)

    print(f"\n💾 Run report saved to: {run_file}")


def main():
    parser = argparse.ArgumentParser(
        description='Analyze GitHub commit impact on forked repository using LLM',
        epilog='Example: python main.py monitor --repo-a https://github.com/owner/repo-a --repo-b https://github.com/you/repo-b'
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Monitor command
    monitor_parser = subparsers.add_parser('monitor', help='Monitor upstream commits')
    monitor_parser.add_argument(
        '--hours',
        type=int,
        default=None,
        help='Look back this many hours for commits. If omitted, compare Repo A vs Repo B to find ahead commits.'
    )
    monitor_parser.add_argument(
        '--repo-a',
        type=str,
        help='Repository A URL (upstream). Overrides REPO_A_URL from .env'
    )
    monitor_parser.add_argument(
        '--repo-b',
        type=str,
        help='Repository B URL (forked). Overrides REPO_B_URL from .env'
    )
    
    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze specific commit')
    analyze_parser.add_argument('commit_sha', help='Commit SHA to analyze')
    analyze_parser.add_argument(
        '--repo-a',
        type=str,
        help='Repository A URL (upstream). Overrides REPO_A_URL from .env'
    )
    analyze_parser.add_argument(
        '--repo-b',
        type=str,
        help='Repository B URL (forked). Overrides REPO_B_URL from .env'
    )
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Load configuration from .env
    config = load_config()
    
    # Override with command-line arguments if provided
    if args.repo_a:
        config['repo_a_url'] = args.repo_a.strip()
        print(f"📌 Using Repo A from command line: {config['repo_a_url']}")
    if args.repo_b:
        config['repo_b_url'] = args.repo_b.strip()
        print(f"📌 Using Repo B from command line: {config['repo_b_url']}")
    
    print("🚀 Git Commit Impact Analyzer")
    print(f"📦 Repo A: {config['repo_a_url']}")
    print(f"📦 Repo B: {config['repo_b_url']}")
    print(f"🤖 LLM: {config['llm_model']}")
    print_separator()
    
    try:
        if args.command == 'monitor':
            monitor_recent_commits(args.hours, config)
        elif args.command == 'analyze':
            analyze_commit(args.commit_sha, config)
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
