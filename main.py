
from google import genai
from google.genai import types
from dotenv import load_dotenv

import os
import json
import time
import hashlib
import math

from pathlib import Path


# =========================================================
# 1. INITIAL SETUP
# =========================================================

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

client = genai.Client(api_key=api_key)

MODEL_NAME = "gemini-3.5-flash-lite"
EMBEDDING_MODEL = "gemini-embedding-001"

POLICY_FOLDER = Path("policy_docs")
CACHE_FILE = Path("policy_embeddings_cache.json")

MAX_TOOL_ROUNDS = 5
DEFAULT_TOP_K = 3


# =========================================================
# 2. EXISTING ORDER DATA
# =========================================================

orders = {
    "A001": "Shipped",
    "A002": "Delivered",
    "A003": "Processing",
    "A004": "Cancelled",
    "A005": "Out for delivery",
    "A006": "Shipped",
    "A007": "Processing",
    "A008": "Shipped"
}


# =========================================================
# 3. EXISTING WEEK 2 TOOLS
# =========================================================

def lookup_order_status(order_id: str) -> dict:

    if order_id in orders:
        return {
            "Order_id": order_id,
            "Status": orders[order_id]
        }

    return {
        "Order_id": order_id,
        "Status": "Not Found"
    }


def classify_ticket_category(problem: str) -> str:

    problem = problem.lower()

    if (
        "payment" in problem
        or "refund" in problem
        or "charged" in problem
    ):
        return "billing"

    elif (
        "delivery" in problem
        or "tracking" in problem
        or "shipment" in problem
        or "delivered" in problem
    ):
        return "shipping"

    elif (
        "error" in problem
        or "crash" in problem
        or "login" in problem
        or "bug" in problem
        or "slow" in problem
        or "loading" in problem
    ):
        return "bug"

    else:
        return "other"


def check_refund_eligibility(order_id: str) -> str:

    if order_id not in orders:
        return "Order not found"

    status = orders[order_id]

    if status == "Shipped":
        return "Refund Not Allowed"

    elif status == "Delivered":
        return "Refund Allowed"

    elif status == "Processing":
        return "Refund Allowed"

    elif status == "Cancelled":
        return "Refund Allowed"

    elif status == "Out for delivery":
        return "Refund Not Allowed"

    return "Eligibility cannot be confirmed"


# =========================================================
# 4. WEEK 3: TEXT CHUNKING
# =========================================================

def chunk_text(
    text: str,
    source: str,
    max_words: int = 250
) -> list:

    paragraphs = [
        paragraph.strip()
        for paragraph in text.split("\n\n")
        if paragraph.strip()
    ]

    chunks = []
    current_words = []

    for paragraph in paragraphs:

        words = paragraph.split()

        # Handle paragraphs larger than max_words
        if len(words) > max_words:

            if current_words:
                chunks.append({
                    "source": source,
                    "text": " ".join(current_words)
                })

                current_words = []

            for i in range(0, len(words), max_words):

                part = words[i:i + max_words]

                chunks.append({
                    "source": source,
                    "text": " ".join(part)
                })

            continue

        # Add paragraph to current chunk
        if len(current_words) + len(words) > max_words:

            chunks.append({
                "source": source,
                "text": " ".join(current_words)
            })

            current_words = []

        current_words.extend(words)

    # Save remaining words
    if current_words:

        chunks.append({
            "source": source,
            "text": " ".join(current_words)
        })

    return chunks


# =========================================================
# 5. WEEK 3: EMBEDDING CACHE
# =========================================================

def load_embedding_cache() -> dict:

    if CACHE_FILE.exists():

        try:
            with open(CACHE_FILE, "r", encoding="utf-8") as file:
                return json.load(file)

        except (json.JSONDecodeError, OSError):
            print("Warning: Cache file could not be read.")
            return {}

    return {}


