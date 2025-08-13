"""
Base agent class for the Agent Development Kit (ADK)
"""
from abc import ABC, abstractmethod
import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class BaseAgent(ABC):
    """Abstract base class for all agents in the ADK framework"""
    
    def __init__(self, agent_id: str, name: str):
        """
        Initialize the base agent
        
        Args:
            agent_id: Unique identifier for the agent
            name: Human-readable name for the agent
        """
        self.agent_id = agent_id
        self.name = name
        self.status = "initialized"
        self.created_at = datetime.now()
        self.last_activity = datetime.now()
        
        # Agent state
        self._state = {}
        
        logger.info(f"Agent initialized: {self.name} (ID: {self.agent_id})")
    
    @abstractmethod
    async def execute(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a task assigned to this agent
        
        Args:
            task: Task dictionary containing task details
            
        Returns:
            Result dictionary containing execution results
        """
        pass
    
    @abstractmethod
    def get_capabilities(self) -> Dict[str, Any]:
        """
        Get the capabilities of this agent
        
        Returns:
            Dictionary describing agent capabilities
        """
        pass
    
    def update_status(self, status: str):
        """
        Update the agent's status
        
        Args:
            status: New status string
        """
        self.status = status
        self.last_activity = datetime.now()
        logger.info(f"Agent {self.name} status updated to: {status}")
    
    def get_state(self) -> Dict[str, Any]:
        """
        Get the current state of the agent
        
        Returns:
            Dictionary containing agent state
        """
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "state": self._state
        }
    
    def set_state_value(self, key: str, value: Any):
        """
        Set a value in the agent's state
        
        Args:
            key: State key
            value: State value
        """
        self._state[key] = value
        self.last_activity = datetime.now()
    
    def get_state_value(self, key: str, default: Any = None) -> Any:
        """
        Get a value from the agent's state
        
        Args:
            key: State key
            default: Default value if key not found
            
        Returns:
            State value or default
        """
        return self._state.get(key, default)
    
    def log_activity(self, activity: str, details: Optional[Dict[str, Any]] = None):
        """
        Log an activity performed by the agent
        
        Args:
            activity: Description of the activity
            details: Optional additional details
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "agent_id": self.agent_id,
            "agent_name": self.name,
            "activity": activity,
            "details": details or {}
        }
        
        logger.info(f"Agent activity: {activity}")
        logger.debug(f"Activity details: {log_entry}")
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Perform a health check on the agent
        
        Returns:
            Health check results
        """
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "status": self.status,
            "healthy": True,
            "last_activity": self.last_activity.isoformat(),
            "uptime": (datetime.now() - self.created_at).total_seconds()
        }
    
    def __str__(self) -> str:
        """String representation of the agent"""
        return f"Agent({self.name}, ID: {self.agent_id}, Status: {self.status})"
    
    def __repr__(self) -> str:
        """Detailed representation of the agent"""
        return (f"Agent(id='{self.agent_id}', name='{self.name}', "
                f"status='{self.status}', created_at='{self.created_at}')")
