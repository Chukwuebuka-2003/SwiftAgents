# SwiftAgents

SwiftAgents is a multi-agent orchestration framework designed to bridge the gap between complex blockchain interactions, real-time web data, and natural conversational AI. 

We built SwiftAgents because most AI assistants either have amnesia (forgetting user preferences across sessions) or they struggle to seamlessly switch between Web2 tasks (like reading documentation or navigating a dashboard) and Web3 tasks (like querying on-chain balances).

This repository contains the core fractions of our architecture, specifically tailored for our hackathon submission: the backend orchestration system, the frontend interface, and an embeddable widget.

## What We Built

For this hackathon, we focused on two major integrations that take our agent network to the next level:

1. **Persistent 5-Tier Memory (Powered by Sibyl)**
   We integrated `sibyl-memory-client` directly into the agent's cognitive loop. Instead of just passing a giant context window of previous chat messages, our orchestrator hooks into a multi-tier memory system:
   - **HOT Memory**: Real-time working state (current session data).
   - **WARM Memory**: Long-term entities and user preferences (e.g., "The user's favorite token is DEGEN", "They prefer the Base network").
   - **COLD Memory**: Permanent event logging for audit trails.
   - **FTS Search**: Semantic and full-text search across all historical user interactions.
   
   *Benefit:* The agent remembers who you are, what your preferred networks are, and past decisions you've made. It doesn't ask you for your wallet address every single time you start a new session.

2. **On-Chain Intelligence (Base Network Integration)**
   We wired our `API_Agent` with specialized crypto tools to read directly from the Base network. 
   
   *Benefit:* Users can ask natural language questions like *"What's my USDC balance?"* or *"Did my last transaction clear?"* The orchestrator understands the intent, routes it to the API agent, pulls the user's saved wallet address from Sibyl Memory, executes the blockchain read via the Base network, and returns a human-readable answer.

## How It Works

Under the hood, we use a dynamic routing graph (built on LangGraph). When a user sends a message:
1. The **Orchestrator** analyzes the prompt against the company's specific persona.
2. If the request is a simple greeting, it answers directly.
3. If the request requires specific domain knowledge (like reading a smart contract on Base, or checking a persistent user preference), the Orchestrator instantly routes the execution to a specialized worker agent (e.g., `API Agent`, `Knowledge Agent`, `Scraper Agent`).
4. The worker agent pulls data, executes the tools, and streams the response back to the user via the frontend widget.

## Repository Structure

- `/backend`: The core python orchestration engine, graph builder, and tool bindings.
- `/frontend`: The web interface for users to interact with the agent.
- `/widget`: An embeddable React widget that allows any dApp to drop SwiftAgents into their existing UI.

## Why it Matters

Crypto UX is notoriously fragmented. Users have to jump between block explorers, documentation sites, and dApp interfaces just to execute a single workflow. By combining **long-term memory** with **on-chain read capabilities** behind a unified, natural language orchestrator, SwiftAgents allows users to manage their Web3 presence as easily as texting a friend. 
