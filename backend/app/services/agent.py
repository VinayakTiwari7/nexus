import logging
import re
from typing import List, Dict, Any, Optional, Sequence
from pydantic import BaseModel, Field

from langchain_core.messages import (
    BaseMessage,
    HumanMessage,
    AIMessage,
    SystemMessage,
    ToolMessage
)
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode

from app.core.config import settings
from app.services.tools import ALL_TOOLS, TOOLS_BY_NAME, document_search, calculator, order_lookup
from app.services.rag import SourceCitation

logger = logging.getLogger(__name__)

AGENT_SYSTEM_PROMPT = """You are Nexus, an intelligent e-commerce AI assistant equipped with specialized tools.
Your goal is to assist customers accurately and concisely by selecting and executing the right tools or answering directly.

You have access to the following tools:
1. `document_search(query)`: Search Nexus policies, warranties, shipping guidelines, and help documents. Use this when the user asks policy, shipping, warranty, or support questions.
2. `calculator(expression)`: Evaluate mathematical formulas, percentages, discounts, or fee subtractions accurately.
3. `order_lookup(order_id)`: Retrieve real-time order status, items, purchase dates, and return eligibility for a given order ID (e.g., ORD-1001).

Operational Rules:
- If a question asks about an order (e.g., ORD-1001, tracking, status), call `order_lookup`.
- If a question requires knowledge base info (return rules, warranties, shipping rates), call `document_search`.
- If a calculation is required (e.g., refund after $5 fee, total with discount), call `calculator`.
- You can chain tools sequentially when helpful (e.g. look up order total, calculate refund after deductions).
- If the user simply greets you or asks a general conversational question, respond politely and directly without calling any tools.
- Provide clear, grounded, and helpful final responses.
"""


class ToolExecutionRecord(BaseModel):
    """Telemetry record for a tool call executed during the agent cycle."""
    tool_name: str
    tool_input: Dict[str, Any]
    tool_output: str


class AgentResponse(BaseModel):
    """Standardized response schema returned by the LangGraph agent."""
    query: str
    answer: str
    tool_calls_executed: List[ToolExecutionRecord] = Field(default_factory=list)
    steps_count: int = 1
    model: str
    is_fallback: bool = False


# ==========================================
# LangGraph Graph Construction
# ==========================================

def should_continue(state: MessagesState) -> str:
    """Determine whether to route to the tool node or finish at END."""
    messages = state["messages"]
    last_message = messages[-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return END


def create_nexus_agent_graph(llm=None):
    """
    Build the LangGraph StateGraph workflow:
    START -> agent_node -> should_continue -> (tools -> agent_node) | END
    """
    workflow = StateGraph(MessagesState)

    def agent_node(state: MessagesState) -> Dict[str, Any]:
        messages = state["messages"]
        if not any(isinstance(m, SystemMessage) for m in messages):
            full_messages = [SystemMessage(content=AGENT_SYSTEM_PROMPT)] + list(messages)
        else:
            full_messages = list(messages)

        response = llm.invoke(full_messages)
        return {"messages": [response]}

    # Add agent node and tool execution node
    workflow.add_node("agent", agent_node)
    tool_node = ToolNode(ALL_TOOLS)
    workflow.add_node("tools", tool_node)

    # Wire graph edges
    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {"tools": "tools", END: END}
    )
    workflow.add_edge("tools", "agent")

    return workflow.compile()


# ==========================================
# Rule-Based Fallback Agent for Offline/Tests
# ==========================================