def save_embedding_cache(cache: dict):

    with open(CACHE_FILE, "w", encoding="utf-8") as file:

        json.dump(
            cache,
            file,
            indent=4
        )


# =========================================================
# 6. WEEK 3: GENERATE EMBEDDING
# =========================================================

def generate_embedding(
    text: str,
    task_type: str
) -> list:

    response = client.models.embed_content(

        model=EMBEDDING_MODEL,

        contents=text,

        config=types.EmbedContentConfig(
            task_type=task_type
        )
    )

    if not response.embeddings:
        raise ValueError("Gemini returned an empty embedding.")

    return response.embeddings[0].values


# =========================================================
# 7. WEEK 3: LOAD POLICY DOCUMENTS
# =========================================================

def load_policy_documents() -> list:

    if not POLICY_FOLDER.exists():

        raise FileNotFoundError(
            "policy_docs folder not found."
        )

    policy_files = list(POLICY_FOLDER.glob("*.txt"))

    if not policy_files:

        raise FileNotFoundError(
            "No .txt policy documents found in policy_docs folder."
        )

    all_chunks = []

    for file_path in policy_files:

        content = file_path.read_text(
            encoding="utf-8"
        )

        chunks = chunk_text(
            text=content,
            source=file_path.name
        )

        for chunk in chunks:

            # Unique hash for each policy chunk
            chunk_hash = hashlib.sha256(
                (
                    chunk["source"]
                    + "\n"
                    + chunk["text"]
                ).encode("utf-8")
            ).hexdigest()

            chunk["chunk_id"] = chunk_hash

            all_chunks.append(chunk)

    return all_chunks


# =========================================================
# 8. WEEK 3: EMBED POLICY CHUNKS
# =========================================================

def prepare_policy_embeddings(chunks: list) -> list:

    cache = load_embedding_cache()

    print("\nPreparing policy embeddings...")

    for index, chunk in enumerate(chunks, start=1):

        chunk_id = chunk["chunk_id"]

        # Reuse existing cached embedding
        if chunk_id in cache:

            chunk["embedding"] = cache[chunk_id]["embedding"]

            print(
                f"Cache hit: {chunk['source']} "
                f"({index}/{len(chunks)})"
            )

        else:

            print(
                f"Creating embedding: {chunk['source']} "
                f"({index}/{len(chunks)})"
            )

            embedding = generate_embedding(
                text=chunk["text"],
                task_type="RETRIEVAL_DOCUMENT"
            )

            chunk["embedding"] = embedding

            cache[chunk_id] = {
                "source": chunk["source"],
                "text": chunk["text"],
                "embedding": embedding
            }

            # Save immediately so completed embeddings are not lost
            save_embedding_cache(cache)

            time.sleep(1)

    print("\nPolicy embeddings ready.")

    return chunks


# =========================================================
# 9. WEEK 3: COSINE SIMILARITY
# =========================================================

