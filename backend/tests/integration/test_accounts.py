"""Real account lifecycle, isolation, logout, cookie and MCP authorization checks."""
import asyncio
from datetime import timedelta
from uuid import UUID,uuid4
import pytest
from fastapi.testclient import TestClient
from mcp import Client
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.models.auth import User,AuthSession
from app.models import Lead
from app.core.config import get_settings
from app.services.auth import COOKIE_NAME,digest,now,passwords
from app.mcp.registration import create_server

PASSWORD="A long private test password 42!"
PAYLOAD={"name":"Owned lead","phone":"9876543210","property_type":"Apartment","preferred_location":"Vijayawada"}

def account(client,name):
    response=client.post("/api/auth/register",json={"name":name,"email":name+"@example.com","password":PASSWORD})
    assert response.status_code==201,response.text
    assert set(response.json()["user"])=={"id","name","email"}
    return response.json()["user"]

def sdk(server,name,args):
    async def run():
        async with Client(server,raise_exceptions=True) as client:
            return await client.call_tool(name,args)
    return asyncio.run(run())


def test_public_mcp_on_rest_service_is_authenticated_and_persistent(integrated_database,tmp_path):
    import httpx2
    from test_restart import servers
    from auth_support import fixture_tokens,network_client
    url=integrated_database[2].attributes["database_url"]
    credentials=fixture_tokens(url)
    with servers(url,tmp_path,"public-mcp") as (rest_url,_):
        with httpx2.Client(base_url=rest_url,timeout=15) as rest_client:
            assert rest_client.get("/health").status_code==200
            assert rest_client.post("/mcp",json={}).status_code==401
            assert rest_client.post("/mcp",json={},headers={"Authorization":"Bearer "+credentials["web_token"]}).status_code==401
            async def verify():
                async with network_client(rest_url+"/mcp",url) as client:
                    assert len((await client.list_tools()).tools)==8
                    result=await client.call_tool("create_lead",PAYLOAD)
                    assert not result.is_error
                    return result.structured_content["data"]
            lead=asyncio.run(verify())
            response=rest_client.get("/api/leads/"+lead["id"],cookies={COOKIE_NAME:credentials["web_token"]})
            assert response.status_code==200 and response.json()==lead

def test_registration_login_logout_and_cookie(rest,integrated_database):
    with TestClient(app) as client:
        assert client.get("/api/leads").status_code==401
        assert client.get("/api/auth/me").status_code==401
        user=account(client,"lifecycle")
        response=client.get("/api/auth/me")
        assert response.json()["user"]==user
        cookie=client.cookies.get(COOKIE_NAME)
        with integrated_database[1]() as db:
            saved=db.get(User,UUID(user["id"]))
            # UUID conversion is performed by the ORM only for typed identifiers.
            assert saved is not None
            assert saved.password_hash.startswith("$argon2id$")
            assert saved.password_hash!=PASSWORD
            assert passwords.verify(PASSWORD,saved.password_hash)
            session=db.get(AuthSession,digest(cookie))
            assert session.user_id==saved.id and session.kind=="web"
        lead=client.post("/api/leads",json=PAYLOAD).json()
        assert client.get("/api/leads/"+lead["id"]).status_code==200
        assert client.post("/api/auth/logout").status_code==204
        assert client.get("/api/auth/me").status_code==401
        client.cookies.set(COOKIE_NAME,cookie)
        assert client.get("/api/leads").status_code==401  # Replayed old cookie is revoked.
        client.cookies.clear()
        wrong=client.post("/api/auth/login",json={"email":user["email"],"password":"Incorrect password 42!"})
        assert wrong.status_code==401 and wrong.json()["error"]["code"]=="invalid_credentials"
        unknown=client.post("/api/auth/login",json={"email":"absent@example.com","password":"Incorrect password 42!"})
        assert unknown.json()==wrong.json()
        good=client.post("/api/auth/login",json={"email":user["email"].upper(),"password":PASSWORD})
        assert good.status_code==200 and good.json()["user"]==user
        assert client.cookies.get(COOKIE_NAME)!=cookie
        assert client.get("/api/leads").json()["items"][0]["id"]==lead["id"]
        assert client.get("/api/leads").headers["cache-control"]=="no-store"
        header=good.headers["set-cookie"].lower()
        assert "httponly" in header and "samesite=lax" in header and "max-age=43200" in header

