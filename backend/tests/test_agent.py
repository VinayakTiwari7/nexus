import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.agent import NexusAgentService, ask_agent, create_nexus_agent_graph
from app.services.ingestion import process_and_store_document, delete_ingested_document

client = TestClient(app)


def test_agent_empty_query():
    service = NexusAgentService()
    res = service.run("")
    assert "Please provide a valid question" in res.answer
    assert len(res.tool_calls_executed) == 0


def test_agent_conversational_greeting_no_tools():
    service = NexusAgentService()
    res = service.run("Hello there, who are you?")
    assert "Nexus" in res.answer
    assert len(res.tool_calls_executed) == 0


def test_agent_order_lookup_routing():
    service = NexusAgentService()
    res = service.run("Where is my order ORD-1002?")
    assert res.steps_count >= 1
    assert any(t.tool_name == "order_lookup" for t in res.tool_calls_executed)
    assert "ORD-1002" in res.answer or "Sarah Connor" in res.answer or "In Transit" in res.answer


def test_agent_calculator_routing():
    service = NexusAgentService()
    res = service.run("Calculate 250 * 0.15 for me")
    assert any(t.tool_name == "calculator" for t in res.tool_calls_executed)
    assert "37.5" in res.answer


def test_agent_document_search_routing():
    doc_content = b"# Store Hours\n\nSupport is available from 9am to 6pm Monday through Friday."
    process_and_store_document("test_hours.md", doc_content)

    try:
        service = NexusAgentService()
        res = service.run("What are the customer support policy hours?")
        assert any(t.tool_name == "document_search" for t in res.tool_calls_executed)
        assert len(res.answer) > 0
    finally:
        delete_ingested_document("test_hours.md")


def test_agent_chained_order_and_calculation():
    service = NexusAgentService()
    res = service.run("What is the refund for ORD-1001 if we deduct a 5 dollar shipping fee?")
    tool_names = [t.tool_name for t in res.tool_calls_executed]
    assert "order_lookup" in tool_names
    assert "calculator" in tool_names
    assert "194.99" in res.answer or "199.99" in res.answer


def test_api_list_agent_tools():
    res = client.get("/api/agent/tools")
    assert res.status_code == 200
    data = res.json()
    assert data["total_tools"] == 3
    tool_names = [t["name"] for t in data["tools"]]
    assert "document_search" in tool_names
    assert "calculator" in tool_names
    assert "order_lookup" in tool_names


def test_api_agent_chat():
    res = client.post("/api/agent/chat", json={"query": "Track my order ORD-1001"})
    assert res.status_code == 200
    data = res.json()
    assert data["query"] == "Track my order ORD-1001"
    assert "answer" in data
    assert "tool_calls_executed" in data
    assert len(data["tool_calls_executed"]) >= 1
    assert data["tool_calls_executed"][0]["tool_name"] == "order_lookup"
