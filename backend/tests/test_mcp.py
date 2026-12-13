import asyncio
from contextlib import contextmanager
from datetime import datetime
import json
from uuid import UUID, uuid4

import httpx2
import pytest
from jsonschema import Draft202012Validator
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from app.core.config import Settings
from app.mcp.server import TOOL_SPECS, create_app, create_server
from app.models import FollowUp, Lead, SiteVisit

EXPECTED = {"create_lead", "list_leads", "update_lead", "schedule_visit",
            "list_visits", "update_visit", "create_followup", "list_followups"}
LEAD = {"name": "MCP Test Lead", "phone": "+919876543210",
        "property_type": "Apartment", "preferred_location": "Vijayawada"}

@pytest.fixture
def server(database):
    return create_server(database[1])

def call(server, name, arguments):
    async def run():
        async with Client(server, raise_exceptions=True) as connection:
            return await connection.call_tool(name, arguments)
    return asyncio.run(run())

def success(result):
    assert not result.is_error, result
    body = result.structured_content
    assert body["success"] is True and body["error"] is None
    assert json.loads(result.content[0].text) == body
    return body["data"]

def failure(result, code):
    assert result.is_error
    body = result.structured_content
    assert body["success"] is False and body["data"] is None
    assert body["error"]["code"] == code, body
    assert json.loads(result.content[0].text) == body
    return body["error"]

def test_server_initialization_tool_discovery_and_schemas(server):
    async def run():
        async with Client(server, raise_exceptions=True) as connection:
            listing = await connection.list_tools()
            assert {tool.name for tool in listing.tools} == EXPECTED
            assert len(listing.tools) == 8 and listing.next_cursor is None
            for tool in listing.tools:
                assert tool.description
                assert tool.input_schema["additionalProperties"] is False
                Draft202012Validator.check_schema(tool.input_schema)
                Draft202012Validator.check_schema(tool.output_schema)
                assert tool.annotations.read_only_hint == tool.name.startswith("list_")
            by_name = {tool.name: tool for tool in listing.tools}
            assert set(by_name["create_lead"].input_schema["required"]) == {"name", "phone", "property_type", "preferred_location"}
            assert by_name["update_lead"].input_schema["required"] == ["lead_id"]
            assert "lead_id" not in by_name["update_visit"].input_schema["properties"]
            assert "status" not in by_name["schedule_visit"].input_schema["properties"]
            assert "status" not in by_name["create_followup"].input_schema["properties"]
            assert set(by_name["list_leads"].input_schema["properties"]) == {"search", "status", "preferred_location", "limit", "offset"}
    asyncio.run(run())

def test_all_tools_shared_rest_database_and_persistence(server, client, make_lead, database):
    rest_lead = make_lead(name="REST-created enquiry")
    async def run():
        async with Client(server, raise_exceptions=True) as connection:
            rest_visible = success(await connection.call_tool("list_leads", {"search": "REST-created"}))
            assert rest_visible["items"][0]["id"] == rest_lead["id"]
            lead = success(await connection.call_tool("create_lead", {**LEAD, "budget": "5000000.00", "notes": "Preserve this"}))
            UUID(lead["id"])
            assert client.get("/api/leads/" + lead["id"]).json()["budget"] == "5000000.00"
            changed = success(await connection.call_tool("update_lead", {"lead_id": lead["id"], "status": "Interested", "email": "updated@example.com"}))
            assert changed["status"] == "Interested" and changed["notes"] == "Preserve this"
            cleared = success(await connection.call_tool("update_lead", {"lead_id": lead["id"], "notes": None}))
            assert cleared["notes"] is None and cleared["email"] == "updated@example.com"
            visit = success(await connection.call_tool("schedule_visit", {"lead_id": lead["id"], "property_name": "River View",
                "property_location": "Vijayawada", "visit_date": "2027-01-15", "visit_time": "11:00"}))
            assert visit["status"] == "Scheduled"
            assert client.get("/api/visits/" + visit["id"]).json()["lead_id"] == lead["id"]
            changed_visit = success(await connection.call_tool("update_visit", {"visit_id": visit["id"], "visit_date": "2027-01-16", "visit_time": "14:30"}))
            assert changed_visit["status"] == "Rescheduled" and changed_visit["visit_time"] == "14:30:00"
            listed = success(await connection.call_tool("list_visits", {"lead_id": lead["id"], "status": "Rescheduled", "visit_date": "2027-01-16"}))
            assert listed["total"] == 1 and listed["items"][0]["id"] == visit["id"]
            success(await connection.call_tool("update_visit", {"visit_id": visit["id"], "status": "Completed"}))
            assert client.get("/api/visits/" + visit["id"]).json()["status"] == "Completed"
            followup = success(await connection.call_tool("create_followup", {"lead_id": lead["id"], "title": "Discuss options", "due_date": "2027-01-17T10:00:00+05:30"}))
            assert followup["status"] == "Pending" and followup["due_date"] == "2027-01-17T04:30:00Z"
            assert client.get("/api/followups/" + followup["id"]).json()["title"] == "Discuss options"
            listed_followups = success(await connection.call_tool("list_followups", {"lead_id": lead["id"], "status": "Pending"}))
            assert listed_followups["items"][0]["id"] == followup["id"]
            assert client.get("/api/dashboard/stats").json()["total_leads"] == 2
            return lead, visit, followup
    lead, visit, followup = asyncio.run(run())
    engine, factory, _ = database
    engine.dispose()
    with factory() as session:
        assert session.get(Lead, UUID(lead["id"])).status == "Interested"
        assert session.get(SiteVisit, UUID(visit["id"])).status == "Completed"
        assert session.get(FollowUp, UUID(followup["id"])).due_date.tzinfo is not None
    # A fresh protocol session reads the same committed data after reconnection.
    assert success(call(server, "list_leads", {"status": "Interested"}))["items"][0]["id"] == lead["id"]

