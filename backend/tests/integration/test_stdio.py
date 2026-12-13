"""Official SDK clients test the exact Desktop command against disposable databases."""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import UUID
import httpx2
import pytest
from jsonschema import Draft202012Validator
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from sqlalchemy import select
from app.models import Lead,SiteVisit,FollowUp
from app.mcp.registration import create_server
from test_restart import servers, EXPECTED
from auth_support import fixture_tokens, network_client

BACKEND=Path(__file__).resolve().parents[2]
CONFIG=BACKEND.parent/"docs/claude_desktop_config.example.json"
LEAD=dict(name="Rahul Sharma",phone="9876543210",property_type="Apartment",
    preferred_location="Vijayawada",bedrooms=2,budget="5000000.00",status="Interested")

def params(database_url,cwd):
    entry=json.loads(CONFIG.read_text(encoding="utf-8"))["mcpServers"]["VisitFlow"]
    assert Path(entry["command"]).resolve()==Path(sys.executable).resolve()
    assert entry["args"]==["-u","-m","app.mcp.stdio"]
    assert set(entry["env"])=={"PYTHONPATH"}
    env={**entry["env"],"APP_ENV":"test","DATABASE_URL":database_url,"MCP_TOKEN":fixture_tokens(database_url)["mcp_token"]}
    return StdioServerParameters(command=entry["command"],args=entry["args"],env=env,cwd=cwd)

def value(result):
    assert not result.is_error,result
    assert json.loads(result.content[0].text)==result.structured_content
    assert result.structured_content["success"] and result.structured_content["error"] is None
    return result.structured_content["data"]

def test_stdio_http_same_registration_and_real_workflows(integrated_database,tmp_path):
    url=integrated_database[2].attributes["database_url"]
    async def run(rest_url,http_url):
        with httpx2.Client(base_url=rest_url,timeout=15,cookies={"visitflow_session":fixture_tokens(url)["web_token"]}) as rest:
            async with Client(params(url,tmp_path),raise_exceptions=True,read_timeout_seconds=15) as stdio:
                listing=await stdio.list_tools()
                assert len(listing.tools)==8 and {x.name for x in listing.tools}==EXPECTED
                async with network_client(http_url+"/mcp",url) as http:
                    http_listing=await http.list_tools()
                    assert [x.model_dump(mode="json") for x in listing.tools]==[x.model_dump(mode="json") for x in http_listing.tools]
                async with Client(create_server(integrated_database[1]),raise_exceptions=True) as memory:
                    assert [x.model_dump(mode="json") for x in (await memory.list_tools()).tools]==[x.model_dump(mode="json") for x in listing.tools]
                by_name={x.name:x for x in listing.tools}
                for tool in listing.tools:
                    assert tool.description and tool.input_schema["additionalProperties"] is False
                    Draft202012Validator.check_schema(tool.input_schema)
                    Draft202012Validator.check_schema(tool.output_schema)
                assert set(by_name["create_lead"].input_schema["required"])=={"name","phone","property_type","preferred_location"}
                assert by_name["update_lead"].input_schema["required"]==["lead_id"]
                assert "status" not in by_name["schedule_visit"].input_schema["properties"]
                assert "status" not in by_name["create_followup"].input_schema["properties"]
                async def invoke(name,args):
                    return value(await stdio.call_tool(name,args))
                # A/B: exact persisted values visible through REST and stdio.
                lead=await invoke("create_lead",LEAD)
                UUID(lead["id"])
                assert all(lead[k]==v for k,v in LEAD.items())
                assert rest.get("/api/leads/"+lead["id"]).json()==lead
                other_response=rest.post("/api/leads",json={**LEAD,"name":"REST stdio parity"})
                assert other_response.status_code==201
                assert (await invoke("list_leads",{"search":"REST stdio parity"}))["items"]==[other_response.json()]
                # B/C: real filtered reads and updates.
                assert (await invoke("list_leads",{"status":"Interested","preferred_location":"Vijayawada"}))["total"]==2
                changed=await invoke("update_lead",{"lead_id":lead["id"],"status":"Contacted"})
                assert rest.get("/api/leads/"+lead["id"]).json()==changed
                patched=rest.patch("/api/leads/"+lead["id"],json={"notes":"REST to stdio"})
                assert patched.status_code==200
                assert (await invoke("list_leads",{"search":"Rahul Sharma"}))["items"]==[patched.json()]
                # D/F: dates are explicitly IST wall clock, list_visits has no upcoming-range filter.
                visit=await invoke("schedule_visit",dict(lead_id=lead["id"],property_name="2BHK verification",
                    property_location="Vijayawada",visit_date="2099-01-12",visit_time="11:00"))
                assert rest.get("/api/visits/"+visit["id"]).json()==visit
                assert (await invoke("list_visits",{"lead_id":lead["id"],"status":"Scheduled"}))["items"]==[visit]
                moved=await invoke("update_visit",{"visit_id":visit["id"],"visit_time":"11:30"})
                assert moved["status"]=="Rescheduled" and moved["visit_time"]=="11:30:00"
                assert rest.get("/api/visits/"+visit["id"]).json()==moved
                # E: a supplied exact IST due time, no invented interpretation of "tomorrow".
                follow=await invoke("create_followup",dict(lead_id=lead["id"],title="Call about property options",
                    due_date="2099-01-13T10:00:00+05:30"))
                assert follow["due_date"]=="2099-01-13T04:30:00Z"
                assert rest.get("/api/followups/"+follow["id"]).json()==follow
                assert (await invoke("list_followups",{"lead_id":lead["id"]}))["items"]==[follow]
                for tool,args in [
                    ("create_lead",{}),("update_lead",{"lead_id":"invalid"}),
                    ("create_followup",{"lead_id":lead["id"],"title":"Invalid naive","due_date":"2099-01-13T10:00:00"}),
                    ("schedule_visit",{"lead_id":lead["id"],"property_name":"Invalid","property_location":"A","visit_date":"2099-02-30","visit_time":"11:00"}),
                ]:
                    result=await stdio.call_tool(tool,args)
                    assert result.is_error and result.structured_content["error"]["code"]=="validation_error"
                # Failed calls leave the session usable and do not insert invalid records.
                assert (await invoke("list_visits",{}))["total"]==1
                assert (await invoke("list_followups",{}))["total"]==1
                return patched.json(),moved,follow
    with servers(url,tmp_path,"stdio") as (rest_url,http_url):
        records=asyncio.run(run(rest_url,http_url))
    # First stdio child and both HTTP processes have exited; start a new stdio child.
    integrated_database[0].dispose()
    async def reconnect():
        async with Client(params(url,tmp_path),raise_exceptions=True) as client:
            for tool,record in zip(["list_leads","list_visits","list_followups"],records):
                items=value(await client.call_tool(tool,{}))["items"]
                assert record in items
    asyncio.run(reconnect())
    with integrated_database[1]() as session:
        lead,visit,follow=records
        assert session.get(Lead,UUID(lead["id"])).status=="Contacted"
        assert session.get(SiteVisit,UUID(visit["id"])).visit_time.isoformat()=="11:30:00"
        assert session.get(FollowUp,UUID(follow["id"])).due_date==datetime(2099,1,13,4,30,tzinfo=timezone.utc)

