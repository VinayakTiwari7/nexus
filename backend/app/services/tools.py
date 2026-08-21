import ast
import operator
import re
from typing import Dict, Any, List
from langchain_core.tools import tool
from app.services.retrieval import RetrievalService


# ==========================================
# 1. Document Search Tool (RAG Retrieval)
# ==========================================

@tool
def document_search(query: str) -> str:
    """
    Search the Nexus knowledge base for policies, warranties, shipping information, 
    customer support guidelines, and product return rules.
    
    Args:
        query: The search query to look up in the documents.
    """
    if not query or not query.strip():
        return "Please provide a non-empty search query."

    try:
        service = RetrievalService()
        result = service.retrieve(query=query.strip(), top_k=3)
        if not result.chunks:
            return "No relevant documents found in the knowledge base."

        formatted_chunks = []
        for idx, c in enumerate(result.chunks, 1):
            formatted_chunks.append(
                f"[Source {idx}]\n"
                f"Document: {c.title}\n"
                f"File: {c.filename}\n"
                f"Section: {c.section}\n"
                f"Content:\n{c.content}"
            )

        return "\n\n---\n\n".join(formatted_chunks)
    except Exception as e:
        return f"Error executing document search: {str(e)}"


# ==========================================
# 2. Calculator Tool (Safe Arithmetic)
# ==========================================

# Allowed operators for safe AST evaluation
_ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval_node(node):
    """Recursively evaluate an AST node containing only arithmetic operations."""
    if isinstance(node, ast.Constant):  # Numbers
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError(f"Unsupported constant type: {type(node.value)}")
    elif isinstance(node, ast.BinOp):  # Binary operations (a + b, a * b)
        op_type = type(node.op)
        if op_type not in _ALLOWED_OPERATORS:
            raise ValueError(f"Unsupported operator: {op_type.__name__}")
        left = _safe_eval_node(node.left)
        right = _safe_eval_node(node.right)
        return _ALLOWED_OPERATORS[op_type](left, right)
    elif isinstance(node, ast.UnaryOp):  # Unary operations (-a, +a)
        op_type = type(node.op)
        if op_type not in _ALLOWED_OPERATORS:
            raise ValueError(f"Unsupported unary operator: {op_type.__name__}")
        operand = _safe_eval_node(node.operand)
        return _ALLOWED_OPERATORS[op_type](operand)
    elif isinstance(node, ast.Call):  # Allowed helper functions (round, abs, min, max)
        func_name = getattr(node.func, 'id', None)
        if func_name in ('round', 'abs', 'min', 'max'):
            args = [_safe_eval_node(arg) for arg in node.args]
            fn = {'round': round, 'abs': abs, 'min': min, 'max': max}[func_name]
            return fn(*args)
        raise ValueError(f"Unsupported function call: {func_name}")
    else:
        raise ValueError(f"Unsupported syntax expression: {type(node).__name__}")


@tool
def calculator(expression: str) -> str:
    """
    Perform accurate mathematical calculations for order totals, price discounts, 
    refund deductions, tax calculations, and currency amounts.
    
    Args:
        expression: The mathematical expression to evaluate (e.g., "199.99 - 5.00", "150 * 0.85", "round(89 * 1.18, 2)").
    """
    if not expression or not expression.strip():
        return "Please provide a valid math expression."

    clean_expr = expression.strip().replace("$", "").replace("₹", "").replace("€", "").replace("£", "")
    # Remove commas only when used as thousand separators (e.g. 1,000 -> 1000)
    clean_expr = re.sub(r'(?<=\d),(?=\d{3}\b)', '', clean_expr)

    # Convert natural percent syntax e.g. "18% of 42500" to "42500 * (18 / 100)"
    percent_of_match = re.search(r'(\d+(?:\.\d+)?)\s*%\s*(?:of|\*)\s*(\d+(?:\.\d+)?)', clean_expr, re.IGNORECASE)
    if percent_of_match:
        pct = percent_of_match.group(1)
        base = percent_of_match.group(2)
        clean_expr = f"{base} * ({pct} / 100)"
    else:
        # Replace standalone percentages like 18% with (18 / 100)
        clean_expr = re.sub(r'(\d+(?:\.\d+)?)\s*%', r'(\1 / 100)', clean_expr)

    try:
        parsed = ast.parse(clean_expr, mode='eval')
        result = _safe_eval_node(parsed.body)
        if isinstance(result, float):
            result = round(result, 4)
            if result.is_integer():
                result = int(result)
        return f"{expression.strip()} = {result}"
    except Exception as e:
        return f"Calculation error for '{expression}': {str(e)}"


# ==========================================
# 3. Order Lookup Tool (E-Commerce Tracking)
# ==========================================

