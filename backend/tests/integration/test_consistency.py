"""Real REST / official MCP SDK / SQL consistency on both migrated engines."""
import asyncio
from collections import Counter
from datetime import date, datetime, time, timezone
import json
from uuid import UUID, uuid4
import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from mcp import Client
from sqlalchemy import delete, inspect, select
from sqlalchemy.exc import IntegrityError
from app.database.base import Base
from app.models import FollowUp, Lead, SiteVisit
from app.services.common import commit_record

LEAD = dict(name="Integration Priya", phone="+919876543210", email="integration@example.com",
    budget="5000000.25", property_type="Apartment", preferred_location="Vijayawada",
    bedrooms=3, source="Integration", status="New", notes="All fields")
VISIT = dict(property_name="River View",property_location="Guntur",visit_date="2099-01-01",visit_time="00:05:30",notes="IST")
FOLLOW = dict(title="Midnight IST",due_date="2027-01-01T00:05:30+05:30",notes="Keep seconds")

def call(server, name, args):
    async def run():
        async with Client(server, raise_exceptions=True) as client:
            return await client.call_tool(name, args)
    result=asyncio.run(run())
    body=result.structured_content
    assert json.loads(result.content[0].text)==body
    assert result.is_error == (not body["success"])
    return body

def ok(server,name,args):
    body=call(server,name,args)
    assert body["success"],body
    return body["data"]

def create(rest,path,body):
    response=rest.post("/api/"+path,json=body)
    assert response.status_code==201,response.text
    return response.json()

def test_workflows_a_to_f(rest,protocol,integrated_database):
    lead=ok(protocol,"create_lead",LEAD)
    UUID(lead["id"])
    assert rest.get("/api/leads/"+lead["id"]).json()==lead
    assert rest.get("/api/leads",params={"search":LEAD["name"]}).json()["items"]==[lead]
    assert all(lead[k]==v for k,v in LEAD.items())
    other=create(rest,"leads",{**LEAD,"name":"REST parity","notes":None})
    assert ok(protocol,"list_leads",{"search":"REST parity"})["items"]==[other]
    changed=ok(protocol,"update_lead",{"lead_id":lead["id"],"status":"Interested","budget":"6500000.75"})
    assert rest.get("/api/leads/"+lead["id"]).json()==changed
    assert changed["email"]==LEAD["email"] and changed["notes"]==LEAD["notes"]
    patched=rest.patch("/api/leads/"+lead["id"],json={"notes":None,"bedrooms":4,"source":"REST"})
    assert patched.status_code==200
    assert ok(protocol,"list_leads",{"status":"Interested"})["items"]==[patched.json()]
    visit=ok(protocol,"schedule_visit",{**VISIT,"lead_id":lead["id"]})
    assert rest.get("/api/visits/"+visit["id"]).json()==visit
    assert (visit["visit_date"],visit["visit_time"])==("2099-01-01","00:05:30")
    moved=rest.patch("/api/visits/"+visit["id"],json={"visit_date":"2099-01-02","visit_time":"23:55:15"})
    assert moved.status_code==200 and moved.json()["status"]=="Rescheduled"
    assert ok(protocol,"list_visits",{"lead_id":lead["id"]})["items"]==[moved.json()]
    completed=ok(protocol,"update_visit",{"visit_id":visit["id"],"status":"Completed"})
    assert rest.get("/api/visits/"+visit["id"]).json()==completed
    follow=ok(protocol,"create_followup",{**FOLLOW,"lead_id":lead["id"]})
    assert follow["due_date"]=="2026-12-31T18:35:30Z"
    assert rest.get("/api/followups/"+follow["id"]).json()==follow
    finished=rest.patch("/api/followups/"+follow["id"],json={"status":"Completed"})
    assert finished.status_code==200
    assert ok(protocol,"list_followups",{"lead_id":lead["id"]})["items"]==[finished.json()]
    with integrated_database[1]() as session:
        assert session.get(FollowUp,UUID(follow["id"])).due_date==datetime(2026,12,31,18,35,30,tzinfo=timezone.utc)
        parent=session.get(Lead,UUID(lead["id"]))
        assert [str(x.id) for x in parent.visits]==[visit["id"]]
        assert [str(x.id) for x in parent.followups]==[follow["id"]]