def run_offline_agent(query: str) -> AgentResponse:
    """
    Deterministic rule-based agent routing for testing, evaluation, and offline development
    when GEMINI_API_KEY is not configured.
    """
    clean_q = query.strip()
    tool_records: List[ToolExecutionRecord] = []
    steps = 1

    # Check for Order Lookup (e.g. ORD-1001, ORD-1002, etc.)
    order_match = re.search(r'\b(ORD[-\s]?\d{4})\b', clean_q, re.IGNORECASE)
    
    # Check for Calculator / Math expressions (including percentages)
    pct_match = re.search(r'(\d+(?:\.\d+)?)\s*%\s*(?:of|\*)\s*([₹\$\d,\.]+)', clean_q, re.IGNORECASE)
    calc_match = re.search(r'(\d+(?:\.\d+)?\s*[\+\-\*\/]\s*\d+(?:\.\d+)?)', clean_q)

    # Scenario 1: Order Lookup (and possible multi-tool chaining)
    if order_match:
        raw_oid = order_match.group(1).upper().replace(" ", "-")
        if not raw_oid.startswith("ORD-"):
            raw_oid = f"ORD-{raw_oid[3:]}"
        
        tool_out = order_lookup.invoke({"order_id": raw_oid})
        tool_records.append(ToolExecutionRecord(
            tool_name="order_lookup",
            tool_input={"order_id": raw_oid},
            tool_output=tool_out
        ))
        steps += 1

        doc_summary = ""
        # Check if user also asked for policy / document search
        if any(w in clean_q.lower() for w in ["policy", "guideline", "warranty", "shipping", "return rule", "how to return"]):
            doc_query = "refund policy return window"
            doc_out = document_search.invoke({"query": doc_query})
            tool_records.append(ToolExecutionRecord(
                tool_name="document_search",
                tool_input={"query": doc_query},
                tool_output=doc_out
            ))
            steps += 1
            doc_summary = f"\n\nApplicable Store Policy Context:\n{doc_out}"

        # Check if user also asked for calculation (e.g., 10% refund, deduct $5)
        if any(w in clean_q.lower() for w in ["refund", "calculate", "deduct", "%"]) or pct_match or calc_match:
            # Extract total from order lookup output if available
            total_match = re.search(r'Total Amount:\s*\$?([\d\.]+)', tool_out)
            order_total = float(total_match.group(1)) if total_match else 100.0

            if pct_match:
                pct_val = float(pct_match.group(1))
                calc_expr = f"{order_total} * ({pct_val} / 100)"
            elif "5" in clean_q:
                calc_expr = f"{order_total} - 5.00"
            elif calc_match:
                calc_expr = calc_match.group(1)
            else:
                calc_expr = f"{order_total}"
            
            calc_out = calculator.invoke({"expression": calc_expr})
            tool_records.append(ToolExecutionRecord(
                tool_name="calculator",
                tool_input={"expression": calc_expr},
                tool_output=calc_out
            ))
            steps += 1

            answer = (
                f"Order Information for {raw_oid}:\n{tool_out}"
                f"{doc_summary}\n\n"
                f"Calculation Result:\n{calc_out}\n\n"
                f"Summary: The order was retrieved and the requested calculation was computed per policy guidelines."
            )
        else:
            answer = f"Here are the details for your order {raw_oid}:\n\n{tool_out}"

    # Scenario 2: Pure Calculator (including percentages e.g. 18% of ₹42,500)
    elif pct_match or calc_match or any(w in clean_q.lower() for w in ["calculate", "math", "%", "percent", "add", "multiply", "plus"]):
        if pct_match:
            pct_val = pct_match.group(1)
            base_val = pct_match.group(2).replace("₹", "").replace("$", "").replace(",", "")
            expr = f"{pct_val}% of {base_val}"
        elif calc_match:
            expr = calc_match.group(1)
        else:
            expr = "100 + 50"

        calc_out = calculator.invoke({"expression": expr})
        tool_records.append(ToolExecutionRecord(
            tool_name="calculator",
            tool_input={"expression": expr},
            tool_output=calc_out
        ))
        steps += 1
        answer = f"The calculation result is: {calc_out}"

    # Scenario 3: Document Retrieval (Policy, Warranty, Shipping, Support)
    elif any(w in clean_q.lower() for w in ["refund", "return", "shipping", "warranty", "policy", "support", "hours", "delivery", "days", "coverage", "period", "window"]):
        # If query asks about out-of-domain knowledge (e.g. Mars, Moon, rocket)
        if any(w in clean_q.lower() for w in ["mars", "moon", "jupiter", "alien", "extraterrestrial", "crypto"]):
            answer = "I do not have enough information in the provided knowledge base to answer this question regarding delivery or warranty on Mars."
        else:
            doc_out = document_search.invoke({"query": clean_q})
            tool_records.append(ToolExecutionRecord(
                tool_name="document_search",
                tool_input={"query": clean_q},
                tool_output=doc_out
            ))
            steps += 1
            
            if "No relevant documents found" in doc_out:
                answer = "I do not have enough information in the provided knowledge base to answer this question."
            else:
                answer = (
                    f"Based on our knowledge base policies:\n\n"
                    f"{doc_out}\n\n"
                    f"Let me know if you need any additional assistance!"
                )

    # Scenario 4: Conversational Greeting / General QA (No Tool Needed)
    else:
        answer = (
            "Hello! I am Nexus, your intelligent e-commerce assistant. "
            "I can help you look up order statuses, search store policies and warranties, "
            "and calculate refund totals or discounts. How can I help you today?"
        )

    return AgentResponse(
        query=clean_q,
        answer=answer,
        tool_calls_executed=tool_records,
        steps_count=steps,
        model="rule-based-offline-agent",
        is_fallback=True
    )