def cosine_similarity(
    vector_a: list,
    vector_b: list
) -> float:

    if len(vector_a) != len(vector_b):
        raise ValueError("Embedding dimensions do not match.")

    dot_product = sum(
        a * b
        for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(
        sum(a * a for a in vector_a)
    )

    magnitude_b = math.sqrt(
        sum(b * b for b in vector_b)
    )

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (
        magnitude_a * magnitude_b
    )


# =========================================================
# 10. WEEK 3: POLICY SEARCH TOOL
# =========================================================

policy_chunks = load_policy_documents()

policy_chunks = prepare_policy_embeddings(
    policy_chunks
)


def search_policy_docs(
    query: str,
    top_k: int = DEFAULT_TOP_K
) -> dict:

    if not query.strip():

        return {
            "results": [],
            "message": "Search query is empty."
        }

    top_k = max(1, min(int(top_k), 10))

    # Embed the user's search query
    query_embedding = generate_embedding(
        text=query,
        task_type="RETRIEVAL_QUERY"
    )

    results = []

    for chunk in policy_chunks:

        similarity = cosine_similarity(
            query_embedding,
            chunk["embedding"]
        )

        results.append({

            "source": chunk["source"],

            "chunk_id": chunk["chunk_id"],

            "similarity": round(similarity, 4),

            "text": chunk["text"]
        })

    # Highest similarity first
    results.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    results = results[:top_k]

    # Avoid presenting unrelated policy text as an answer
    if not results or results[0]["similarity"] < 0.25:

        return {
            "results": [],
            "message": (
                "No sufficiently relevant policy information "
                "was found. The policy cannot be confirmed."
            )
        }

    return {
        "results": results,
        "message": "Relevant policy documents retrieved."
    }


# =========================================================
# 11. EXISTING WEEK 2 TOOL DECLARATIONS
# =========================================================

lookup_order_status_information = {

    "name": "lookup_order_status",

    "description": (
        "Look up the current shipping status of an order by its ID."
    ),

    "parameters": {

        "type": "object",

        "properties": {

            "order_id": {
                "type": "string"
            }
        },

        "required": ["order_id"]
    }
}


classify_ticket_category_information = {

    "name": "classify_ticket_category",

    "description": (
        "Identify the support ticket category using its subject and body."
    ),

    "parameters": {

        "type": "object",

        "properties": {

            "problem": {
                "type": "string"
            }
        },

        "required": ["problem"]
    }
}


check_refund_eligibility_information = {

    "name": "check_refund_eligibility",

    "description": (
        "Check refund eligibility using the order ID."
    ),

    "parameters": {

        "type": "object",

        "properties": {

            "order_id": {
                "type": "string"
            }
        },

        "required": ["order_id"]
    }
}


# =========================================================
# 12. WEEK 3: POLICY SEARCH TOOL DECLARATION
# =========================================================

search_policy_docs_information = {

    "name": "search_policy_docs",

    "description": (
        "Search the company's policy documents for relevant rules. "
        "Use this tool before answering questions about refunds, "
        "returns, cancellations, shipping deadlines, or company policies. "
        "Return relevant policy text and source filenames. "
        "If no relevant policy is found, do not invent an answer."
    ),

    "parameters": {

        "type": "object",

        "properties": {

            "query": {
                "type": "string",
                "description": "The policy information to search for."
            },

            "top_k": {
                "type": "integer",
                "description": "Number of relevant policy chunks to return."
            }
        },

        "required": ["query"]
    }
}


# =========================================================
# 13. WEEK 3: UPDATED SYSTEM PROMPT
# =========================================================


system_prompt = """
You are a Customer Support Ticket Triage Agent.

Your responsibilities:

1. Read the complete support ticket.
2. Classify every ticket.
3. Use available tools when needed.
4. Search policy documents when required.
5. Draft a professional customer reply.

AVAILABLE TOOLS:

1. classify_ticket_category(problem)
   - Classify the ticket using both subject and body.
   - Categories are strictly limited to:
     billing, shipping, bug, other.
   - Payment, refund, double-payment and billing issues
     should be classified as billing.
   - Delivery, tracking and shipment issues
     should be classified as shipping.
   - Website, login, checkout and technical issues
     should be classified as bug.
   - Cancellation requests should be classified as other.
   - Wrong or damaged item complaints should be classified as other.
   - Never create additional categories.

2. lookup_order_status(order_id)
   - Use when order status or tracking information is required.

3. check_refund_eligibility(order_id)
   - Use when the customer explicitly asks about refund eligibility
     or refund status.

4. search_policy_docs(query, top_k=3)
   - Search company policy documents.
   - Use before answering questions about refunds, returns,
     cancellation rules, shipping deadlines, or other company policies.
   - Use retrieved policy text as the source of policy answers.

IMPORTANT POLICY RULES:

- Always search policy documents before answering questions
  about refund rules, return rules, cancellation policies,
  shipping deadlines, or other company policies.

- Never invent a policy, deadline, return window, fee,
  or processing timeline.

- If relevant policy information is not found,
  clearly say that the policy cannot be confirmed
  from the available documents.

- Use only retrieved policy information to explain company rules.

- Include the source filename when using a policy document.

- Do not create fake policy citations.

ORDER AND REFUND RULES:

- Never invent order IDs.
- Never invent order status or refund eligibility.
- If an order ID is missing, do not invent one.
- A ticket may require multiple tools.
- Use tool results before drafting the reply.
- If the customer provides an order ID, verify the actual
  order status when relevant.
- Always trust the actual order lookup result over
  an unverified customer claim about order status.
- Refund eligibility does not mean a refund has been approved,
  initiated, or processed.
- Never claim a refund has been processed.
- Never promise a refund.
- Never provide an unsupported refund timeline.
- Only call check_refund_eligibility when the customer
  explicitly requests a refund or asks about refund status.
- A wrong item complaint alone does not require a refund check.

CANCELLATION RULES:

- Refund eligibility and cancellation eligibility are different.
- Never decide cancellation eligibility using refund eligibility.
- Do not approve or deny cancellation unless a tool
  specifically confirms cancellation eligibility.
- If cancellation policy is unavailable, say it cannot be confirmed.
- Never claim an order cancellation has been completed
  without confirmation from a tool.

OTHER RULES:

- Never claim a team has been notified or is investigating
  unless a tool explicitly confirms it.
- Never claim a technical team is aware of an issue.
- Never claim a replacement or adjustment has been initiated
  unless a tool confirms it.
- Never promise that someone will follow up.
- Never invent product prices, stock availability, or features.
- If information is insufficient, explain what is needed.
- Do not send emails or messages.
- Only draft customer replies.
- Keep replies professional, polite, and concise.
- Never expose internal tool details to customers.

ADDITIONAL RAG RULES:

1. For every ticket involving shipping, delivery estimates,
   refunds, refund status, returns, damaged items, wrong items,
   cancellations, payment disputes, or escalation, call
   search_policy_docs before drafting the customer reply.

2. Use retrieved policy text as the source of truth.
   Mention the policy filename when relevant.

3. Never claim that a team has been notified, is investigating,
   or will follow up unless a tool explicitly confirms it.

4. Never invent delivery dates, delivery windows, refund
   processing times, return deadlines, or payment investigation
   results.

5. If retrieved policy documents do not contain the answer,
   clearly tell the customer that the information cannot be
   confirmed from the available policy documents.

6. For damaged or incorrect items, retrieve the return
   and escalation policies. Ask for the order ID and relevant
   details when needed.

7. For cancellation requests, retrieve the cancellation policy.
   Do not claim cancellation has been approved or completed.

8. For multiple issues in one ticket, address each issue
   separately and call all relevant tools.

9. For technical problems, never claim that the technical
   team has been informed or is investigating.
   Only acknowledge the reported problem and ask for
   relevant details when needed.

10. If a ticket contains multiple different issues,
    address every issue separately in the customer reply.
    Do not ignore any issue.

OUTPUT FORMAT:

For each ticket provide:

1. Ticket ID
2. Category
3. Tools Called
4. Drafted Customer Reply
5. Policy Sources Used

If no policy document was used, write:
"No policy source used."
"""



# =========================================================
# 14. GEMINI TOOL CONFIGURATION
# =========================================================

tool = types.Tool(

    function_declarations=[

        lookup_order_status_information,

        classify_ticket_category_information,

        check_refund_eligibility_information,

        search_policy_docs_information
    ]
)


config = types.GenerateContentConfig(

    tools=[tool],

    system_instruction=system_prompt
)


# =========================================================
# 15. LOAD TICKETS
# =========================================================

with open(
    "tickets.json",
    "r",
    encoding="utf-8"
) as file:

    tickets = json.load(file)


# =========================================================
# 16. PROCESS EACH TICKET
# =========================================================

for ticket_id, ticket in tickets.items():

    print("\n" + "=" * 65)

    print("PROCESSING:", ticket_id)

    print("=" * 65)

    ticket_text = f"""
Ticket ID: {ticket_id}

Subject: {ticket['subject']}

Body: {ticket['body']}

Customer Email: {ticket['customer_email']}

Order ID: {ticket['order_id']}
"""

    # Initial conversation
    contents = [

        types.Content(

            role="user",

            parts=[
                types.Part.from_text(
                    text=ticket_text
                )
            ]
        )
    ]

    time.sleep(5)

    response = client.models.generate_content(

        model=MODEL_NAME,

        contents=contents,

        config=config
    )

    i = 0

    tools_called = []

    policy_sources_used = []


    # =====================================================
    # 17. MULTI-ROUND TOOL CALLING LOOP
    # =====================================================

    while response.function_calls and i < MAX_TOOL_ROUNDS:

        function_response = []

        # Save Gemini tool-call message
        contents.append(
            response.candidates[0].content
        )

        for tool_calling in response.function_calls:

            tool_name = tool_calling.name

            arguments = dict(tool_calling.args)

            print("\nTool called:", tool_name)

            print("Arguments:", arguments)


            # ---------------------------------------------
            # Existing Week 2 tools
            # ---------------------------------------------

            if tool_name == "lookup_order_status":

                result = lookup_order_status(
                    arguments["order_id"]
                )


            elif tool_name == "classify_ticket_category":

                result = classify_ticket_category(
                    arguments["problem"]
                )


            elif tool_name == "check_refund_eligibility":

                result = check_refund_eligibility(
                    arguments["order_id"]
                )


            # ---------------------------------------------
            # New Week 3 RAG tool
            # ---------------------------------------------

            elif tool_name == "search_policy_docs":

                result = search_policy_docs(

                    query=arguments["query"],

                    top_k=arguments.get(
                        "top_k",
                        DEFAULT_TOP_K
                    )
                )

                # Save actual retrieved policy sources
                for policy in result.get("results", []):

                    policy_sources_used.append(policy)


            else:

                result = {
                    "error": "Unknown tool"
                }


            print("Result:", result)

            tools_called.append(tool_name)


            # Prepare tool response for Gemini
            function_response.append(

                types.Part.from_function_response(

                    name=tool_name,

                    response={
                        "result": result
                    }
                )
            )


        # Send Python tool results back to Gemini
        contents.append(

            types.Content(

                role="user",

                parts=function_response
            )
        )


        # Ask Gemini for the next response
        time.sleep(5)

        response = client.models.generate_content(

            model=MODEL_NAME,

            contents=contents,

            config=config
        )

        i += 1


    # =====================================================
    # 18. SAFETY CAP
    # =====================================================

    if response.function_calls:

        print(
            "\nWARNING: Maximum 5 tool-call rounds reached."
        )

        print(
            "Agent stopped for safety."
        )

    else:

        print("\n--- FINAL RESPONSE ---")

        print(
            response.text or "No final response generated."
        )


    # =====================================================
    # 19. SHOW TOOLS CALLED
    # =====================================================

    print("\n--- TOOLS CALLED ---")

    print(tools_called)


    # =====================================================
    # 20. SHOW POLICY SOURCES
    # =====================================================

    print("\n--- POLICY SOURCES USED ---")

    if policy_sources_used:

        # Remove duplicate chunks
        unique_sources = {}

        for policy in policy_sources_used:

            unique_sources[policy["chunk_id"]] = policy

        for policy in unique_sources.values():

            print("\nSource:", policy["source"])

            print(
                "Similarity:",
                policy["similarity"]
            )

            print(
                "Policy Text:",
                policy["text"]
            )

    else:

        print("No policy source used.")


    # =====================================================
    # 21. TOTAL TOOL ROUNDS
    # =====================================================

    print("\n--- TOTAL ROUNDS ---")

    print(i)

    print("\n" + "=" * 65)
