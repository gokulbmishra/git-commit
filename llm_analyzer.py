"""LLM-powered code impact analysis."""
import os
from typing import Dict, Any, List
import requests
import json


class LLMAnalyzer:
    def __init__(self, base_url: str, api_key: str, model: str):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.model = model
    
    def analyze_impact(self, commit_data: Dict[str, Any], affected_data: Dict[str, Any]) -> str:
        """
        Use LLM to analyze the impact of commit on repo B.
        """
        prompt = self._build_analysis_prompt(commit_data, affected_data)
        
        try:
            response = self._call_llm(prompt)
            return response
        except Exception as e:
            return f"Error calling LLM: {str(e)}"
    
    def _build_analysis_prompt(self, commit_data: Dict[str, Any], affected_data: Dict[str, Any]) -> str:
        """Build detailed prompt for LLM analysis."""
        prompt = f"""You are a code impact analyzer. Analyze how a commit in Repository A affects a forked Repository B.

## Commit Information (Repository A)
- **SHA**: {commit_data['sha'][:8]}
- **Message**: {commit_data['message']}
- **Author**: {commit_data['author']}
- **Date**: {commit_data['date']}
- **Files Changed**: {len(commit_data['files'])}

## Files Modified in Commit:
"""
        
        for file_info in commit_data['files'][:5]:  # Limit to first 5 files
            prompt += f"\n### {file_info['filename']}\n"
            prompt += f"- Status: {file_info['status']}\n"
            prompt += f"- Changes: +{file_info['additions']} -{file_info['deletions']}\n"
            if file_info.get('patch'):
                prompt += f"```diff\n{file_info['patch'][:500]}\n```\n"
        
        prompt += "\n## Impact on Repository B:\n"
        
        if affected_data['existing_files']:
            prompt += f"\n### Affected Files ({len(affected_data['existing_files'])} files exist in Repo B):\n"
            for file in affected_data['existing_files'][:3]:
                prompt += f"- **{file['filename']}**: {file['changes_in_a']} changes (+{file['additions']} -{file['deletions']})\n"
                
                # Include snippet of current content in repo B
                if file['filename'] in affected_data['file_contents']:
                    content = affected_data['file_contents'][file['filename']]
                    snippet = content[:800] if len(content) > 800 else content
                    prompt += f"\nCurrent content in Repo B:\n```\n{snippet}\n```\n"
        else:
            prompt += "\n### Affected Files\n- None of the modified files currently exist in Repo B. Provide guidance on how Repo B should incorporate or adapt these changes.\n"

        if affected_data['missing_files']:
            prompt += f"\n### Files NOT in Repo B ({len(affected_data['missing_files'])} files):\n"
            for file in affected_data['missing_files'][:3]:
                prompt += f"- {file['filename']} ({file['status']})\n"

        if affected_data.get('existing_dirs'):
            prompt += "\n### Directories present in Repo B:\n"
            for directory in affected_data['existing_dirs'][:3]:
                prompt += f"- {directory}\n"

        if affected_data.get('missing_dirs'):
            prompt += "\n### Directories missing in Repo B:\n"
            for directory in affected_data['missing_dirs'][:3]:
                prompt += f"- {directory}\n"

        prompt += """

## Your Task:
Provide a concise analysis covering:
1. **Impact Summary**: What does this commit change and why?
2. **Affected Logic**: Which functionality/logic in Repo B is impacted?
3. **Risk Assessment**: Low/Medium/High risk for Repo B
4. **Recommended Actions**: Should Repo B merge this? Any conflicts to watch?

Keep your response structured and under 300 words.
"""
        
        return prompt
    
    def _call_llm(self, prompt: str) -> str:
        """Call the LLM API endpoint."""
        url = f"{self.base_url}/chat/completions"
        
        headers = {
            "Content-Type": "application/json"
        }
        
        # Add Authorization header only if API key is provided
        if self.api_key and self.api_key.strip():
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert code reviewer and impact analyzer."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 1000
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            return result['choices'][0]['message']['content']
        except requests.exceptions.HTTPError as e:
            # Include response body in error for debugging
            error_detail = ""
            try:
                error_detail = f"\nResponse: {response.text[:500]}"
            except:
                pass
            raise Exception(f"HTTP {response.status_code}: {str(e)}{error_detail}")
