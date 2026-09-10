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

*Why it matters for support:* Instead of sending confused users to a block explorer to stare at hex codes, the agent pulls the user's saved wallet address from Sibyl Memory, executes the blockchain read via the Base network, and returns a human-readable diagnosis right in the chat widget.

## What Can You Ask SwiftAgents?

Because SwiftAgents is built on a multi-agent orchestration architecture, it dynamically routes questions to specialized tools. Here are examples of questions that trigger our bundled tool suites:

### Base Crypto Tools (On-Chain Data)
When users need real-time Web3 context, the API Agent executes our Base Network tools.
> - **"What is the current price of DEGEN on the Base network?"**
> - **"Can you check my current USDC and ETH balance?"**
> - **"Why did my last transaction (0x123...) fail?"**

### Sibyl Memory Tools (Context and Persistence)
When users state preferences or ask about past interactions, the agent writes/reads from Sibyl.
> - **"Remember that I prefer to pay gas fees in ETH."**
> - **"What did I say my favorite token was again?"**
> - **"Search my past support tickets to see if I've had this staking issue before."**

### Knowledge and Scraper Tools (RAG and Web Data)
When users ask about documentation or live website info, the Knowledge/Scraper agents take over.
> - **"According to your docs, what are the fees for swapping tokens?"**
> - **"Check the pricing page on the official website to see if you offer an enterprise plan."**

### Stroll Navigation Tools (UI Guidance)
When users are lost in the UI, the Navigation Agent uses our dashboard crawler to assist them.
> - **"How do I navigate to the billing page from here?"**
> - **"Can you guide me to the 'Stake Now' button on the dashboard?"**

### Human Escalation Tools (Support Tickets)
When a user is frustrated or hits a boundary, the Orchestrator hands off to a human.
> - **"This is too complicated, I need to speak to a real human agent."**
> - **"Please open a support ticket for my failed transaction."**

## How The Architecture Works

At a high level, SwiftAgents operates on a modular, event-driven graph architecture. We utilize LangGraph to manage the state flow between our core decision engine and our specialized worker nodes. This ensures that every interaction is secure, highly scalable, and structurally isolated.

When a user interacts with the widget via text or voice:
1. **Ingestion and State Creation**: The payload is received via our FastAPI streaming endpoints (Server-Sent Events for text, WebSockets for voice) and a secure state object is initialized for the session.
2. **The Orchestrator Node**: The request is passed to our central routing LLM. This node evaluates the user's intent against the company's specific persona, language requirements, and brand guidelines.
3. **Dynamic Routing**: If the request requires specific domain knowledge or external data, the Orchestrator instantly routes the state execution to the appropriate worker agent (Knowledge, API/Crypto, Navigation, or Scraper).
4. **Execution and Streaming**: The selected worker agent evaluates the state, invokes the necessary tools securely within its sandboxed environment, and streams the synthesized response back to the user in real-time.

## Original Production Repositories (The SwiftAgents Stack)

This hackathon repository (`SwiftAgents`) is a unified snapshot of our production architecture.

The live, enterprise-grade platform is actively developed across these three primary repositories:

- **Backend (`/backend`)** → [SerendptAI/SwiftAgent-be](https://github.com/SerendptAI/SwiftAgent-be): The core Python orchestration engine, LangGraph builder, FastAPI endpoints, Base crypto tools, and Sibyl memory bindings.
- **Frontend (`/frontend`)** → [SerendptAI/SwiftAgent](https://github.com/SerendptAI/SwiftAgent): The Next.js web interface for companies to onboard, train their agents, configure tools, and view conversation analytics.
- **Widget (`/widget`)** → [SerendptAI/SwiftAgent-widget](https://github.com/SerendptAI/SwiftAgent-widget): An embeddable React widget that allows any dApp or Web3 company to drop the SwiftAgents support layer directly into their existing UI with a single line of code.

---

## Setup and Run Instructions

The architecture is divided into three separate packages. You will need to configure `.env` files for each component using the provided `.env.example` templates.

### 1. Backend (FastAPI / LangGraph / Python)
The backend uses [uv](https://github.com/astral-sh/uv) for fast dependency management.

```bash
cd backend
cp .env.example .env
# Edit .env with your LLM API keys, MongoDB URI, and Sibyl/Base configs

# Install dependencies and start the server
uv sync
uv run uvicorn main:app --reload --port 8000
```
*The backend will be available at `http://localhost:8000`*

### 2. Frontend (Next.js / React)
The dashboard used by companies to configure their agents.

```bash
cd frontend
cp .env.example .env.local
# Set NEXT_PUBLIC_API_URL=http://localhost:8000

npm install
npm run dev
```
*The dashboard will be available at `http://localhost:3000`*

### 3. Widget (Vite / React)
The embeddable chat interface.

```bash
cd widget
cp .env.example .env
# Set VITE_API_URL=http://localhost:8000

npm install
npm run dev
```
*The widget dev environment will be available at `http://localhost:5173`*

---

## Team

- **Jimoh Abdulsomad Abiola** — Developer
- **Otonte Briggs** — Designer
- **Allwell Onen** — Product Manager

