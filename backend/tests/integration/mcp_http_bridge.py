"""Official SDK bridge for Playwright; only the isolated runner may invoke it."""
import asyncio
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from mcp import Client
from mcp.client.streamable_http import streamable_http_client
import httpx2

async def main():
    url=os.environ.get("VISITFLOW_E2E_MCP_URL","")
    if os.environ.get("VISITFLOW_E2E_ISOLATED")!="1" or urlsplit(url).hostname not in ("127.0.0.1","localhost"):
        raise RuntimeError("Use the isolated browser test runner")
    command=json.load(sys.stdin)
    if command["name"]=="database_snapshot":
        from sqlalchemy import select
        from app.database.session import SessionLocal,engine
        from app.models import Lead,SiteVisit,FollowUp
        try:
            with SessionLocal() as session:
                from app.services.auth import user_for_token
                user=user_for_token(session,os.environ.get("MCP_TOKEN",""),"mcp")
                leads=session.scalars(select(Lead).where(Lead.owner_id==user.id)).all()
                ids=[lead.id for lead in leads]
                visits=session.scalars(select(SiteVisit).where(SiteVisit.lead_id.in_(ids))).all()
                follows=session.scalars(select(FollowUp).where(FollowUp.lead_id.in_(ids))).all()
                now=datetime.now(ZoneInfo("Asia/Kolkata"))
                lc,vc,fc=Counter(x.status for x in leads),Counter(x.status for x in visits),Counter(x.status for x in follows)
                counts={"total_leads":len(leads),**{s.lower()+"_leads":lc[s] for s in ["New","Contacted","Interested","Converted","Lost"]},
                    "total_visits":len(visits),"upcoming_visits":sum(x.status in ("Scheduled","Rescheduled") and (x.visit_date,x.visit_time)>=(now.date(),now.time().replace(tzinfo=None)) for x in visits),
                    "completed_visits":vc["Completed"],"cancelled_visits":vc["Cancelled"],
                    "pending_followups":fc["Pending"],"completed_followups":fc["Completed"]}
                return {"counts":counts,"lead_ids":[str(x.id) for x in leads],"visit_ids":[str(x.id) for x in visits],"followup_ids":[str(x.id) for x in follows]}
        finally: engine.dispose()
    async with httpx2.AsyncClient(headers={"Authorization":"Bearer "+os.environ["MCP_TOKEN"]}) as http:
        async with Client(streamable_http_client(url,http_client=http),raise_exceptions=True) as client:
            result=await client.call_tool(command["name"],command.get("arguments",{}))
            assert not result.is_error,result
            return result.structured_content["data"]

if __name__=="__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(asyncio.run(main())))