def test_dashboard_all_twelve_counts_from_raw_rows(rest,protocol,integrated_database):
    ids=[]
    for index,status in enumerate(["New","Contacted","Interested","Converted","Lost"]):
        payload={**LEAD,"name":"Counts "+status,"status":status}
        ids.append((ok(protocol,"create_lead",payload) if index%2 else create(rest,"leads",payload))["id"])
    for index,status in enumerate(["Scheduled","Rescheduled","Completed","Cancelled"]):
        payload={**VISIT,"lead_id":ids[index],"property_name":status}
        if index%2:
            visit=ok(protocol,"schedule_visit",payload)
            ok(protocol,"update_visit",{"visit_id":visit["id"],"status":status})
        else:
            create(rest,"visits",{**payload,"status":status})
    for index,status in enumerate(["Pending","Completed","Cancelled"]):
        payload={**FOLLOW,"lead_id":ids[index],"title":status}
        if index==0: ok(protocol,"create_followup",payload)
        else: create(rest,"followups",{**payload,"status":status})
    with integrated_database[1]() as session:
        leads=session.scalars(select(Lead)).all()
        visits=session.scalars(select(SiteVisit)).all()
        follows=session.scalars(select(FollowUp)).all()
        lc,vc,fc=Counter(x.status for x in leads),Counter(x.status for x in visits),Counter(x.status for x in follows)
        expected={"total_leads":len(leads),**{s.lower()+"_leads":lc[s] for s in ["New","Contacted","Interested","Converted","Lost"]},
            "total_visits":len(visits),"upcoming_visits":sum(x.status in ("Scheduled","Rescheduled") for x in visits),
            "completed_visits":vc["Completed"],"cancelled_visits":vc["Cancelled"],
            "pending_followups":fc["Pending"],"completed_followups":fc["Completed"]}
    stats=rest.get("/api/dashboard/stats").json()
    assert len(expected)==12
    assert {k:stats[k] for k in expected}==expected
    assert {x["id"] for x in stats["recent_leads"]}==set(ids)
    assert {x["status"] for x in stats["upcoming_site_visits"]}=={"Scheduled","Rescheduled"}

@pytest.mark.parametrize("path,tool,body",[
    ("leads","create_lead",{}),
    ("leads","create_lead",{**LEAD,"email":"private-invalid-email"}),
    ("leads","create_lead",{**LEAD,"budget":"-1"}),
    ("leads","create_lead",{**LEAD,"budget":"100.001"}),
    ("leads","create_lead",{**LEAD,"status":"Unsupported"}),
    ("visits","schedule_visit",{**VISIT,"lead_id":"invalid-uuid"}),
    ("visits","schedule_visit",{**VISIT,"lead_id":str(uuid4()),"visit_date":"2027-02-30"}),
    ("visits","schedule_visit",{**VISIT,"lead_id":str(uuid4()),"visit_time":"25:00"}),
    ("visits","schedule_visit",{**VISIT,"lead_id":str(uuid4()),"visit_time":"10:00+05:30"}),
    ("followups","create_followup",{**FOLLOW,"lead_id":str(uuid4()),"due_date":"2027-01-01T10:00:00"}),
    ("followups","create_followup",{**FOLLOW,"lead_id":str(uuid4()),"due_date":1800000000}),
])
def test_validation_parity_and_no_writes(rest,protocol,integrated_database,path,tool,body):
    response=rest.post("/api/"+path,json=body)
    result=call(protocol,tool,body)
    assert response.status_code==422,response.text
    assert result["error"]["code"]==response.json()["error"]["code"]=="validation_error"
    assert result["error"]["details"] and response.json()["error"]["details"]
    assert "private-invalid-email" not in json.dumps(result)
    with integrated_database[1]() as session:
        for model in (Lead,SiteVisit,FollowUp):
            assert session.scalar(select(model.id)) is None

