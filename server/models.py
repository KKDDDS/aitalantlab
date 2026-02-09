
from pydantic import BaseModel
from typing import Dict, Any, Optional, List

class UserProfileRequest(BaseModel):
    user_id: str
    profile: Dict[str, Any]  # height, weight, goal, etc.

class FeedbackRequest(BaseModel):
    user_id: str
    feedback: str
    current_plan: Optional[Dict[str, Any]] = None

class AgentResponse(BaseModel):
    messages: list
    current_plan: Optional[Dict[str, Any]]
    rag_context: Optional[str]
    updated_schedule: Optional[List[Dict[str, Any]]] = None
