import pytest
from app.services.tools import document_search, calculator, order_lookup, ALL_TOOLS
from app.services.ingestion import process_and_store_document, delete_ingested_document


def test_tools_registration():
    tool_names = [t.name for t in ALL_TOOLS]
    assert "document_search" in tool_names
    assert "calculator" in tool_names
    assert "order_lookup" in tool_names


def test_calculator_basic_arithmetic():
    assert "10 + 20 = 30" in calculator.invoke({"expression": "10 + 20"})
    assert "194.99" in calculator.invoke({"expression": "199.99 - 5.00"})
    assert "150 * 0.85 = 127.5" in calculator.invoke({"expression": "150 * 0.85"})
    assert "100 / 4 = 25" in calculator.invoke({"expression": "100 / 4"})


def test_calculator_functions_and_currency_symbols():
    res = calculator.invoke({"expression": "$199.99 - $5.00"})
    assert "194.99" in res

    res_round = calculator.invoke({"expression": "round(149.50 * 0.18, 2)"})
    assert "26.91" in res_round


def test_calculator_invalid_expression():
    res = calculator.invoke({"expression": "import os; os.system('echo hi')"})
    assert "Calculation error" in res

    empty_res = calculator.invoke({"expression": ""})
    assert "Please provide a valid math expression" in empty_res


def test_order_lookup_valid_orders():
    res1001 = order_lookup.invoke({"order_id": "ORD-1001"})
    assert "ORD-1001" in res1001
    assert "John Doe" in res1001
    assert "Wireless Noise-Canceling Headphones" in res1001
    assert "Return Eligible: Yes" in res1001

    res1002 = order_lookup.invoke({"order_id": "ord1002"})
    assert "ORD-1002" in res1002
    assert "Sarah Connor" in res1002
    assert "In Transit" in res1002


def test_order_lookup_unknown_and_empty():
    res_unknown = order_lookup.invoke({"order_id": "ORD-9999"})
    assert "not found" in res_unknown
    assert "ORD-1001" in res_unknown

    res_empty = order_lookup.invoke({"order_id": ""})
    assert "Please provide a valid Order ID" in res_empty


def test_document_search_tool():
    doc_content = b"# Return Policy\n\nReturns are processed within 7 business days."
    process_and_store_document("test_search_tool.md", doc_content)

    try:
        res = document_search.invoke({"query": "return processing time"})
        assert "Return Policy" in res or "Source" in res

        empty_res = document_search.invoke({"query": ""})
        assert "non-empty search query" in empty_res
    finally:
        delete_ingested_document("test_search_tool.md")
