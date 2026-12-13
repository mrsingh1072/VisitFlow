from datetime import datetime
from zoneinfo import ZoneInfo
from app.services import dashboard

def test_empty_dashboard(client):
    response = client.get("/api/dashboard/stats")
    assert response.status_code == 200
    data = response.json()
    for key, value in data.items():
        assert value == ([] if key in {"recent_leads", "upcoming_site_visits"} else 0)

def test_database_statistics_and_indian_time_boundary(client, make_lead, make_visit, make_followup, monkeypatch):
    # This is 00:15 the next calendar day in India, despite still being 10 Jan UTC.
    monkeypatch.setattr(dashboard, "now_in_india", lambda: datetime(2027, 1, 11, 0, 15, tzinfo=ZoneInfo("Asia/Kolkata")))
    leads = [make_lead(name=status, status=status) for status in ["New", "Contacted", "Interested", "Converted", "Lost"]]
    lead_id = leads[0]["id"]
    make_visit(lead_id=lead_id, visit_date="2027-01-10", visit_time="23:59")
    make_visit(lead_id=lead_id, visit_date="2027-01-11", visit_time="00:10")
    soon = make_visit(lead_id=lead_id, visit_date="2027-01-11", visit_time="00:20")
    later = make_visit(lead_id=lead_id, visit_date="2027-01-12", status="Rescheduled")
    make_visit(lead_id=lead_id, visit_date="2027-01-12", status="Completed")
    make_visit(lead_id=lead_id, visit_date="2027-01-12", status="Cancelled")
    make_followup(lead_id=lead_id)
    make_followup(lead_id=lead_id, status="Completed")
    make_followup(lead_id=lead_id, status="Cancelled")
    data = client.get("/api/dashboard/stats").json()
    for key in ["new_leads", "contacted_leads", "interested_leads", "converted_leads", "lost_leads", "completed_visits", "cancelled_visits", "pending_followups", "completed_followups"]:
        assert data[key] == 1, (key, data)
    assert data["total_leads"] == 5 and data["total_visits"] == 6 and data["upcoming_visits"] == 2
    assert [item["id"] for item in data["upcoming_site_visits"]] == [soon["id"], later["id"]]
    assert [item["id"] for item in data["recent_leads"]] == [item["id"] for item in reversed(leads)]

def test_dashboard_lists_are_limited_but_counts_are_not(client, make_lead, make_visit, monkeypatch):
    monkeypatch.setattr(dashboard, "now_in_india", lambda: datetime(2027, 1, 1, tzinfo=ZoneInfo("Asia/Kolkata")))
    for i in range(7):
        lead = make_lead(name=f"Lead {i}")
        make_visit(lead_id=lead["id"])
    data = client.get("/api/dashboard/stats").json()
    assert data["total_leads"] == data["upcoming_visits"] == 7
    assert len(data["recent_leads"]) == len(data["upcoming_site_visits"]) == 5