def test_rest_updates_visible_through_mcp(server, client, make_visit, make_followup):
    visit = make_visit()
    followup = make_followup(lead_id=visit["lead_id"])
    client.patch("/api/visits/" + visit["id"], json={"status": "Cancelled"})
    client.patch("/api/followups/" + followup["id"], json={"status": "Completed"})
    assert success(call(server, "list_visits", {"status": "Cancelled"}))["items"][0]["id"] == visit["id"]
    assert success(call(server, "list_followups", {"status": "Completed"}))["items"][0]["id"] == followup["id"]

@pytest.mark.parametrize("name,arguments", [
    ("create_lead", {}), ("create_lead", {**LEAD, "phone": "bad"}),
    ("create_lead", {**LEAD, "email": "invalid"}), ("create_lead", {**LEAD, "budget": -1}),
    ("create_lead", {**LEAD, "bedrooms": 2.5}), ("create_lead", {**LEAD, "status": "Unknown"}),
    ("create_lead", {**LEAD, "unknown_field": "private-marker"}),
    ("update_lead", {"lead_id": "invalid"}),
    ("update_visit", {"visit_id": "invalid"}),
    ("schedule_visit", {"lead_id": "invalid", "property_name": "A", "property_location": "B", "visit_date": "2027-01-15", "visit_time": "10:00"}),
    ("list_visits", {"lead_id": "invalid"}), ("list_followups", {"lead_id": "invalid"}),
    ("list_visits", {"visit_date": "2027-02-30"}),
    ("list_leads", {"status": "Unknown"}), ("list_visits", {"status": "Unknown"}),
    ("list_followups", {"status": "Unknown"}),
    ("list_leads", {"limit": 0}), ("list_leads", {"limit": 101}),
    ("list_leads", {"offset": -1}), ("list_leads", {"offset": 1000001}),
    ("list_leads", {"limit": True}), ("list_leads", {"offset": 1.5}),
    ("list_visits", {"limit": "2"}), ("list_followups", {"limit": 0}),
])
def test_protocol_input_validation(server, database, name, arguments):
    error = failure(call(server, name, arguments), "validation_error")
    assert error["details"]
    assert "private-marker" not in json.dumps(error)
    with database[1]() as session:
        assert session.scalar(select(func.count()).select_from(Lead)) == 0

@pytest.mark.parametrize("name,id_field,other", [
    ("update_lead", "lead_id", {"name": "Missing"}),
    ("update_visit", "visit_id", {"notes": "Missing"}),
    ("schedule_visit", "lead_id", {"property_name": "A", "property_location": "B", "visit_date": "2027-01-15", "visit_time": "10:00"}),
    ("create_followup", "lead_id", {"title": "Call", "due_date": "2027-01-15T10:00:00Z"}),
])
def test_missing_parent_or_record_ids(server, name, id_field, other):
    failure(call(server, name, {id_field: str(uuid4()), **other}), "not_found")

def test_invalid_updates_and_dates_do_not_mutate(server, client, make_lead, make_visit):
    lead = make_lead(notes="Keep")
    visit = make_visit(lead_id=lead["id"])
    for arguments in [{"name": None}, {"status": None}, {"budget": 0}]:
        failure(call(server, "update_lead", {"lead_id": lead["id"], **arguments}), "validation_error")
    failure(call(server, "update_lead", {"lead_id": lead["id"]}), "empty_update")
    for arguments in [{"visit_date": None}, {"status": "Unknown"}, {"property_name": None}]:
        failure(call(server, "update_visit", {"visit_id": visit["id"], **arguments}), "validation_error")
    failure(call(server, "update_visit", {"visit_id": visit["id"]}), "empty_update")
    for arguments in [{"visit_date": "2027-02-30"}, {"visit_time": "25:00"}, {"visit_time": "10:00+05:30"}, {"status": "Completed"}]:
        payload = {"lead_id": lead["id"], "property_name": "A", "property_location": "B", "visit_date": "2027-01-15", "visit_time": "10:00", **arguments}
        failure(call(server, "schedule_visit", payload), "validation_error")
    for due_date in ["2027-01-15T10:00:00", "123", "2027-02-30T10:00:00Z"]:
        failure(call(server, "create_followup", {"lead_id": lead["id"], "title": "Call", "due_date": due_date}), "validation_error")
    assert client.get("/api/leads/" + lead["id"]).json() == lead
    assert client.get("/api/visits").json()["total"] == 1

