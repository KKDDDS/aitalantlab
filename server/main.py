
import uvicorn
from fastapi import FastAPI, HTTPException
from server.models import UserProfileRequest, FeedbackRequest, AgentResponse
from server.workflow.graph import create_health_graph
from server.workflow.state import HealthState
from langchain_core.messages import HumanMessage, AIMessage

app = FastAPI(title="Health Consultant Agent API")

# Initialize Graph
graph = create_health_graph()

# In-memory store for demo purposes (real app should use DB)
# session_id -> state
session_store = {}

@app.post("/plan", response_model=AgentResponse)
async def generate_plan(request: UserProfileRequest):
    """
    Generate an initial health plan based on user profile.
    """
    initial_state = HealthState(
        user_profile=request.profile,
        health_plan={},
        messages=[],
        current_phase="PLANNING",
        feedback="",
        rag_context=""
    )
    
    # Run Graph (Consultant Node)
    # For simplicity, we just invoke the Consultant logic.
    # In a full graph, we would run until a wait condition.
    
    result = graph.invoke(initial_state)
    
    # Store session
    session_store[request.user_id] = result
    
    # Extract AIMessage content (assuming result['messages'][-1] is the response)
    last_message = result['messages'][-1] if result['messages'] else None
    content = last_message.content if last_message else "No response generated."
    
    return AgentResponse(
        messages=[content],
        current_plan=result.get("health_plan"),
        rag_context=result.get("rag_context")
    )

@app.post("/feedback", response_model=AgentResponse)
async def process_feedback(request: FeedbackRequest):
    """
    Process daily feedback and update plan.
    """
    # Retrieve previous state
    state = session_store.get(request.user_id)
    if not state:
        raise HTTPException(status_code=404, detail="Session not found. Please create a plan first.")
    
    # Update state with feedback
    state["feedback"] = request.feedback
    
    # Add User Message to history manually for context
    state["messages"].append(HumanMessage(content=request.feedback))
    
    # Run Graph (Tracker Node)
    # In LangGraph, we would 'resume' or just invoke with new state if stateless.
    # Since we are managing state manually here for the API wrapper:
    
    # We force the 'tracker' node to run by just calling the graph.
    # Note: Our simple graph entry point was consultant.
    # We might need a more dynamic entry point or just call the agent directly.
    # For LangGraph correctness, we should update the graph to route based on state.
    # But for this demo, we will re-invoke the graph.
    
    # Ideally, we update the graph entry point based on phase? 
    # Or simplified: just run the Tracker Logic directly or fix the graph to support 'resume'.
    
    # Let's try running the graph again with the updated state.
    # However, our current graph entry is 'consultant'. 
    # We should modify the graph to route based on 'current_phase' or similar.
    
    # Quick fix: Re-build graph or add Conditional Entry?
    # Let's rely on the state having 'messages' and let the agents handle it?
    # Actually, Consultant will act again if we enter there.
    
    # Let's trust the graph is simple: Consultant -> (End). 
    # To run Tracker, we can define a separate Runnable or fix the graph logic.
    # For now, I'll direct invoke the Tracker Agent logic here for simplicity/reliability
    # unless I update `graph.py` to be smarter. 
    # Let's update `graph.py` to be smarter or just expose nodes.
    
    # Updating approach: Call graph.invoke(state) but we need to ensure it goes to Tracker.
    # Modifying state to 'FEEDBACK' phase doesn't help if entry is hardcoded to Consultant.
    # Let's invoke the tracker directly for this endpoint to ensure it works.
    
    # Run Tracker Agent
    # For simplicity, we invoke it directly as before
    from server.workflow.agents.tracker import TrackerAgent
    tracker = TrackerAgent()
    result = tracker.run(state)
    
    # Update State
    state["messages"].extend(result["messages"])
    
    # Check for schedule updates
    updated_schedule = result.get("health_plan_updates")
    if updated_schedule:
        # Merge into existing plan
        if "health_plan" not in state:
            state["health_plan"] = {}
        state["health_plan"]["schedule"] = updated_schedule
    
    session_store[request.user_id] = state
    
    last_message = result['messages'][-1]
    
    return AgentResponse(
        messages=[last_message.content],
        current_plan=state.get("health_plan"),
        updated_schedule=updated_schedule,
        rag_context=""
    )

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
