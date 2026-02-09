
from langgraph.graph import StateGraph, END
from server.workflow.state import HealthState
from server.workflow.agents.consultant import ConsultantAgent
from server.workflow.agents.tracker import TrackerAgent

def create_health_graph():
    # 1. Initialize Graph
    workflow = StateGraph(HealthState)
    
    # 2. Initialize Agents
    consultant = ConsultantAgent()
    tracker = TrackerAgent()
    
    # 3. Add Nodes
    workflow.add_node("consultant", consultant.run)
    workflow.add_node("tracker", tracker.run)
    
    # 4. Define Edges
    # Entry point is Consultant (Initial Plan)
    workflow.set_entry_point("consultant")
    
    # Logic:
    # Consultant -> End (Wait for user input)
    # User Input -> Tracker -> Consultant (if major change needed) or End
    
    # For this simple prototype, we'll let the API handle the "Wait for user input" 
    # by invoking specific nodes based on the phase.
    # But strictly via graph:
    
    workflow.add_edge("consultant", END)
    workflow.add_edge("tracker", END) 
    
    # Ideally, we would have a conditional edge. 
    # For now, we will treat them as separate runnable flows or a simple linear interaction 
    # controlled by the backend router.
    
    return workflow.compile()
