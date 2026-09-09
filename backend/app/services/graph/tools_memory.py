from langchain_core.tools import tool
from typing import Dict, Any, Annotated
import json

from langgraph.prebuilt import InjectedState
from app.services.sibyl_memory import sibyl_memory

@tool
def set_working_state(key: str, state_data: dict, state: Annotated[dict, InjectedState]) -> str:
    """Set or update the current HOT working state for a given key."""
    company_id = state.get("company_id", "default")
    sibyl_memory.set_state(company_id, key, state_data)
    return f"Successfully set working state for '{key}'."

@tool
def get_working_state(key: str, state: Annotated[dict, InjectedState]) -> str:
    """Retrieve the current HOT working state for a given key."""
    company_id = state.get("company_id", "default")
    data = sibyl_memory.get_state(company_id, key)
    return json.dumps(data) if data else f"No working state found for '{key}'."

@tool
def remember_entity(category: str, name: str, data: dict, state: Annotated[dict, InjectedState]) -> str:
    """Store or update a WARM entity (e.g. user preferences, project details) in memory."""
    company_id = state.get("company_id", "default")
    sibyl_memory.set_entity(company_id, category, name, data)
    return f"Successfully remembered {category}: {name}."

@tool
def recall_entity(category: str, name: str, state: Annotated[dict, InjectedState]) -> str:
    """Retrieve a WARM entity by category and name."""
    company_id = state.get("company_id", "default")
    data = sibyl_memory.get_entity(company_id, category, name)
    return json.dumps(data) if data else f"No entity found for {category}: {name}."

@tool
def log_event(event_description: str, state: Annotated[dict, InjectedState]) -> str:
    """Log a COLD journal event (e.g. an action taken, a milestone reached)."""
    company_id = state.get("company_id", "default")
    sibyl_memory.write_event(company_id, event_description)
    return "Event successfully logged."

@tool
def search_memory(query: str, state: Annotated[dict, InjectedState]) -> str:
    """Search all memory tiers using full-text search (FTS5)."""
    company_id = state.get("company_id", "default")
    results = sibyl_memory.search_entities(company_id, query)
    return json.dumps(results) if results else "No matches found."

MEMORY_TOOLS = [
    set_working_state, get_working_state, remember_entity,
    recall_entity, log_event, search_memory
]