def test_account_isolation_all_crm_resources(rest):
    with TestClient(app) as first,TestClient(app) as second:
        owner=account(first,"ownerone");account(second,"ownertwo")
        assert second.post("/api/leads",json={**PAYLOAD,"owner_id":owner["id"]}).status_code==422
        lead=first.post("/api/leads",json=PAYLOAD).json()
        visit=first.post("/api/visits",json={"lead_id":lead["id"],"property_name":"Private","property_location":"Guntur","visit_date":"2099-01-01","visit_time":"11:00"}).json()
        follow=first.post("/api/followups",json={"lead_id":lead["id"],"title":"Private call","due_date":"2099-01-01T10:00:00+05:30"}).json()
        for path,record in [("leads",lead),("visits",visit),("followups",follow)]:
            assert second.get("/api/"+path).json()["items"]==[]
            assert second.get("/api/"+path+"/"+record["id"]).status_code==404
            assert second.patch("/api/"+path+"/"+record["id"],json={"notes":"Not mine"}).status_code==404
            assert second.delete("/api/"+path+"/"+record["id"]).status_code==404
        assert second.post("/api/visits",json={"lead_id":lead["id"],"property_name":"Other","property_location":"Guntur","visit_date":"2099-01-01","visit_time":"11:00"}).status_code==404
        assert second.post("/api/followups",json={"lead_id":lead["id"],"title":"Other","due_date":"2099-01-01T10:00:00+05:30"}).status_code==404
        stats=second.get("/api/dashboard/stats").json()
        assert all(value==([] if isinstance(value,list) else 0) for value in stats.values())
        assert first.get("/api/dashboard/stats").json()["total_leads"]==1

def test_duplicate_weak_password_origin_and_login_throttle(rest):
    with TestClient(app) as client:
        data={"name":"Validation","email":"validation@example.com","password":PASSWORD}
        assert client.post("/api/auth/register",json={**data,"password":"short"}).status_code==422
        bad=client.post("/api/auth/register",json=data,headers={"Origin":"https://untrusted.example"})
        assert bad.status_code==403 and PASSWORD not in bad.text
        assert client.post("/api/auth/register",json=data).status_code==201
        assert client.post("/api/auth/register",json={**data,"email":data["email"].upper()}).status_code==409
        assert client.post("/api/leads",json=PAYLOAD,headers={"Origin":"https://untrusted.example"}).status_code==403
        assert client.post("/api/auth/logout",headers={"Origin":"https://untrusted.example"}).status_code==403
        assert client.get("/api/auth/me").status_code==200
        for _ in range(10):
            assert client.post("/api/auth/login",json={"email":data["email"],"password":"Incorrect password 42!"}).status_code==401
        assert client.post("/api/auth/login",json={"email":data["email"],"password":PASSWORD}).status_code==429

def test_expired_session_and_legacy_rows_stay_private(rest,integrated_database):
    with TestClient(app) as client:
        account(client,"expiration")
        token=client.cookies.get(COOKIE_NAME)
        with integrated_database[1]() as db:
            session=db.get(AuthSession,digest(token));session.expires_at=now()-timedelta(seconds=1)
            db.add(Lead(name="Unclaimed legacy",phone="9876543210",property_type="House",preferred_location="Guntur",owner_id=None))
            db.commit()
        assert client.get("/api/leads").status_code==401
        assert client.post("/api/auth/login",json={"email":"expiration@example.com","password":PASSWORD}).status_code==200
        assert client.get("/api/leads").json()["total"]==0