def test_missing_conflicts_duplicates_search_pagination(rest,protocol):
    missing=str(uuid4())
    for path,tool,payload in [("visits","schedule_visit",VISIT),("followups","create_followup",FOLLOW)]:
        response=rest.post("/api/"+path,json={**payload,"lead_id":missing})
        assert response.status_code==404
        assert call(protocol,tool,{**payload,"lead_id":missing})["error"]["code"]==response.json()["error"]["code"]=="not_found"
    for path,tool,key in [("leads","update_lead","lead_id"),("visits","update_visit","visit_id")]:
        assert rest.patch(f"/api/{path}/{missing}",json={"notes":"x"}).status_code==404
        assert call(protocol,tool,{key:missing,"notes":"x"})["error"]["code"]=="not_found"
        assert rest.get(f"/api/{path}/invalid").status_code==422
    assert rest.patch(f"/api/followups/{missing}",json={"notes":"x"}).status_code==404
    lead=create(rest,"leads",LEAD)
    duplicate=ok(protocol,"create_lead",LEAD)
    assert duplicate["id"]!=lead["id"]  # Shared contacts are allowed; POST has no idempotency contract.
    for _ in range(2):
        assert rest.patch("/api/leads/"+lead["id"],json={"notes":"Repeat"}).status_code==200
    assert rest.get("/api/leads").json()["total"]==2
    for path,tool,payload in [("visits","schedule_visit",VISIT),("followups","create_followup",FOLLOW)]:
        child=ok(protocol,tool,{**payload,"lead_id":lead["id"]})
        assert rest.delete("/api/leads/"+lead["id"]).status_code==409
        assert rest.delete("/api/"+path+"/"+child["id"]).status_code==204
    assert rest.delete("/api/leads/"+lead["id"]).status_code==204
    assert rest.delete("/api/leads/"+lead["id"]).status_code==404
    for search in ["no-such-lead","' OR 1=1 --","%","_"]:
        assert rest.get("/api/leads",params={"search":search}).json()["items"]==[]
        assert ok(protocol,"list_leads",{"search":search})["items"]==[]
    assert rest.get("/api/leads?page=100000&page_size=1").json()["items"]==[]
    assert ok(protocol,"list_leads",{"limit":1,"offset":1000000})["items"]==[]
    assert len(rest.get("/api/leads?page_size=100").json()["items"])==1
    assert len(ok(protocol,"list_leads",{"limit":100})["items"])==1
    for query,args in [("page_size=0",{"limit":0}),("page_size=101",{"limit":101}),("page=0",{"offset":-1}),("page=100001",{"offset":1000001})]:
        assert rest.get("/api/leads?"+query).status_code==422
        assert call(protocol,"list_leads",args)["error"]["code"]=="validation_error"

def test_migrations_fk_rollback_and_existing_upgrade(rest,integrated_database):
    engine,factory,config=integrated_database
    inspector=inspect(engine)
    assert set(inspector.get_table_names())=={"leads","site_visits","followups","alembic_version","users","auth_sessions","auth_throttles"}
    for table,column in [("leads","phone"),("site_visits","lead_id"),("followups","due_date")]:
        assert any(column in x["column_names"] for x in inspector.get_indexes(table))
    for table in ("site_visits","followups"):
        fk=inspector.get_foreign_keys(table)[0]
        assert fk["referred_table"]=="leads" and fk["options"]["ondelete"]=="RESTRICT"
    with engine.connect() as conn:
        assert compare_metadata(MigrationContext.configure(conn,opts={"compare_type":True}),Base.metadata)==[]
    lead=create(rest,"leads",LEAD)
    engine.dispose()
    command.upgrade(config,"head")
    assert rest.get("/api/leads/"+lead["id"]).json()==lead
    with factory() as session:
        bad=SiteVisit(lead_id=uuid4(),property_name="Orphan",property_location="Nowhere",visit_date=date(2099,1,1),visit_time=time(10))
        session.add(bad)
        session.add(Lead(name="Rollback me",phone="9876543210",property_type="House",preferred_location="Guntur"))
        with pytest.raises(IntegrityError): commit_record(session,bad)
        assert session.scalar(select(Lead.id).where(Lead.name=="Rollback me")) is None
        assert session.is_active
    visit=create(rest,"visits",{**VISIT,"lead_id":lead["id"]})
    with factory() as session:
        with pytest.raises(IntegrityError):
            session.execute(delete(Lead).where(Lead.id==UUID(lead["id"])))
            session.commit()
        session.rollback()
        assert session.get(SiteVisit,UUID(visit["id"])) is not None
    assert rest.delete("/api/visits/"+visit["id"]).status_code==204
    assert rest.delete("/api/leads/"+lead["id"]).status_code==204
    engine.dispose()
    command.downgrade(config,"base")
    assert inspect(engine).get_table_names()==["alembic_version"]
    command.upgrade(config,"head")
    command.check(config)

def test_health_swagger_and_cors(rest):
    assert rest.get("/health").status_code==200
    assert rest.get("/docs").status_code==200
    assert "/api/dashboard/stats" in rest.get("/openapi.json").json()["paths"]
    response=rest.options("/api/leads",headers={"Origin":"http://localhost:5173","Access-Control-Request-Method":"PATCH"})
    assert response.headers["access-control-allow-origin"]=="http://localhost:5173"
    assert response.headers["access-control-allow-credentials"] == "true"
    response=rest.options("/api/leads",headers={"Origin":"https://untrusted.example","Access-Control-Request-Method":"PATCH"})
    assert response.status_code==400 and "access-control-allow-origin" not in response.headers
