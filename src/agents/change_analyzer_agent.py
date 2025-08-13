"""
Change Analyzer Agent - Analyzes detected changes using Google LLM
"""
import asyncio
import logging
from typing import Dict, Any, List, Optional

from .base_agent import BaseAgent
from src.llm import GoogleLLMClient
from src.config import settings

logger = logging.getLogger(__name__)

class ChangeAnalyzerAgent(BaseAgent):
    """Agent responsible for analyzing changes using Google's LLM API"""
    
    def __init__(self):
        """Initialize the Change Analyzer Agent"""
        super().__init__(
            agent_id="change_analyzer_001",
            name="Change Analyzer Agent"
        )
        
        # Initialize LLM client
        try:
            self.llm_client = GoogleLLMClient()
            self.llm_available = True
        except Exception as e:
            logger.error(f"Failed to initialize Google LLM client: {e}")
            self.llm_client = None
            self.llm_available = False
        
        logger.info("Change Analyzer Agent initialized")
    
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute an analysis task
        
        Args:
            task: Task dictionary with analysis details
            
        Returns:
            Analysis results
        """
        try:
            self.update_status("executing")
            
            if not self.llm_available:
                return {
                    "success": False,
                    "error": "Google LLM client not available",
                    "agent_id": self.agent_id
                }
            
            operation = task.get("operation", "analyze_changes")
            
            if operation == "analyze_changes":
                return await self._analyze_changes(task)
            elif operation == "categorize_changes":
                return await self._categorize_changes(task)
            elif operation == "generate_summary":
                return await self._generate_summary(task)
            elif operation == "assess_impact":
                return await self._assess_business_impact(task)
            else:
                raise ValueError(f"Unknown operation: {operation}")
                
        except Exception as e:
            logger.error(f"Error executing analysis task: {e}")
            self.update_status("error")
            return {
                "success": False,
                "error": str(e),
                "agent_id": self.agent_id
            }
    
    async def _analyze_changes(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze changes using Google LLM
        
        Args:
            task: Task with changes data
            
        Returns:
            Analysis results
        """
        try:
            self.log_activity("Starting change analysis with Google LLM")
            
            changes_data = task.get("changes_data")
            if not changes_data:
                raise ValueError("No changes data provided for analysis")
            
            # Prepare changes for analysis
            prepared_changes = self._prepare_changes_for_analysis(changes_data)
            
            # Get LLM analysis
            analysis = await self.llm_client.analyze_changes(prepared_changes)
            
            # Process and structure the analysis
            structured_analysis = self._structure_analysis_result(analysis)
            
            self.update_status("completed")
            self.log_activity("Change analysis completed")
            
            return {
                "success": True,
                "analysis": structured_analysis,
                "raw_analysis": analysis,
                "changes_analyzed": self._count_total_changes(changes_data),
                "agent_id": self.agent_id
            }
            
        except Exception as e:
            logger.error(f"Error analyzing changes: {e}")
            raise
    
    async def _categorize_changes(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Categorize changes into business-relevant categories
        
        Args:
            task: Task with changes data
            
        Returns:
            Categorization results
        """
        try:
            self.log_activity("Starting change categorization")
            
            changes_data = task.get("changes_data")
            if not changes_data:
                raise ValueError("No changes data provided for categorization")
            
            # Get categorization from LLM
            categorization = await self.llm_client.categorize_changes(changes_data)
            
            # Add additional categorization logic if needed
            enhanced_categorization = self._enhance_categorization(categorization, changes_data)
            
            self.update_status("completed")
            self.log_activity("Change categorization completed")
            
            return {
                "success": True,
                "categorization": enhanced_categorization,
                "agent_id": self.agent_id
            }
            
        except Exception as e:
            logger.error(f"Error categorizing changes: {e}")
            raise
    
    async def _generate_summary(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a summary of changes
        
        Args:
            task: Task with changes data
            
        Returns:
            Summary results
        """
        try:
            self.log_activity("Generating change summary")
            
            changes_data = task.get("changes_data")
            if not changes_data:
                raise ValueError("No changes data provided for summary")
            
            # Generate basic summary
            basic_summary = self._generate_basic_summary(changes_data)
            
            # Enhance with LLM if available
            if self.llm_available:
                enhanced_summary = await self._enhance_summary_with_llm(basic_summary, changes_data)
            else:
                enhanced_summary = basic_summary
            
            self.update_status("completed")
            self.log_activity("Summary generation completed")
            
            return {
                "success": True,
                "summary": enhanced_summary,
                "agent_id": self.agent_id
            }
            
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            raise
    
    async def _assess_business_impact(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assess the business impact of changes
        
        Args:
            task: Task with changes data
            
        Returns:
            Impact assessment results
        """
        try:
            self.log_activity("Assessing business impact")
            
            changes_data = task.get("changes_data")
            if not changes_data:
                raise ValueError("No changes data provided for impact assessment")
            
            # Basic impact assessment
            basic_impact = self._assess_basic_impact(changes_data)
            
            # Enhanced assessment with LLM
            if self.llm_available:
                enhanced_impact = await self._enhance_impact_with_llm(basic_impact, changes_data)
            else:
                enhanced_impact = basic_impact
            
            self.update_status("completed")
            self.log_activity("Business impact assessment completed")
            
            return {
                "success": True,
                "impact_assessment": enhanced_impact,
                "agent_id": self.agent_id
            }
            
        except Exception as e:
            logger.error(f"Error assessing business impact: {e}")
            raise
    
    def _prepare_changes_for_analysis(self, changes_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepare changes data for LLM analysis
        
        Args:
            changes_data: Raw changes data
            
        Returns:
            Prepared changes data
        """
        # Limit the amount of data sent to LLM to avoid token limits
        prepared = {
            "summary": changes_data.get("summary", {}),
            "sample_added_rows": changes_data.get("added_rows", [])[:5],
            "sample_modified_rows": changes_data.get("modified_rows", [])[:5],
            "sample_deleted_rows": changes_data.get("deleted_rows", [])[:5],
            "metadata": changes_data.get("metadata", {})
        }
        
        return prepared
    
    def _structure_analysis_result(self, analysis: str) -> Dict[str, Any]:
        """
        Structure the LLM analysis result
        
        Args:
            analysis: Raw analysis text from LLM
            
        Returns:
            Structured analysis
        """
        # Basic structuring - in a real implementation, you might use
        # more sophisticated parsing or ask the LLM for structured output
        return {
            "full_analysis": analysis,
            "key_insights": self._extract_key_insights(analysis),
            "recommendations": self._extract_recommendations(analysis),
            "data_quality_issues": self._extract_data_quality_issues(analysis)
        }
    
    def _extract_key_insights(self, analysis: str) -> List[str]:
        """Extract key insights from analysis text"""
        # Simple extraction - could be enhanced with NLP
        insights = []
        lines = analysis.split('\n')
        for line in lines:
            if any(keyword in line.lower() for keyword in ['insight', 'trend', 'pattern', 'significant']):
                insights.append(line.strip())
        return insights[:5]  # Limit to top 5
    
    def _extract_recommendations(self, analysis: str) -> List[str]:
        """Extract recommendations from analysis text"""
        recommendations = []
        lines = analysis.split('\n')
        for line in lines:
            if any(keyword in line.lower() for keyword in ['recommend', 'suggest', 'should', 'consider']):
                recommendations.append(line.strip())
        return recommendations[:5]  # Limit to top 5
    
    def _extract_data_quality_issues(self, analysis: str) -> List[str]:
        """Extract data quality issues from analysis text"""
        issues = []
        lines = analysis.split('\n')
        for line in lines:
            if any(keyword in line.lower() for keyword in ['issue', 'problem', 'error', 'inconsistent', 'missing']):
                issues.append(line.strip())
        return issues[:5]  # Limit to top 5
    
    def _enhance_categorization(self, categorization: Dict[str, Any], changes_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhance LLM categorization with additional logic
        
        Args:
            categorization: LLM categorization result
            changes_data: Original changes data
            
        Returns:
            Enhanced categorization
        """
        enhanced = categorization.copy()
        
        # Add quantitative analysis
        summary = changes_data.get("summary", {})
        enhanced["quantitative_analysis"] = {
            "total_changes": summary.get("total_added", 0) + summary.get("total_modified", 0) + summary.get("total_deleted", 0),
            "addition_percentage": self._calculate_percentage(summary.get("total_added", 0), changes_data),
            "modification_percentage": self._calculate_percentage(summary.get("total_modified", 0), changes_data),
            "deletion_percentage": self._calculate_percentage(summary.get("total_deleted", 0), changes_data)
        }
        
        return enhanced
    
    def _generate_basic_summary(self, changes_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a basic summary without LLM
        
        Args:
            changes_data: Changes data
            
        Returns:
            Basic summary
        """
        summary = changes_data.get("summary", {})
        
        return {
            "overview": {
                "total_changes": summary.get("total_added", 0) + summary.get("total_modified", 0) + summary.get("total_deleted", 0),
                "additions": summary.get("total_added", 0),
                "modifications": summary.get("total_modified", 0),
                "deletions": summary.get("total_deleted", 0),
                "change_percentage": summary.get("change_percentage", 0)
            },
            "severity": self._assess_change_severity(summary),
            "file_info": changes_data.get("metadata", {})
        }
    
    async def _enhance_summary_with_llm(self, basic_summary: Dict[str, Any], changes_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhance basic summary with LLM insights
        
        Args:
            basic_summary: Basic summary
            changes_data: Changes data
            
        Returns:
            Enhanced summary
        """
        try:
            # Create a focused prompt for summary enhancement
            prompt = f"""
            Please enhance this change summary with insights:
            
            Basic Summary: {basic_summary}
            
            Provide a brief executive summary and key takeaways.
            """
            
            # Get LLM enhancement (simplified for this example)
            analysis = await self.llm_client.analyze_changes(self._prepare_changes_for_analysis(changes_data))
            
            enhanced_summary = basic_summary.copy()
            enhanced_summary["llm_insights"] = analysis[:500]  # Truncate for brevity
            
            return enhanced_summary
            
        except Exception as e:
            logger.error(f"Error enhancing summary with LLM: {e}")
            return basic_summary
    
    def _assess_basic_impact(self, changes_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assess basic business impact without LLM
        
        Args:
            changes_data: Changes data
            
        Returns:
            Basic impact assessment
        """
        summary = changes_data.get("summary", {})
        total_changes = summary.get("total_added", 0) + summary.get("total_modified", 0) + summary.get("total_deleted", 0)
        change_percentage = summary.get("change_percentage", 0)
        
        # Simple impact classification
        if change_percentage > 20:
            impact_level = "high"
        elif change_percentage > 5:
            impact_level = "medium"
        else:
            impact_level = "low"
        
        return {
            "impact_level": impact_level,
            "change_magnitude": total_changes,
            "change_percentage": change_percentage,
            "risk_factors": self._identify_risk_factors(changes_data),
            "attention_required": impact_level in ["high", "medium"]
        }
    
    async def _enhance_impact_with_llm(self, basic_impact: Dict[str, Any], changes_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhance impact assessment with LLM analysis
        
        Args:
            basic_impact: Basic impact assessment
            changes_data: Changes data
            
        Returns:
            Enhanced impact assessment
        """
        try:
            enhanced_impact = basic_impact.copy()
            
            # Get detailed analysis from LLM
            analysis = await self.llm_client.analyze_changes(self._prepare_changes_for_analysis(changes_data))
            
            # Extract business impact insights
            enhanced_impact["detailed_analysis"] = analysis[:300]  # Truncate for brevity
            enhanced_impact["llm_risk_assessment"] = "Available in detailed analysis"
            
            return enhanced_impact
            
        except Exception as e:
            logger.error(f"Error enhancing impact assessment with LLM: {e}")
            return basic_impact
    
    def _assess_change_severity(self, summary: Dict[str, Any]) -> str:
        """Assess the severity of changes"""
        change_percentage = summary.get("change_percentage", 0)
        
        if change_percentage > 50:
            return "critical"
        elif change_percentage > 20:
            return "high"
        elif change_percentage > 5:
            return "medium"
        else:
            return "low"
    
    def _identify_risk_factors(self, changes_data: Dict[str, Any]) -> List[str]:
        """Identify potential risk factors in changes"""
        risk_factors = []
        summary = changes_data.get("summary", {})
        
        if summary.get("total_deleted", 0) > 0:
            risk_factors.append("Data deletions detected")
        
        if summary.get("change_percentage", 0) > 25:
            risk_factors.append("High percentage of data changed")
        
        if summary.get("total_added", 0) > summary.get("total_modified", 0) * 2:
            risk_factors.append("Significant data additions")
        
        return risk_factors
    
    def _calculate_percentage(self, count: int, changes_data: Dict[str, Any]) -> float:
        """Calculate percentage of a specific change type"""
        total_rows = changes_data.get("metadata", {}).get("current_shape", [0])[0]
        if total_rows == 0:
            return 0.0
        return (count / total_rows) * 100
    
    def _count_total_changes(self, changes_data: Dict[str, Any]) -> int:
        """Count total number of changes"""
        summary = changes_data.get("summary", {})
        return summary.get("total_added", 0) + summary.get("total_modified", 0) + summary.get("total_deleted", 0)
    
    def get_capabilities(self) -> Dict[str, Any]:
        """
        Get the capabilities of this agent
        
        Returns:
            Agent capabilities
        """
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "type": "analysis",
            "capabilities": [
                "change_analysis",
                "change_categorization",
                "summary_generation",
                "business_impact_assessment",
                "llm_integration"
            ],
            "supported_operations": [
                "analyze_changes",
                "categorize_changes",
                "generate_summary",
                "assess_impact"
            ],
            "llm_integration": {
                "provider": "Google",
                "model": "gemini-pro",
                "available": self.llm_available
            },
            "features": {
                "structured_analysis": True,
                "business_impact_assessment": True,
                "risk_identification": True,
                "automated_categorization": True
            }
        }