MOCK_ORDERS: Dict[str, Dict[str, Any]] = {
    "ORD-1001": {
        "order_id": "ORD-1001",
        "customer": "John Doe",
        "email": "john.doe@example.com",
        "purchase_date": "2026-08-05",
        "status": "Delivered",
        "delivery_date": "2026-08-08",
        "items": [
            {"name": "Wireless Noise-Canceling Headphones", "sku": "WH-1000", "price": 199.99, "qty": 1}
        ],
        "subtotal": 199.99,
        "shipping_fee": 0.00,
        "total": 199.99,
        "tracking_number": "TRK-98765432",
        "carrier": "FedEx Express",
        "return_eligible": True,
        "notes": "Delivered 13 days ago. Within standard 30-day return window."
    },
    "ORD-1002": {
        "order_id": "ORD-1002",
        "customer": "Sarah Connor",
        "email": "sarah.c@example.com",
        "purchase_date": "2026-08-18",
        "status": "In Transit",
        "delivery_date": None,
        "items": [
            {"name": "Smart Fitness Watch", "sku": "SFW-200", "price": 149.50, "qty": 1}
        ],
        "subtotal": 149.50,
        "shipping_fee": 5.00,
        "total": 154.50,
        "tracking_number": "TRK-11223344",
        "carrier": "UPS Ground",
        "return_eligible": False,
        "notes": "Currently in transit. Estimated delivery in 2 business days."
    },
    "ORD-1003": {
        "order_id": "ORD-1003",
        "customer": "Alex Rivera",
        "email": "alex.r@example.com",
        "purchase_date": "2026-06-15",
        "status": "Delivered",
        "delivery_date": "2026-06-19",
        "items": [
            {"name": "Mechanical Gaming Keyboard RGB", "sku": "MKB-RGB", "price": 89.00, "qty": 1}
        ],
        "subtotal": 89.00,
        "shipping_fee": 0.00,
        "total": 89.00,
        "tracking_number": "TRK-55443322",
        "carrier": "USPS Priority",
        "return_eligible": False,
        "notes": "Delivered >60 days ago. Outside 30-day return window. Covered under 2-year manufacturer warranty."
    },
    "ORD-1004": {
        "order_id": "ORD-1004",
        "customer": "Emily Blunt",
        "email": "emily.b@example.com",
        "purchase_date": "2026-08-10",
        "status": "Delivered",
        "delivery_date": "2026-08-12",
        "items": [
            {"name": "Personalized Engraved Silver Pendant", "sku": "ENG-SLV-01", "price": 120.00, "qty": 1}
        ],
        "subtotal": 120.00,
        "shipping_fee": 0.00,
        "total": 120.00,
        "tracking_number": "TRK-77889900",
        "carrier": "DHL Express",
        "return_eligible": False,
        "notes": "Customized / Personalized item. Excluded from standard returns per Refund Policy Section 3."
    },
    "ORD-1005": {
        "order_id": "ORD-1005",
        "customer": "Michael Scott",
        "email": "michael.s@example.com",
        "purchase_date": "2026-08-20",
        "status": "Processing",
        "delivery_date": None,
        "items": [
            {"name": "Ultra-HD 4K Streaming Webcam", "sku": "CAM-4K", "price": 79.99, "qty": 2}
        ],
        "subtotal": 159.98,
        "shipping_fee": 0.00,
        "total": 159.98,
        "tracking_number": "Pending",
        "carrier": "Standard Delivery",
        "return_eligible": False,
        "notes": "Order is being prepared at the fulfillment warehouse."
    }
}


@tool
def order_lookup(order_id: str) -> str:
    """
    Look up customer order status, purchased items, order totals, shipping carrier, 
    tracking numbers, delivery dates, and return eligibility by order ID.
    
    Args:
        order_id: The order identifier (e.g., "ORD-1001", "ORD-1002", "ORD-1003", "ORD-1004", "ORD-1005").
    """
    if not order_id or not order_id.strip():
        return "Please provide a valid Order ID."

    # Normalize order ID format (e.g. ord1001 -> ORD-1001)
    cleaned_id = order_id.strip().upper()
    if not cleaned_id.startswith("ORD-") and cleaned_id.startswith("ORD"):
        cleaned_id = f"ORD-{cleaned_id[3:]}"

    order = MOCK_ORDERS.get(cleaned_id)
    if not order:
        known_ids = ", ".join(sorted(MOCK_ORDERS.keys()))
        return f"Order '{order_id}' not found. Known test orders available: {known_ids}."

    items_str = ", ".join([f"{it['qty']}x {it['name']} (${it['price']})" for it in order["items"]])
    
    lines = [
        f"Order ID: {order['order_id']}",
        f"Customer: {order['customer']} ({order['email']})",
        f"Status: {order['status']}",
        f"Purchase Date: {order['purchase_date']}",
        f"Delivery Date: {order['delivery_date'] or 'Pending Delivery'}",
        f"Items: {items_str}",
        f"Subtotal: ${order['subtotal']:.2f}",
        f"Shipping Fee: ${order['shipping_fee']:.2f}",
        f"Total Amount: ${order['total']:.2f}",
        f"Carrier: {order['carrier']} | Tracking: {order['tracking_number']}",
        f"Return Eligible: {'Yes' if order['return_eligible'] else 'No'}",
        f"Notes: {order['notes']}"
    ]
    return "\n".join(lines)


# List of all available agent tools
ALL_TOOLS = [document_search, calculator, order_lookup]
TOOLS_BY_NAME = {t.name: t for t in ALL_TOOLS}
