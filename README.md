# SwiftAgents

**The definitive AI Customer Support Layer for SaaS, Web3, Startups, and Enterprise.**

SwiftAgents is a comprehensive, voice-first B2B SaaS support platform designed to scale with any business, from early-stage startups and small businesses to full-scale enterprise operations and Web3 companies. Web2 and Web3 applications alike suffer from a massive disconnect between traditional customer support (like Intercom or Zendesk) and the actual realities of complex user workflows (dashboards, smart contracts, and real-time diagnosis).

SwiftAgents solves this by dropping a fully autonomous, intelligent support agent directly into any web application or dApp. It can talk to your users (via text or voice), understand your dashboard visually, diagnose failed transactions on-chain, and remember user preferences across sessions.

This repository contains the core fractions of our architecture, specifically tailored for our hackathon submission: the backend orchestration system, the frontend interface, and an embeddable widget.

## What We Built for the Hackathon

While SwiftAgents is a full-scale support platform, for this hackathon we focused on integrating two major capabilities that take our agent's context and intelligence to the next level:

### 1. Persistent 5-Tier Memory (Powered by Sibyl)
Most AI support bots suffer from amnesia. They forget who the user is the moment they refresh the page. We integrated `sibyl-memory-client` directly into the agent's cognitive orchestration loop. Instead of just passing a context window of previous messages, our agent accesses a multi-tier memory system:
- **HOT Memory**: Real-time working state for the current session.
- **WARM Memory**: Long-term entities and user preferences (e.g., "The user's favorite token is DEGEN", "They prefer the Base network").
- **COLD Memory**: Permanent event logging for audit trails.
- **FTS Search**: Semantic and full-text search across all historical user interactions.

*Why it matters for support:* The agent remembers who the customer is, what their preferred networks are, and past support tickets they've filed. It provides white-glove support without making the user repeat themselves.

### 2. On-Chain Intelligence (Base Network Integration)
A Web3 customer support agent is useless if it can't read the blockchain. We wired our `API_Agent` with specialized crypto tools to read and diagnose directly from the **Base network**.

*Why it matters for support:* Users can ask powerful, natural language questions directly to the chat widget, such as:

> **"Why did my USDC transfer fail on Base?"**
> **"What is my current wallet balance?"**
> **"Did my last transaction clear on the blockchain?"**

The orchestrator understands the intent, routes it to the API agent, pulls the user's saved wallet address from Sibyl Memory, executes the blockchain read via the Base network, and returns a human-readable diagnosis. **No more sending users to block explorers.**

## How The Architecture Works

At a high level, SwiftAgents operates on a modular, event-driven graph architecture. We utilize LangGraph to manage the state flow between our core decision engine and our specialized worker nodes. This ensures that every interaction is secure, highly scalable, and structurally isolated.

When a user interacts with the widget via text or voice:
1. **Ingestion and State Creation**: The payload is received via our FastAPI streaming endpoints (Server-Sent Events for text, WebSockets for voice) and a secure state object is initialized for the session.
2. **The Orchestrator Node**: The request is passed to our central routing LLM. This node evaluates the user's intent against the company's specific persona, language requirements, and brand guidelines.
3. **Dynamic Routing**: If the request requires specific domain knowledge or external data, the Orchestrator instantly routes the state execution to a specialized worker agent:
   * **Knowledge Agent**: Uses a secure RAG pipeline (powered by Qdrant) to semantically search the company's uploaded documentation. Great for questions like: *"What are your pricing tiers?"*
   * **API / Crypto Agent**: Executes restricted Base Network tools to diagnose transactions and read on-chain data securely. Great for questions like: *"Why is my transaction pending?"*
   * **Navigation Agent**: Uses our proprietary Stroll feature (an automated BFS crawler powered by Playwright and Vision AI) to visually guide the user through the dApp's dashboard. Great for questions like: *"How do I find the staking page?"*
   * **Human Escalation**: If the user is frustrated, asks for a human, or faces an issue the AI cannot solve, the Orchestrator executes a secure hand-off tool to create a human support ticket and seamlessly transition the conversation to a real agent. Great for requests like: *"I want to talk to a human."*
4. **Execution and Streaming**: The selected worker agent evaluates the state, invokes the necessary tools securely within its sandboxed environment, and streams the synthesized response back to the user in real-time.

## Repository Structure

- `/backend`: The core python orchestration engine, graph builder, FastAPI endpoints, and tool bindings.
- `/frontend`: The web interface for companies to onboard, train their agents, and view analytics.
- `/widget`: An embeddable React widget that allows any dApp to drop the SwiftAgents support layer directly into their existing UI.
