
from typing import TypedDict, List, Annotated, Dict, Any
from langchain_core.messages import BaseMessage
import operator

class HealthState(TypedDict):
    """
    State for the Health Consultant Agent.
    """
    # User Information
    user_profile: Dict[str, Any]  # e.g., {"height": 180, "weight": 75, "goal": "muscle_gain"}
    
    # Current Plan
    health_plan: Dict[str, Any]   # e.g., {"diet": "...", "exercise": "..."}
    
    # Conversation History
    messages: Annotated[List[BaseMessage], operator.add]
    
    # Metadata
    current_phase: str  # "PLANNING", "FEEDBACK", etc.
    feedback: str       # User's daily feedback
    rag_context: str    # Retrieved documents