def test_mcp_tokens_scoped_revocable_and_not_web_sessions(rest,integrated_database,monkeypatch):
    factory=sessionmaker(bind=integrated_database[0],expire_on_commit=False)
    server=create_server(factory)
    with TestClient(app) as a,TestClient(app) as b:
        account(a,"mcpa");account(b,"mcpb")
        tokena=a.post("/api/auth/mcp-token").json()["token"]
        tokenb=b.post("/api/auth/mcp-token").json()["token"]
        monkeypatch.setattr(get_settings(),"mcp_token",SecretStr(tokena))
        created=sdk(server,"create_lead",PAYLOAD)
        assert not created.is_error
        lead=created.structured_content["data"]
        assert a.get("/api/leads/"+lead["id"]).status_code==200
        assert b.get("/api/leads/"+lead["id"]).status_code==404
        monkeypatch.setattr(get_settings(),"mcp_token",SecretStr(tokenb))
        assert sdk(server,"list_leads",{}).structured_content["data"]["items"]==[]
        assert sdk(server,"update_lead",{"lead_id":lead["id"],"status":"Lost"}).structured_content["error"]["code"]=="not_found"
        monkeypatch.setattr(get_settings(),"mcp_token",SecretStr(a.cookies.get(COOKIE_NAME)))
        assert sdk(server,"list_leads",{}).is_error  # A browser token is not an MCP token.
        monkeypatch.setattr(get_settings(),"mcp_token",SecretStr(tokena))
        assert a.post("/api/auth/logout").status_code==204
        assert a.get("/api/leads").status_code==401
        assert sdk(server,"list_leads",{}).structured_content["data"]["items"][0]["id"]==lead["id"]
        assert a.post("/api/auth/login",json={"email":"mcpa@example.com","password":PASSWORD}).status_code==200
        assert a.delete("/api/auth/mcp-token").status_code==204
        assert sdk(server,"list_leads",{}).structured_content["error"]["code"]=="authentication_required"
        assert b.delete("/api/auth/mcp-token").status_code==204
        monkeypatch.setattr(get_settings(),"mcp_token",SecretStr(tokenb))
        assert sdk(server,"list_leads",{}).is_error
        expiring=b.post("/api/auth/mcp-token").json()["token"]
        with factory() as db:
            db.get(AuthSession,digest(expiring)).expires_at=now()-timedelta(seconds=1)
            db.commit()
        monkeypatch.setattr(get_settings(),"mcp_token",SecretStr(expiring))
        assert sdk(server,"list_leads",{}).structured_content["error"]["code"]=="authentication_required"

def test_upgrade_preserves_populated_legacy_database(integrated_database):
    from alembic import command
    from sqlalchemy import MetaData,Table,inspect
    from datetime import date,time,datetime,timezone
    engine,_,config=integrated_database
    engine.dispose()
    command.downgrade(config,"0001")
    metadata=MetaData()
    leads=Table("leads",metadata,autoload_with=engine)
    visits=Table("site_visits",metadata,autoload_with=engine)
    followups=Table("followups",metadata,autoload_with=engine)
    def identifier():
        value=uuid4()
        return value.hex if engine.dialect.name=="sqlite" else value
    lead_id,visit_id,follow_id=identifier(),identifier(),identifier()
    with engine.begin() as db:
        db.execute(leads.insert().values(id=lead_id,name="Preserve legacy",phone="9876543210",
            property_type="House",preferred_location="Guntur",status="Interested"))
        db.execute(visits.insert().values(id=visit_id,lead_id=lead_id,property_name="Legacy property",
            property_location="Guntur",visit_date=date(2099,1,1),visit_time=time(11),status="Scheduled"))
        db.execute(followups.insert().values(id=follow_id,lead_id=lead_id,title="Legacy followup",
            due_date=datetime(2099,1,1,4,30,tzinfo=timezone.utc),status="Pending"))
    engine.dispose()
    command.upgrade(config,"head")
    with engine.connect() as db:
        from sqlalchemy import text
        assert db.scalar(text("SELECT count(*) FROM leads WHERE name='Preserve legacy'"))==1
        assert db.scalar(text("SELECT count(*) FROM site_visits"))==1
        assert db.scalar(text("SELECT count(*) FROM followups"))==1
        assert db.scalar(text("SELECT owner_id FROM leads")) is None
    assert inspect(engine).get_foreign_keys("leads")
    from auth_support import seed_account
    import os,subprocess,sys
    from pathlib import Path
    seed_account(integrated_database[1])
    backend=Path(__file__).resolve().parents[2]
    env={**os.environ,"APP_ENV":"test","DATABASE_URL":config.attributes["database_url"]}
    cli=[sys.executable,str(backend/"scripts/assign_legacy.py"),"--email","verification@example.com"]
    preview=subprocess.run(cli,cwd=backend,env=env,capture_output=True,text=True,timeout=20)
    assert preview.returncode==0 and "Read-only preview" in preview.stdout,preview.stderr
    with engine.connect() as db:
        assert db.scalar(text("SELECT owner_id FROM leads")) is None
    applied=subprocess.run(cli+["--apply"],cwd=backend,env=env,capture_output=True,text=True,timeout=20)
    assert applied.returncode==0 and "Ownership assigned" in applied.stdout,applied.stderr
    from app.services.leads import list_leads
    from app.services.visits import list_visits
    from app.services.followups import list_followups
    with integrated_database[1]() as db:
        assert list_leads(db)["total"]==1
        assert list_visits(db)["total"]==1
        assert list_followups(db)["total"]==1
    command.check(config)