def test_stdio_eof_clean_exit_and_no_stdout_banner(tmp_path):
    entry=json.loads(CONFIG.read_text(encoding="utf-8"))["mcpServers"]["VisitFlow"]
    env={**os.environ,**entry["env"],"APP_ENV":"test","DATABASE_URL":"sqlite:///:memory:"}
    result=subprocess.run([entry["command"],*entry["args"]],cwd=tmp_path,env=env,
        input="",text=True,capture_output=True,timeout=15)
    assert result.returncode==0,result.stderr
    assert result.stdout==""

def test_stdio_invalid_startup_configuration_is_sanitized(tmp_path):
    entry=json.loads(CONFIG.read_text(encoding="utf-8"))["mcpServers"]["VisitFlow"]
    env={**os.environ,**entry["env"],"APP_ENV":"production","DATABASE_URL":"sqlite:///private-config-marker.db"}
    result=subprocess.run([entry["command"],*entry["args"]],cwd=tmp_path,env=env,
        input="",text=True,capture_output=True,timeout=15)
    assert result.returncode!=0 and result.stdout==""
    assert "Check private configuration" in result.stderr
    assert "private-config-marker" not in result.stderr and "Traceback" not in result.stderr

@pytest.mark.parametrize("fail",[False,True])
def test_stdio_engine_disposed_on_exit_or_transport_failure(monkeypatch,fail):
    from app.mcp import stdio
    from app.database import session as database
    from app.mcp import registration
    import mcp.server.stdio as transport
    disposed=[]
    class FakeServer:
        def create_initialization_options(self): return "options"
        async def run(self,*args):
            assert args==("read","write","options")
            if fail: raise RuntimeError("transport failure")
    @asynccontextmanager
    async def streams():
        yield "read","write"
    monkeypatch.setattr(registration,"create_server",FakeServer)
    monkeypatch.setattr(transport,"stdio_server",streams)
    monkeypatch.setattr(database.engine,"dispose",lambda:disposed.append(True))
    if fail:
        with pytest.raises(RuntimeError): asyncio.run(stdio.serve())
    else: asyncio.run(stdio.serve())
    assert disposed==[True]

def test_read_only_discovery_cli_and_database_probe(database,tmp_path):
    env={**os.environ,"APP_ENV":"test","DATABASE_URL":database[2].attributes["database_url"],"MCP_TOKEN":database[1].kw["info"]["mcp_token"]}
    result=subprocess.run([sys.executable,str(BACKEND/"scripts/inspect_mcp.py"),
        "--transport","stdio","--json","--check-db"],cwd=tmp_path,env=env,
        text=True,capture_output=True,timeout=20)
    assert result.returncode==0,result.stderr
    assert {x["name"] for x in json.loads(result.stdout)}==EXPECTED
    assert "Database read check passed" in result.stderr
    with database[1]() as session:
        assert session.scalar(select(Lead.id)) is None
