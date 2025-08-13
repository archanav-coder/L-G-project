"""
Google LLM client for analyzing Excel changes
"""
import logging
from typing import Dict, Any, Optional
import google.generativeai as genai
from src.config import settings

logger = logging.getLogger(__name__)

class GoogleLLMClient:
    """Client for interacting with Google's Generative AI API"""
    
    def __init__(self):
        """Initialize the Google LLM client"""
        if not settings.google_api_key:
            raise ValueError("Google API key is required")
        
        genai.configure(api_key=settings.google_api_key)
        self.model = genai.GenerativeModel('gemini-pro')
        logger.info("Google LLM client initialized")
    
    async def analyze_changes(self, changes_data: Dict[str, Any]) -> str:
        """
        Analyze detected changes using Google's LLM
        
        Args:
            changes_data: Dictionary containing change information
            
        Returns:
            Analysis summary from the LLM
        """
        try:
            prompt = self._create_analysis_prompt(changes_data)
            response = self.model.generate_content(prompt)
            
            logger.info("Successfully analyzed changes with Google LLM")
            return response.text
            
        except Exception as e:
            logger.error(f"Error analyzing changes with Google LLM: {e}")
            return f"Error analyzing changes: {str(e)}"
    
    def _create_analysis_prompt(self, changes_data: Dict[str, Any]) -> str:
        """
        Create a structured prompt for the LLM to analyze changes
        
        Args:
            changes_data: Dictionary containing change information
            
        Returns:
            Formatted prompt string
        """
        added_rows = changes_data.get('added_rows', [])
        modified_rows = changes_data.get('modified_rows', [])
        deleted_rows = changes_data.get('deleted_rows', [])
        
        prompt = f"""
        Please analyze the following changes detected in an Excel master sheet:

        ADDED ROWS ({len(added_rows)}):
        {self._format_rows_for_prompt(added_rows)}

        MODIFIED ROWS ({len(modified_rows)}):
        {self._format_rows_for_prompt(modified_rows)}

        DELETED ROWS ({len(deleted_rows)}):
        {self._format_rows_for_prompt(deleted_rows)}

        Please provide:
        1. A summary of the changes
        2. Key patterns or trends in the changes
        3. Any potential data quality issues
        4. Recommendations for data validation
        5. Business impact assessment

        Format your response in a clear, structured manner.
        """
        
        return prompt
    
    def _format_rows_for_prompt(self, rows: list) -> str:
        """
        Format row data for inclusion in the LLM prompt
        
        Args:
            rows: List of row data
            
        Returns:
            Formatted string representation
        """
        if not rows:
            return "None"
        
        formatted_rows = []
        for i, row in enumerate(rows[:10]):  # Limit to first 10 rows to avoid token limits
            formatted_rows.append(f"Row {i+1}: {row}")
        
        if len(rows) > 10:
            formatted_rows.append(f"... and {len(rows) - 10} more rows")
        
        return "\n".join(formatted_rows)
    
    async def categorize_changes(self, changes_data: Dict[str, Any]) -> Dict[str, str]:
        """
        Categorize changes into business-relevant categories
        
        Args:
            changes_data: Dictionary containing change information
            
        Returns:
            Dictionary with categorization results
        """
        try:
            prompt = f"""
            Categorize the following Excel changes into business categories:
            
            Changes: {changes_data}
            
            Please categorize into:
            - Data Entry Corrections
            - New Business Records
            - Data Updates
            - Deletions/Removals
            - Data Quality Issues
            - Other
            
            Return only a JSON object with categories as keys and counts as values.
            """
            
            response = self.model.generate_content(prompt)
            logger.info("Successfully categorized changes")
            
            # Parse the response - in a real implementation, you'd want more robust parsing
            return {"analysis": response.text}
            
        except Exception as e:
            logger.error(f"Error categorizing changes: {e}")
            return {"error": str(e)}
