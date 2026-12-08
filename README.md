# TicketPilot — Multi-Tool Customer Support Triage Agent

TicketPilot is a Python-based AI customer support triage agent built using the Google Gemini API and function calling.

It analyzes customer support tickets, classifies their categories, selects relevant Python tools, retrieves company policy information using Retrieval-Augmented Generation (RAG), and generates professional customer replies based on actual tool results and retrieved policy content.

## Features

### Week 2 — Multi-Tool Function Calling

- Classifies tickets into four categories: billing, shipping, bug, and other.
- Looks up order status using an order ID.
- Checks refund eligibility based on order status.
- Uses Gemini function calling to select and execute tools.
- Supports multi-turn tool calling.
- Includes a maximum of 5 tool-call rounds as a safety limit.
- Processes multiple customer support tickets from a JSON file.
- Generates professional and context-aware customer replies.
- Uses system prompt rules to prevent unsupported refund, cancellation, and technical-support claims.

### Week 3 — RAG for Policy-Grounded Replies

- Created a policy knowledge base containing five `.txt` documents.
- Implemented `chunk_text()` to split policy documents into smaller chunks.
- Generated embeddings using Google's Gemini embedding model.
- Cached embeddings in a JSON file using chunk hashes.
- Implemented `search_policy_docs(query, top_k=3)` using cosine similarity.
- Exposed policy retrieval as a Gemini callable tool alongside the Week 2 tools.
- Updated the system prompt to guide the agent to retrieve relevant policies before answering policy-related questions.
- Displays retrieved policy chunks and their source filenames in the output.
- Reuses cached embeddings on subsequent runs instead of generating them again.

## Available Tools

| Tool | Purpose |
|---|---|
| `classify_ticket_category()` | Classifies a ticket into billing, shipping, bug, or other. |
| `lookup_order_status()` | Retrieves the current order status using an order ID. |
| `check_refund_eligibility()` | Checks whether an order is eligible for a refund. |
| `search_policy_docs()` | Retrieves relevant policy document chunks using semantic similarity. |

## Policy Knowledge Base

The `policy_docs/` directory contains five company policy documents:

| Document | Purpose |
|---|---|
| `refund_policy.txt` | Refund eligibility and refund-related rules. |
| `shipping_policy.txt` | Shipping and delivery information. |
| `cancellation_policy.txt` | Order cancellation rules. |
| `return_policy.txt` | Return, damaged item, and incorrect item rules. |
| `escalation_policy.txt` | Customer support escalation guidelines. |

These documents provide the knowledge base used by the RAG retrieval system.

## RAG Implementation

The RAG pipeline works as follows:

1. Loads policy documents from the `policy_docs/` directory.
2. Splits document text into smaller chunks using `chunk_text()`.
3. Generates embeddings for each chunk using `gemini-embedding-001`.
4. Creates a hash for each chunk to identify it in the embedding cache.
5. Stores generated embeddings in `policy_embeddings_cache.json`.
6. Uses cosine similarity to compare a customer query with policy chunk embeddings.
7. Returns the most relevant policy chunks through `search_policy_docs()`.
8. Gemini uses retrieved policy information to prepare grounded customer replies.

The embedding cache avoids unnecessary embedding generation on subsequent runs when the document chunks have not changed.

## Technologies Used

- Python
- Google Gemini API
- Google GenAI SDK
- Gemini Embeddings (`gemini-embedding-001`)
- Retrieval-Augmented Generation (RAG)
- Function Calling
- Cosine Similarity
- JSON
- python-dotenv

## Project Structure

```text
TicketPilot-Tool-Calling/
│
├── main.py
├── tickets.json
├── policy_embeddings_cache.json
├── policy_docs/
│   ├── refund_policy.txt
│   ├── shipping_policy.txt
│   ├── cancellation_policy.txt
│   ├── return_policy.txt
│   └── escalation_policy.txt
│
├── README.md
└── .gitignore
```

**Note:** The `.env` file is created locally and is not included in the public repository because it contains the private API key.

## Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/mohsinyaseen11/TicketPilot-Tool-Calling.git