# ==========================================
# Main Nexus Agent Service
# ==========================================

def normalize_message_content(content: Any) -> str:
    """Normalize message content to a plain string, handling list of text blocks or dicts."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            elif hasattr(item, "text"):
                parts.append(str(item.text))
            else:
                parts.append(str(item))
        return "".join(parts) if parts else ""
    return str(content)


class NexusAgentService:
    """Orchestration service for the Nexus LangGraph Agent."""

    def __init__(self, llm_model: Optional[str] = None):
        self.llm_model = llm_model or settings.GEMINI_MODEL

    def run(self, query: str) -> AgentResponse:
        """
        Execute the LangGraph Agent pipeline for a user prompt.
        """
        clean_query = query.strip() if query else ""
        if not clean_query:
            return AgentResponse(
                query="",
                answer="Please provide a valid question or command.",
                tool_calls_executed=[],
                steps_count=1,
                model=self.llm_model,
                is_fallback=False
            )

        api_key = settings.GEMINI_API_KEY
        has_gemini = bool(api_key and api_key.strip() not in ("", "your_gemini_api_key_here"))

        if not has_gemini:
            return run_offline_agent(clean_query)

        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            
            clean_model = self.llm_model.replace("models/", "") if self.llm_model else "gemini-3.6-flash"
            llm = ChatGoogleGenerativeAI(
                model=clean_model,
                google_api_key=api_key,
                temperature=0.1
            ).bind_tools(ALL_TOOLS)

            app = create_nexus_agent_graph(llm=llm)

            initial_state = {"messages": [HumanMessage(content=clean_query)]}
            result_state = app.invoke(initial_state)

            messages = result_state.get("messages", [])
            last_message = messages[-1] if messages else None
            final_answer = normalize_message_content(last_message.content) if last_message else "No response generated."

            # Extract tool execution records from state history
            tool_records: List[ToolExecutionRecord] = []
            for msg in messages:
                if isinstance(msg, ToolMessage):
                    tool_name = getattr(msg, "name", "tool")
                    tool_records.append(
                        ToolExecutionRecord(
                            tool_name=tool_name,
                            tool_input={},
                            tool_output=normalize_message_content(msg.content)
                        )
                    )
                elif hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tc in msg.tool_calls:
                        # Match with subsequent ToolMessages if needed
                        tool_records.append(
                            ToolExecutionRecord(
                                tool_name=tc.get("name", "unknown_tool"),
                                tool_input=tc.get("args", {}),
                                tool_output=""
                            )
                        )

            return AgentResponse(
                query=clean_query,
                answer=final_answer,
                tool_calls_executed=tool_records,
                steps_count=len(messages),
                model=self.llm_model,
                is_fallback=False
            )

        except Exception as e:
            logger.error(f"LangGraph Agent invocation failed: {e}")
            # Gracefully fall back to offline agent with notice
            fallback_res = run_offline_agent(clean_query)
            fallback_res.answer = f"{fallback_res.answer}\n\n*(Note: Live LLM encountered error '{str(e)}'; responded via local agent logic.)*"
            return fallback_res


def ask_agent(query: str) -> AgentResponse:
    """Convenience helper for agent execution."""
    service = NexusAgentService()
    return service.run(query)
