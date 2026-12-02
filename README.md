# TicketPilot — Multi-Tool Customer Support Triage Agent

TicketPilot is a Python-based AI customer support triage agent built with the Google Gemini API and function calling.

It analyzes customer support tickets, classifies their categories, calls relevant Python tools, and generates professional customer replies based on actual tool results.

## Features

- Classifies tickets into billing, shipping, bug, and other categories.
- Looks up order status using an order ID.
- Checks refund eligibility based on order status.
- Uses Gemini function calling to select and execute tools.
- Supports multi-turn tool calling.
- Includes a maximum of 5 tool-call rounds as a safety limit.
- Processes multiple customer support tickets from a JSON file.
- Generates professional customer replies.
- Includes prompt rules to prevent unsupported refund and cancellation claims.

## Available Tools

| Tool | Purpose |
|---|---|
| `classify_ticket_category()` | Classifies a ticket into one of four categories. |
| `lookup_order_status()` | Checks the current order status. |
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
├── .gitignore
└── .env
```

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/mohsinyaseen11/TicketPilot-Tool-Calling.git
cd TicketPilot-Tool-Calling
```

### 2. Install dependencies

```bash
pip install google-genai python-dotenv
```

### 3. Configure the API key

Create a `.env` file in the project folder:

```env
GEMINI_API_KEY=your_api_key_here
```

Replace the placeholder with your own Gemini API key.

### 4. Run the project

```bash
python main.py
```

The agent reads tickets from `tickets.json`, classifies them, executes relevant tools, and prints customer replies.

## Multi-Turn Tool Calling

The agent sends tool calls to Python, receives the results, and sends those results back to Gemini.

The loop continues until Gemini provides a final response or the maximum of 5 tool-call rounds is reached.

If the safety limit is reached, the agent prints a warning and stops further tool calling.

## Testing and Improvements

- Tested with sample customer support tickets.
- Verified ticket classification and tool execution.
- Tested tickets requiring multiple tools.
- Reviewed and improved incorrect tool selection.
- Improved system instructions to avoid unsupported customer-support claims.
- Included a safety-cap mechanism to prevent unlimited tool-calling loops.

## Safety Rules

- Refund eligibility does not mean a refund has been processed.
- Cancellation and refund eligibility are treated as separate decisions.
- The agent does not invent order status or refund information.
- The agent does not claim that a support or technical team has taken action without confirmation.

## Internship Project

**Week 2 — AI Engineer Virtual Internship**

SkillMe

---

Built with Python and Google Gemini Function Calling.
