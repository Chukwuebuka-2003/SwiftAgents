import logging
import json
from uuid import uuid4
from datetime import datetime, timezone
import zoneinfo
from langchain_core.messages import HumanMessage, AIMessage

from app.core.database import db
from app.services.graph.builder import compiled_graph
from app.services.sibyl_memory import sibyl_memory

logger = logging.getLogger(__name__)


async def chat_stream_graph(
    company_id: str,
    session_id: str,
    message: str,
    user_id: str | None = None,
    page_url: str | None = None,
    attachments: list[dict] | None = None,
    user_timestamp: str | None = None,
    agent_provider: str = "anthropic",
    sdk_user_email: str | None = None,
    user_timezone: str | None = None,
    llm_message: str | None = None,
    user_language: str | None = None,
):
    try:
        # Load conversation
        convo = await db.widget_conversations.find_one({
            "company_id": company_id,
            "session_id": session_id,
        })
        
        # Load company data
        company = await db.companies.find_one({"id": company_id}) or {}
        
        # Determine local time based on user or company timezone
        tz_str = user_timezone or company.get("timezone") or "UTC"
        try:
            tz = zoneinfo.ZoneInfo(tz_str)
        except Exception:
            tz = timezone.utc
            
        now = datetime.now(tz)
        current_date = now.strftime("%A, %B %d, %Y")
        current_time_str = now.strftime("%I:%M %p %Z")

        # Determine user language and build language instruction
        from app.services.language_service import (
            detect_language,
            get_company_language_config,
            build_language_instruction,
            build_language_state_update,
        )

        company_lang_config = await get_company_language_config(company)
        detected_lang = user_language or company.get("primary_language", "en")

        if company_lang_config.auto_detect and not user_language:
            detected = await detect_language(message)
            if detected and detected.is_reliable:
                detected_lang = detected.language_code

        lang_instruction = build_language_instruction(detected_lang, company_lang_config)
        lang_state = build_language_state_update(detected_lang, company_lang_config, lang_instruction)

        company_data = {
            "name": company.get("name", "Unknown Company"),
            "description": company.get("description", ""),
            "industry": company.get("industry", ""),
            "brand_tone": company.get("brand_tone", "professional"),
            "voice_style": company.get("voice_style", "professional"),
            "primary_language": company.get("primary_language", "en"),
            "supported_languages": company.get("supported_languages", ["en"]),
            "auto_detect_language": company.get("auto_detect_language", True),
            "language_specific_kb": company.get("language_specific_kb", True),
            "answer_boundaries": company.get("answer_boundaries", []),
            "current_date": current_date,
            "current_time": current_time_str,
            "sdk_user_email": sdk_user_email,
            "website": company.get("website", "")
        }
        
        # We need to construct LangChain messages from DB
        langchain_messages = []
        if convo and "messages" in convo:
            for m in convo["messages"]:
                if m.get("role") == "user":
                    langchain_messages.append(HumanMessage(content=m.get("content", "")))
                elif m.get("role") == "assistant":
                    langchain_messages.append(AIMessage(content=m.get("content", "")))
                    
        # Append current user message
        langchain_messages.append(HumanMessage(content=llm_message or message))
        
        # Insert the message into the DB is now handled upstream in chat.py and sdk.py
        # to ensure atomic updates and prevent multiple websocket empty message fires.

        # Fetch Sibyl HOT state to give the agent immediate context
        try:
            sibyl_context = sibyl_memory.get_state(company_id, "session_context")
        except Exception:
            sibyl_context = {}

        state = {
            "messages": langchain_messages,
            "session_id": session_id,
            "company_id": company_id,
            "company_data": company_data,
            "user_id": user_id,
            "sdk_user_email": sdk_user_email,
            "page_url": page_url,
            "attachments": attachments or [],
            "agent_provider": agent_provider,
            "user_language": lang_state["user_language"],
            "kb_language": lang_state["kb_language"],
            "language_instruction": lang_state["language_instruction"],
            "sibyl_memories": sibyl_context or {},
            "intent": None,
            "escalate_to_human": False
        }
        
        config = {"configurable": {"state": state}}
        
        final_text = ""
        has_yielded_response = False
        
        import time
        last_ping_time = time.time()
        
        async for event in compiled_graph.astream_events(state, config, version="v2"):
            current_time = time.time()
            if current_time - last_ping_time > 2.0:
                last_ping_time = current_time
                yield {"type": "ping"}

            kind = event["event"]
            
            if kind == "on_chat_model_stream":
                # We do not accumulate or yield text chunks during intermediate model streaming
                # to prevent pre-tool filler or internal routing thoughts from leaking.
                pass
                    
            elif kind == "on_tool_start":
                name = event["name"]
                # Do NOT yield anything for internal transfer/routing tools — 
                # these are invisible internal handoffs, not user-facing actions.
                if not name.startswith("transfer_") and name != "escalate_to_human":
                    yield {"type": "tool", "name": name, "label": name.replace('_', ' ').title() + "..."}
                    
            elif kind == "on_tool_end":
                name = event["name"]
                result = event["data"].get("output", {})
                
                try:
                    if hasattr(result, "artifact") and isinstance(result.artifact, dict):
                        result = result.artifact
                    elif hasattr(result, "content"):
                        try:
                            result = json.loads(result.content)
                        except json.JSONDecodeError:
                            import ast
                            result = ast.literal_eval(result.content)
                    elif isinstance(result, str):
                        try:
                            result = json.loads(result)
                        except json.JSONDecodeError:
                            import ast
                            result = ast.literal_eval(result)
                except Exception:
                    pass
                    
                if isinstance(result, dict):
                    if name == "search_knowledge_base" and "results" in result:
                        yield {"type": "sources", "sources": result["results"]}
                if name in ["orchestrator", "human_handoff", "knowledge_agent", "api_agent", "scraper_agent"]:
