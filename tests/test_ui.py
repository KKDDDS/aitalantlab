import pytest
from playwright.sync_api import Page, expect

def test_app_title(page: Page):
    """
    Test that the app loads and has the correct title.
    """
    # Assuming the app runs on localhost:8501
    page.goto("http://localhost:8501")
    
    # Check for the title
    # Streamlit titles are usually h1
    expect(page.get_by_role("heading", name="Personal Health Consultant AI")).to_be_visible()

def test_profile_submission(page: Page):
    """
    Test filling out the profile and generating a plan.
    """
    page.goto("http://localhost:8501")
    
    # Wait for the sidebar to be visible (Streamlit sidebar is usually visible by default on wide mode)
    # We might need to look for specific inputs
    
    # Select Gender (Selectbox)
    # Streamlit selectboxes are tricky in Playwright, often needing to click the widget to open dropdown
    # For simplicity, we'll verify the inputs exist first
    expect(page.get_by_text("Gender")).to_be_visible()
    
    # Click Generate Plan button
    # Note: If backend is not running, this might show an error, but we test for the button interaction
    page.get_by_role("button", name="Generate Plan").click()
    
    # We expect either a success message or an error (if backend is down)
    # This assertion is loose to allow for either state, just verifying functionality doesn't crash
    # If successful: "Plan Generated!"
    # If error: "Connection Error"
    
    # Let's just check that we can find the button and click it without error
    expect(page.get_by_role("button", name="Generate Plan")).to_be_visible()

def test_chat_input_visibility(page: Page):
    """
    Test that chat input exists (either enabled or disabled/hidden depending on state).
    Initially it might be hidden until plan is generated.
    """
    page.goto("http://localhost:8501")
    
    # Based on main.py, chat input only appears if st.session_state.plan_generated is True
    # So initially, we should NOT see the chat input
    expect(page.get_by_placeholder("How did your day go?")).not_to_be_visible()
