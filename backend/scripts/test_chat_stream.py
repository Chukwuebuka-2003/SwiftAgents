import streamlit as st
import requests
import json
import uuid
import io
from PIL import Image, ImageDraw

# Define the target company ID and local API URL
COMPANY_ID = "771e4a1d-5d41-49a0-8e89-67d239c888c1"
API_URL = f"http://localhost:8000/api/v1/chat/{COMPANY_ID}/chat"

st.set_page_config(page_title="AI Nav Data Tester", layout="centered")
st.title("🤖 Chat Stream & Nav Data Tester")

st.markdown("""
This tool simulates the chat widget by streaming SSE responses from the backend. 
If the AI agent generates a navigation guide, it will be visually constructed below the chat response.
""")

# Initialize session state for chat history and session ID
if "messages" not in st.session_state:
    st.session_state.messages = []
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

# Sidebar configuration
st.sidebar.title("Widget Settings")
page_url_input = st.sidebar.text_input(
    "Current Page URL (Optional)", 
    value="",
    help="Leave blank to test the agent falling back to the company website."
)

def render_navigation_ui(nav_data):
    st.markdown("---")
    st.markdown("### 🗺️ Navigation Guide")
    
    path_summary = nav_data.get("path_summary", [])
    if path_summary:
        st.markdown("**Path Overview:**")
        path_str = " ➡️ ".join(path_summary)
        st.info(path_str)
        
    steps = nav_data.get("steps", [])
    for step in steps:
        with st.container(border=True):
            st.markdown(f"#### Step {step.get('step', '?')}: {step.get('page_title', '')}")
            st.write(f"**Action:** {step.get('instruction', '')}")
            
            screenshot_url = step.get("screenshot_url")
            if screenshot_url:
                try:
                    resp = requests.get(screenshot_url)
                    img = Image.open(io.BytesIO(resp.content))
                    
                    highlight = step.get("highlight")
                    if highlight:
                        draw = ImageDraw.Draw(img)
                        x, y = highlight.get("x", 0), highlight.get("y", 0)
                        w, h = highlight.get("w", 0), highlight.get("h", 0)
                        # Draw a thick red bounding box
                        draw.rectangle([x, y, x+w, y+h], outline="#FF2A2A", width=5)
                        
                        # Add a semi-transparent overlay to darken everything EXCEPT the box
                        overlay = Image.new('RGBA', img.size, (0, 0, 0, 150))
                        overlay_draw = ImageDraw.Draw(overlay)
                        # Clear the box area (make it transparent)
                        overlay_draw.rectangle([x, y, x+w, y+h], fill=(0, 0, 0, 0))
                        
                        img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
                        
                    st.image(img, use_container_width=True)
                except Exception as e:
                    st.error(f"Failed to load image: {e}")

# Render chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("nav_data"):
            render_navigation_ui(msg["nav_data"])

# Chat input
if prompt := st.chat_input("e.g. 'How do I upload a file?'"):
    # Append and render user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Prepare to render assistant response
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        status_placeholder = st.empty()
        nav_placeholder = st.container()
        
        full_response = ""
        nav_data = None
        
        payload = {
            "session_id": st.session_state.session_id,
            "message": prompt,
            "user_id": "test_user_123"
        }
        if page_url_input.strip():
            payload["page_url"] = page_url_input.strip()
            
        try:
            with requests.post(API_URL, json=payload, stream=True) as response:
                response.raise_for_status()
                
                # Parse Server-Sent Events (SSE)
                for line in response.iter_lines():
                    if line:
                        line = line.decode('utf-8')
                        if line.startswith("data: "):
                            data_str = line[6:]
                            try:
                                parsed = json.loads(data_str)
                                data = parsed.get("data", {})
                                stage = data.get("stage")
                                
                                if stage == "thinking":
                                    status_placeholder.caption(f"🤔 {data.get('message', 'Thinking...')}")
                                    
                                elif stage == "tool":
                                    status_placeholder.caption(f"🔧 Tool: {data.get('label', data.get('name'))}")
                                    
                                elif stage == "stream":
                                    full_response += data.get("message", "")
                                    message_placeholder.markdown(full_response + "▌")
                                    
                                elif stage == "navigation_guide":
                                    nav_data = {
                                        "path_summary": data.get("path_summary", []),
                                        "steps": data.get("steps", [])
                                    }
                                    with nav_placeholder:
                                        render_navigation_ui(nav_data)
                                        
                                elif stage == "done":
                                    status_placeholder.empty()
                                    
                                elif stage == "error":
                                    st.error(f"Agent Error: {data.get('message')}")
                                    
                            except json.JSONDecodeError:
                                pass
        except Exception as e:
            st.error(f"Connection Error: {e}")
            
        # Remove cursor from final message
        message_placeholder.markdown(full_response)
        
        # Save to history
        st.session_state.messages.append({
            "role": "assistant", 
            "content": full_response, 
            "nav_data": nav_data
        })
