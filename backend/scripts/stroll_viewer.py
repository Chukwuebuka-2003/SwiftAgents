import streamlit as st
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient

# Database connection
MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://serendpt:w3.f0ll0w.bl1ndly@cluster0.7furj2o.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0")
client = AsyncIOMotorClient(MONGO_URI)
db = client["SwiftAgentsDB"]

COMPANY_ID = "771e4a1d-5d41-49a0-8e89-67d239c888c1"

st.set_page_config(page_title="Stroll Nav Data Viewer", layout="wide")
st.title("Stroll Navigation Data Viewer: Serendpt AI")

async def fetch_latest_stroll():
    return await db.stroll_versions.find_one({"company_id": COMPANY_ID, "status": "success"}, sort=[("timestamp", -1)])

stroll_data = asyncio.run(fetch_latest_stroll())

if not stroll_data:
    st.error("No successful stroll data found for Serendpt AI.")
else:
    st.success(f"Loaded Stroll Version: {stroll_data['id']} (Captured at {stroll_data['timestamp']})")
    
    graph = stroll_data.get("graph", {})
    nodes = graph.get("nodes", {})
    edges = graph.get("edges", [])
    screenshots = stroll_data.get("screenshot_urls", {})
    
    st.subheader(f"Total States Mapped: {len(nodes)}")
    
    # 1. First, find the root node (a node that is never a 'to_page' in any edge)
    to_pages = {e["to_page"] for e in edges}
    root_nodes = [nid for nid in nodes.keys() if nid not in to_pages]
    
    if not root_nodes:
        root_nodes = list(nodes.keys())[:1] # fallback to first node
        
    # Render the traversal sequentially
    st.write("---")
    st.header("Step-by-Step Traversal")
    
    # Show the initial root node(s) first
    for root_id in root_nodes:
        node = nodes.get(root_id)
        if node:
            st.markdown(f"### Initial State: {node.get('title', 'Unknown')}")
            st.caption(f"URL: {node.get('url', 'N/A')}")
            st.write(node.get("page_summary", "No summary available."))
            
            col1, col2 = st.columns([1, 1])
            with col1:
                img_url = screenshots.get(root_id)
                if img_url:
                    st.image(img_url, caption="Screenshot", use_container_width=True)
                else:
                    st.info("No screenshot available for this state.")
            with col2:
                elements = node.get("elements", [])
                st.write(f"**Found {len(elements)} interactive elements.**")
                with st.expander("View Scratchpad & Elements"):
                    st.write(node.get("scratchpad", "No scratchpad recorded."))
            st.write("---")
            
    # Now show each edge as an action leading to a new state
    for i, edge in enumerate(edges):
        from_node = nodes.get(edge["from_page"], {})
        to_node = nodes.get(edge["to_page"], {})
        
        st.markdown(f"### Action {i+1}: {edge.get('instruction', 'Click element')}")
        st.markdown(f"*From **{from_node.get('title', 'Unknown')}** ➡️ To **{to_node.get('title', 'Unknown')}***")
        
        st.write(f"**New State Summary:** {to_node.get('page_summary', 'No summary.')}")
        
        col1, col2 = st.columns([1, 1])
        with col1:
            img_url = screenshots.get(edge["to_page"])
            if img_url:
                st.image(img_url, caption=f"State after action {i+1}", use_container_width=True)
            else:
                st.info("No screenshot available.")
        with col2:
            elements = to_node.get("elements", [])
            st.write(f"**Found {len(elements)} interactive elements.**")
            with st.expander("View Elements Data"):
                st.json(elements[:10]) # Show first 10 so it doesn't clutter
                
        st.write("---")