def test_http_mcp_requires_account_token_and_rejects_revocation(rest,integrated_database):
    import httpx2
    from mcp.client.streamable_http import streamable_http_client
    from app.mcp.server import create_app
    factory=sessionmaker(bind=integrated_database[0],expire_on_commit=False)
    application=create_app(create_server(factory))
    with TestClient(app) as browser:
        account(browser,"httpmcp")
        token=browser.post("/api/auth/mcp-token").json()["token"]
        web_cookie=browser.cookies.get(COOKIE_NAME)
        async def run():
            async with application.router.lifespan_context(application):
                async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=application),base_url="http://localhost:8002") as http:
                    assert (await http.get("/mcp")).status_code==401
                    assert (await http.get("/mcp",headers={"Authorization":"Bearer "+web_cookie})).status_code==401
                    http.headers["Authorization"]="Bearer "+token
                    async with Client(streamable_http_client("http://localhost:8002/mcp",http_client=http),raise_exceptions=True) as client:
                        assert len((await client.list_tools()).tools)==8
                        result=await client.call_tool("create_lead",PAYLOAD)
                        assert not result.is_error
                        assert browser.get("/api/leads/"+result.structured_content["data"]["id"]).status_code==200
                    assert browser.delete("/api/auth/mcp-token").status_code==204
                    assert (await http.get("/mcp")).status_code==401
        asyncio.run(run())


def test_production_cross_site_auth_cookies_and_origin_validation(rest, monkeypatch):
    vercel_origin = "https://visit-flow-swart.vercel.app"
    settings = get_settings()
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "frontend_url", vercel_origin)
    cross_site_headers = {"Origin": vercel_origin, "Sec-Fetch-Site": "cross-site"}

    with TestClient(app, base_url="https://visitflow-58jf.onrender.com") as client:
        # 1. Registration from trusted Vercel origin with Sec-Fetch-Site: cross-site
        reg = client.post(
            "/api/auth/register",
            json={"name": "Vercel User", "email": "vercel@example.com", "password": PASSWORD},
            headers=cross_site_headers,
        )
        assert reg.status_code == 201, reg.text
        reg_cookie = reg.headers["set-cookie"].lower()
        assert "httponly" in reg_cookie and "secure" in reg_cookie and "samesite=none" in reg_cookie and "path=/" in reg_cookie

        # 2. Session verification using the authentication cookie
        me = client.get("/api/auth/me", headers=cross_site_headers)
        assert me.status_code == 200 and me.json()["user"]["email"] == "vercel@example.com"
        assert client.get("/api/leads", headers=cross_site_headers).status_code == 200

        # 3. Logout and cookie deletion preserve SameSite=None, Secure, HttpOnly
        out = client.post("/api/auth/logout", headers=cross_site_headers)
        assert out.status_code == 204
        out_cookie = out.headers["set-cookie"].lower()
        assert "httponly" in out_cookie and "secure" in out_cookie and "samesite=none" in out_cookie and "path=/" in out_cookie
        assert client.get("/api/auth/me", headers=cross_site_headers).status_code == 401

        # 4. Login from trusted Vercel origin
        login = client.post(
            "/api/auth/login",
            json={"email": "vercel@example.com", "password": PASSWORD},
            headers=cross_site_headers,
        )
        assert login.status_code == 200
        login_cookie = login.headers["set-cookie"].lower()
        assert "httponly" in login_cookie and "secure" in login_cookie and "samesite=none" in login_cookie
        assert client.get("/api/auth/me", headers=cross_site_headers).status_code == 200

        # 5. Rejection of untrusted origins (including prefix-spoofed domains)
        for bad_origin in [
            "https://untrusted.example",
            "https://visit-flow-swart.vercel.app.evil.com",
            "http://visit-flow-swart.vercel.app",
        ]:
            resp = client.post("/api/leads", json=PAYLOAD, headers={"Origin": bad_origin, "Sec-Fetch-Site": "cross-site"})
            assert resp.status_code == 403

        # 6. Rejection of missing/malformed Origin information
        for bad_headers in [
            {"Origin": "", "Sec-Fetch-Site": "cross-site"},
            {"Origin": "null", "Sec-Fetch-Site": "cross-site"},
            {"Origin": "not-a-valid-origin"},
            {"Origin": f"{vercel_origin}/extra-path"},
            {"Sec-Fetch-Site": "cross-site"},
            {"Referer": "https://untrusted.example/page"},
            {"Referer": "not-a-valid-referer"},
        ]:
            resp = client.post("/api/auth/logout", headers=bad_headers)
            assert resp.status_code == 403, f"Expected 403 for {bad_headers}, got {resp.status_code}"
