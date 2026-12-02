# TicketPilot — Multi-Tool Customer Support Triage Agent

TicketPilot is a Python-based AI customer support triage agent built using the Google Gemini API and function calling.

It analyzes customer support tickets, classifies their categories, selects relevant Python tools, and generates professional customer replies based on actual tool results.

## Features

- Classifies tickets into four categories: billing, shipping, bug, and other.
- Looks up order status using an order ID.
- Checks refund eligibility based on order status.
- Uses Gemini function calling to select and execute tools.
- Supports multi-turn tool calling.
- Includes a maximum of 5 tool-call rounds as a safety limit.
- Processes multiple customer support tickets from a JSON file.
- Generates professional and context-aware customer replies.
- Uses system prompt rules to prevent unsupported refund, cancellation, and technical-support claims.

## Available Tools

| Tool | Purpose |
|---|---|
| `classify_ticket_category()` | Classifies a ticket into billing, shipping, bug, or other. |
| `lookup_order_status()` | Retrieves the current order status using an order ID. |
| `check_refund_eligibility()` | Checks whether an order is eligible for a refund. |

## Technologies Used

- Python
- Google Gemini API
- Google GenAI SDK
- Function Calling
- JSON
- python-dotenv

## Project Structure

```text
TicketPilot-Tool-Calling/
│
├── main.py
├── tickets.json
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

The agent reads customer tickets from `tickets.json`, classifies each ticket, executes relevant tools, and prints the final customer replies.

## Multi-Turn Tool Calling

TicketPilot uses Gemini function calling to interact with Python tools.

The workflow:

1. Gemini receives a customer support ticket.
2. Gemini determines the ticket category and required tools.
3. Python executes the requested functions.
4. Tool results are sent back to Gemini.
5. Gemini uses the results to prepare a customer reply.
6. The process continues until Gemini returns a final response or the safety limit is reached.

## Safety Cap

The agent includes a maximum limit of **5 tool-call rounds**.

```python
while response.function_calls and i < 5:
```

If the agent continues requesting tools after reaching the limit, it prints a warning and stops further tool calling.

This mechanism helps prevent unlimited tool-calling loops.

## Testing and Improvements

The project was tested using sample customer support tickets.

Testing and improvements included:

- Tested ticket classification across different support categories.
- Verified order status lookup.
- Verified refund eligibility checks.
- Tested tickets requiring multiple tools.
- Manually reviewed incorrect category and tool selections.
- Improved system instructions to prevent unnecessary refund-tool calls.
- Improved responses to avoid unsupported claims about technical teams.
- Implemented a maximum 5-round safety cap.
- Tested the safety-cap guard using a controlled simulation.

**Testing note:** The controlled safety-cap simulation verifies the 5-round guard logic. It is separate from a live Gemini API test of an agent reaching all five rounds.

## Safety Rules

- The agent does not invent order IDs or order statuses.
- Refund eligibility does not mean a refund has been approved or processed.
- The agent does not promise refunds or provide unsupported processing timelines.
- Order cancellation and refund eligibility are treated as separate decisions.
- The agent does not claim that a support or technical team has taken action without confirmation.
- The agent only drafts customer replies and does not send messages or emails.

## Internship Project

**Program:** AI Engineer Virtual Internship  
**Organization:** SkillMe  
**Project:** Week 2 — Multi-Tool Triage Agent

---

Built with Python, Google Gemini API, and Function Calling.

GitHub Repository: https://github.com/mohsinyaseen11/TicketPilot-Tool-Calling