cd TicketPilot-Tool-Calling
```

### 2. Install Dependencies

```bash
pip install google-genai python-dotenv
```

### 3. Configure the Gemini API Key

Create a `.env` file in the project folder.

Add your Gemini API key:

```env
GEMINI_API_KEY=your_api_key_here
```

Replace `your_api_key_here` with your actual Gemini API key.

**Important:** Never upload your `.env` file or expose your API key on GitHub.

### 4. Run the Project

```bash
python main.py
```

The agent reads customer tickets from `tickets.json`, classifies each ticket, executes relevant tools, retrieves policy information when needed, and prints the final customer replies.

## Multi-Turn Tool Calling

TicketPilot uses Gemini function calling to interact with Python tools.

The workflow:

1. Gemini receives a customer support ticket.
2. Gemini determines the ticket category and required tools.
3. Python executes the requested functions.
4. Tool results are sent back to Gemini.
5. Gemini can request additional tools, including policy retrieval.
6. Retrieved policy chunks and tool results are used to prepare a customer reply.
7. The process continues until Gemini returns a final response or the safety limit is reached.

## RAG and Tool Calling Workflow

The policy retrieval system works as another callable tool within the agent's tool-calling loop.

```text
Customer Support Ticket
          |
          v
     Gemini Agent
          |
          v
    Select Required Tools
          |
     +----+----------------+
     |                     |
     v                     v
 Order / Refund       Policy Retrieval
     Tools            search_policy_docs()
     |                     |
     v                     v
 Tool Results         Relevant Policy Chunks
     |                     |
     +----------+----------+
                |
                v
         Gemini Agent
                |
                v
       Final Customer Reply
       + Policy Sources Used
```

## Multi-Turn Safety Cap

The agent includes a maximum limit of **5 tool-call rounds**.

```python
while response.function_calls and i < 5:
```

If the agent continues requesting tools after reaching the limit, it prints a warning and stops further tool calling.

This mechanism helps prevent unlimited tool-calling loops.

## Testing and Improvements

The project was tested using sample customer support tickets.

### Week 2 Testing

- Tested ticket classification across different support categories.
- Verified order status lookup.
- Verified refund eligibility checks.
- Tested tickets requiring multiple tools.
- Manually reviewed incorrect category and tool selections.
- Improved system instructions to prevent unnecessary refund-tool calls.
- Improved responses to avoid unsupported claims about technical teams.
- Implemented a maximum 5-round safety cap.
- Tested the safety-cap guard using a controlled simulation.

### Week 3 Testing

- Tested policy retrieval with refund-related tickets.
- Tested shipping-related questions and policy retrieval.
- Tested cancellation, return, and escalation-related tickets.
- Reviewed retrieved policy chunks alongside final customer replies.
- Verified that policy sources are included in the output.
- Ran the agent multiple times and verified that all five policy documents produced cache hits.
- Checked that subsequent runs reuse cached embeddings instead of generating them again.

**Testing note:** The unknown-policy test and top_k sensitivity comparison are not included as verified tests.

**Safety-cap testing note:** The controlled safety-cap simulation verifies the 5-round guard logic. It is separate from a live Gemini API test of an agent reaching all five rounds.

## Safety Rules

- The agent does not invent order IDs or order statuses.
- Refund eligibility does not mean a refund has been approved or processed.
- The agent does not promise refunds or provide unsupported processing timelines.
- Order cancellation and refund eligibility are treated as separate decisions.
- The agent does not claim that a support or technical team has taken action without confirmation.
- Policy-related answers should be grounded in retrieved policy documents.
- If available policy documents do not contain the required information, the agent should not invent a policy rule.
- The agent only drafts customer replies and does not send messages or emails.

## Internship Project

**Program:** AI Engineer Virtual Internship  
**Organization:** SkillMe  
**Project:** TicketPilot — Week 2 Multi-Tool Triage Agent and Week 3 RAG for Policy-Grounded Replies

---

Built with Python, Google Gemini API, Function Calling, and Retrieval-Augmented Generation.

GitHub Repository: https://github.com/mohsinyaseen11/TicketPilot-Tool-Calling
