# Git Commit Impact Analyzer

Automatically detect commits in GitHub repository A, identify their impact on forked repository B, and use LLM AI to analyze and summarize affected files and logic.

## Features

- 🔍 **Monitor commits** from upstream repository (Repo A)
- 📊 **Identify impact** on your forked repository (Repo B)
- 🤖 **LLM-powered analysis** using your custom LLM endpoint
- 📝 **Detailed reports** with affected files and risk assessment
- 💾 **JSON exports** for further processing

## Installation

1. **Clone or navigate to this directory**
   ```bash
   cd C:\Users\ASUS\Downloads\git_commit
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**
   - Copy `.env.example` to `.env`
   - Fill in your credentials:
     ```env
     # GitHub token is OPTIONAL for public repos
     GITHUB_TOKEN=
     REPO_A_URL=https://github.com/owner/upstream-repo
     REPO_B_URL=https://github.com/your-username/forked-repo
     
     LLM_BASE_URL=https://litellm-prod-909645453767.asia-south1.run.app
     LLM_API_KEY=sk-your-key
     LLM_MODEL=litellm_proxy/qwen/qwen3-coder-480b-a35b-instruct-maas
     ```

4. **GitHub Token (Optional)**
   - **For public repos**: Leave `GITHUB_TOKEN` empty - works fine!
   - **For private repos or heavy usage**: Get a token
     - Go to https://github.com/settings/tokens
     - Generate a Personal Access Token with `repo` scope
     - Add it to your `.env` file
   - **Rate limits**:
     - Without token: 60 requests/hour
     - With token: 5,000 requests/hour

## Usage

### Monitor Recent Commits

**Mode A: Compare upstream vs fork (default)**
```bash
python main.py monitor
python main.py monitor --repo-a https://github.com/owner/upstream --repo-b https://github.com/you/fork
```
- No `--hours` flag → compares Repo A vs Repo B
- Shows how many commits Repo A is ahead/behind Repo B
- Lists each missing commit and runs LLM analysis

**Mode B: Time window scan**
```bash
python main.py monitor --hours 48
python main.py monitor --hours 72 --repo-a https://github.com/owner/upstream --repo-b https://github.com/you/fork
```
- Use `--hours` to fetch commits made in the last N hours

### Analyze Specific Commit

**Using repositories from .env:**
```bash
python main.py analyze abc123def456
```

**Using repositories from command line:**
```bash
python main.py analyze abc123def456 --repo-a https://github.com/owner/upstream --repo-b https://github.com/you/fork
```

### Command-Line Arguments

- `--repo-a URL`: Repository A (upstream) - overrides REPO_A_URL from .env
- `--repo-b URL`: Repository B (forked) - overrides REPO_B_URL from .env
- `--hours N`: When provided, fetch commits from the past N hours; otherwise compare branches

**Priority**: Command-line arguments > .env configuration

## How It Works

1. **Fetch Commits**: Uses GitHub API to get commits from Repo A
2. **Clone Repo B**: Automatically clones your forked repo (if not present)
3. **Match Files**: Identifies which changed files exist in Repo B
4. **LLM Analysis**: Sends file diffs and context to your LLM endpoint
5. **Generate Report**: Creates detailed JSON reports with:
   - Commit metadata
   - Affected files list
   - Current file contents from Repo B
   - LLM impact analysis and recommendations

## Output

Reports are saved as JSON files:
- `report_abc123de_20250127_130000.json`

Each report contains:
- Full commit details
- List of affected files in Repo B
- File contents and diffs
- LLM analysis with risk assessment

## Example Output

```
🚀 Git Commit Impact Analyzer
📦 Repo A: https://github.com/owner/upstream-repo
📦 Repo B: https://github.com/you/forked-repo
🤖 LLM: litellm_proxy/qwen/qwen3-coder-480b-a35b-instruct-maas

🔍 Analyzing commit: abc123de...
📥 Fetching commit details from Repo A...

📋 Commit: Fix authentication bug in login handler
👤 Author: John Doe
📅 Date: 2025-01-27T08:30:00
📁 Files changed: 3

🔎 Analyzing impact on Repo B...
✅ Files existing in Repo B: 2
❌ Files not in Repo B: 1

📂 Affected files in Repo B:
  - src/auth/login.py (modified, 15 changes)
  - tests/test_auth.py (modified, 8 changes)

🤖 Requesting LLM analysis...

📊 LLM IMPACT ANALYSIS
================================================================================

**Impact Summary**: This commit fixes a critical authentication bug...
**Affected Logic**: Login validation and session management...
**Risk Assessment**: Medium - requires testing before merge
**Recommended Actions**: Review changes carefully, run test suite...

💾 Report saved to: report_abc123de_20250127_130000.json
```

## Project Structure

```
git_commit/
├── main.py                 # Main CLI application
├── github_monitor.py       # GitHub API integration
├── impact_analyzer.py      # File impact analysis
├── llm_analyzer.py         # LLM integration
├── requirements.txt        # Python dependencies
├── .env.example           # Configuration template
├── .env                   # Your configuration (create this)
└── README.md              # This file
```

## Troubleshooting

**GitHub API rate limit**
- Use a GitHub token (increases limit to 5000/hour)
- Check remaining: `curl -H "Authorization: token YOUR_TOKEN" https://api.github.com/rate_limit`

**LLM timeout**
- Increase timeout in `llm_analyzer.py` (default: 60s)
- Check your LLM endpoint is accessible

**Repository clone fails**
- Ensure you have git installed
- Check repository URLs are correct
- Verify you have access to both repositories

## Requirements

- Python 3.8+
- Git installed and in PATH
- GitHub Personal Access Token
- Access to LLM endpoint

## License

MIT