def test_arbitrary_offsets_and_filters_use_shared_queries(server, client, make_lead, make_visit, make_followup):
    leads = []
    visits = []
    followups = []
    for index in range(5):
        lead = make_lead(name=f"Customer {index}", status="Interested", preferred_location="Guntur")
        leads.append(lead)
        visits.append(make_visit(lead_id=lead["id"], visit_date=f"2027-01-{10+index}"))
        followups.append(make_followup(lead_id=lead["id"], due_date=f"2027-01-{10+index}T10:00:00+05:30"))
    for name, expected in [("list_leads", list(reversed(leads))), ("list_visits", visits), ("list_followups", followups)]:
        data = success(call(server, name, {"limit": 2, "offset": 1}))
        assert data["total"] == 5 and data["offset"] == 1 and data["limit"] == 2 and data["has_more"]
        assert [item["id"] for item in data["items"]] == [item["id"] for item in expected[1:3]]
        tail = success(call(server, name, {"limit": 2, "offset": 4}))
        assert len(tail["items"]) == 1 and not tail["has_more"]
        empty = success(call(server, name, {"offset": 5}))
        assert empty["items"] == [] and not empty["has_more"]
    filtered = success(call(server, "list_leads", {"status": "Interested", "preferred_location": "gunt", "search": "Customer 2"}))
    assert filtered["total"] == 1 and filtered["items"][0]["id"] == leads[2]["id"]
    assert success(call(server, "list_leads", {"search": "' OR 1=1 --"}))["total"] == 0
    assert success(call(server, "list_visits", {"lead_id": leads[0]["id"]}))["total"] == 1
    assert success(call(server, "list_followups", {"lead_id": leads[0]["id"]}))["total"] == 1

@pytest.mark.parametrize("exception,code", [
    (OperationalError("SECRET SQL", {}, Exception("private-marker")), "database_unavailable"),
    (IntegrityError("SECRET SQL", {}, Exception("private-marker")), "database_conflict"),
    (SQLAlchemyError("private-marker"), "database_error"),
    (RuntimeError("private-marker"), "internal_error"),
])
def test_database_failures_are_real_tool_errors_and_sanitized(exception, code, caplog):
    def failing_factory():
        raise exception
    result = call(create_server(failing_factory), "list_leads", {})
    failure(result, code)
    assert "private-marker" not in result.content[0].text
    assert "SECRET SQL" not in result.content[0].text and "Traceback" not in result.content[0].text
    assert "private-marker" not in caplog.text

def test_session_closed_and_failed_commit_rolled_back(database):
    _, factory, _ = database
    counts = {"opened": 0, "closed": 0}
    @contextmanager
    def failing_commit_factory():
        counts["opened"] += 1
        with factory() as session:
            def fail_commit():
                raise OperationalError("SECRET SQL", {}, Exception("private-marker"))
            session.commit = fail_commit
            try:
                yield session
            finally:
                counts["closed"] += 1
    failure(call(create_server(failing_commit_factory), "create_lead", LEAD), "database_unavailable")
    assert counts == {"opened": 1, "closed": 1}
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(Lead)) == 0

def test_unknown_tool_is_not_fake_success(server):
    failure(call(server, "nonexistent_tool", {}), "unknown_tool")

def test_streamable_http_protocol_endpoint(server, client, database):
    async def run():
        application = create_app(server)
        async with application.router.lifespan_context(application):
            async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=application),
                                          base_url="http://localhost:8002", headers={"Authorization": "Bearer " + database[1].kw["info"]["mcp_token"]}) as http:
                transport = streamable_http_client("http://localhost:8002/mcp", http_client=http)
                async with Client(transport, raise_exceptions=True, read_timeout_seconds=10) as connection:
                    assert {tool.name for tool in (await connection.list_tools()).tools} == EXPECTED
                    lead = success(await connection.call_tool("create_lead", LEAD))
                    assert client.get("/api/leads/" + lead["id"]).json()["name"] == LEAD["name"]
                    failure(await connection.call_tool("update_visit", {"visit_id": "bad"}), "validation_error")
    asyncio.run(run())

@pytest.mark.parametrize("headers,expected", [
    ({"host": "untrusted.example"}, 421),
    ({"origin": "https://untrusted.example"}, 403),
])
def test_http_transport_rejects_untrusted_host_and_origin(server, headers, expected, database):
    async def run():
        application = create_app(server)
        async with application.router.lifespan_context(application):
            async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=application), base_url="http://localhost:8002", headers={"Authorization": "Bearer " + database[1].kw["info"]["mcp_token"]}) as http:
                response = await http.post("/mcp", headers={**headers, "Accept": "application/json, text/event-stream"},
                    json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
                assert response.status_code == expected
    asyncio.run(run())

def test_transport_configuration_rejects_global_wildcards():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        Settings(_env_file=None, mcp_allowed_hosts=["*"])
    with pytest.raises(ValidationError):
        Settings(_env_file=None, mcp_allowed_origins=["*"])
