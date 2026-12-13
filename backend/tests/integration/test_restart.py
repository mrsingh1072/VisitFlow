"""Real loopback HTTP processes restarted against the SAME disposable database."""
import asyncio
from contextlib import contextmanager
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import httpx2
from mcp import Client
from jsonschema import Draft202012Validator
from test_consistency import LEAD, VISIT, FOLLOW
from auth_support import fixture_tokens, network_client

BACKEND=Path(__file__).resolve().parents[2]
EXPECTED={"create_lead","list_leads","update_lead","schedule_visit","list_visits","update_visit","create_followup","list_followups"}

def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        return sock.getsockname()[1]

@contextmanager
def servers(url, folder, run):
    ports=[free_port(),free_port()]
    urls=[f"http://127.0.0.1:{port}" for port in ports]
    env=os.environ.copy()
    env.update(APP_ENV="test",DATABASE_URL=url,MCP_TOKEN=fixture_tokens(url)["mcp_token"])
    processes=[]
    handles=[]
    try:
        for index,module in enumerate(["app.main:app","app.mcp.server:app"]):
            handle=(folder/f"restart-{run}-{index}.log").open("w",encoding="utf-8")
            handles.append(handle)
            process=subprocess.Popen([sys.executable,"-m","uvicorn",module,"--host","127.0.0.1","--port",str(ports[index])],
                cwd=BACKEND,env=env,stdout=handle,stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
            processes.append(process)
            deadline=time.monotonic()+25
            while True:
                if process.poll() is not None:
                    raise RuntimeError("Server exited: "+str(folder/f"restart-{run}-{index}.log"))
                try:
                    with socket.create_connection(("127.0.0.1",ports[index]),timeout=.5):
                        break
                except OSError:
                    if time.monotonic()>deadline: raise RuntimeError("Server startup timeout")
                    time.sleep(.1)
        yield urls
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                if os.name=="nt":
                    subprocess.run(["taskkill","/PID",str(process.pid),"/T","/F"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                else: process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    # The sandbox can deny taskkill; the Popen handle still belongs to this runner.
                    process.kill()
                    process.wait(timeout=5)
        for handle in handles: handle.close()

def test_http_protocol_and_process_restart_persistence(integrated_database,tmp_path):
    url=integrated_database[2].attributes["database_url"]
    async def first(rest_url,mcp_url):
        with httpx2.Client(base_url=rest_url,timeout=15,cookies={"visitflow_session":fixture_tokens(url)["web_token"]}) as rest:
            assert rest.get("/health").status_code==200
            assert rest.get("/docs").status_code==200
            async with network_client(mcp_url+"/mcp",url) as mcp:
                listing=await mcp.list_tools()
                assert {x.name for x in listing.tools}==EXPECTED
                for tool in listing.tools:
                    Draft202012Validator.check_schema(tool.input_schema)
                    Draft202012Validator.check_schema(tool.output_schema)
                async def invoke(name,args):
                    result=await mcp.call_tool(name,args)
                    assert not result.is_error,result
                    return result.structured_content["data"]
                lead=await invoke("create_lead",LEAD)
                assert rest.get("/api/leads/"+lead["id"]).json()==lead
                visit=await invoke("schedule_visit",{**VISIT,"lead_id":lead["id"]})
                follow=await invoke("create_followup",{**FOLLOW,"lead_id":lead["id"]})
                error=await mcp.call_tool("update_lead",{"lead_id":"invalid"})
                assert error.is_error and error.structured_content["error"]["code"]=="validation_error"
                return lead,visit,follow
    with servers(url,tmp_path,1) as (rest_url,mcp_url):
        records=asyncio.run(first(rest_url,mcp_url))
    integrated_database[0].dispose()
    async def second(rest_url,mcp_url):
        with httpx2.Client(base_url=rest_url,timeout=15,cookies={"visitflow_session":fixture_tokens(url)["web_token"]}) as rest:
            async with network_client(mcp_url+"/mcp",url) as mcp:
                for route,tool,record in zip(["leads","visits","followups"],["list_leads","list_visits","list_followups"],records):
                    assert rest.get("/api/"+route+"/"+record["id"]).json()==record
                    result=await mcp.call_tool(tool,{})
                    assert not result.is_error
                    assert result.structured_content["data"]["items"]==[record]
                assert rest.get("/api/dashboard/stats").json()["total_leads"]==1
    with servers(url,tmp_path,2) as (rest_url,mcp_url):
        asyncio.run(second(rest_url,mcp_url))
