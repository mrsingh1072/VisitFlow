from uuid import uuid4
import pytest

def test_followup_crud_timezone_filters_and_completion(client, make_followup):
    followup = make_followup(notes="Call first")
    assert followup["status"] == "Pending"
    assert followup["due_date"] == "2027-01-15T04:30:00Z"
    assert client.get(f"/api/followups/{followup['id']}").json()["id"] == followup["id"]
    result = client.get("/api/followups", params={"status": "Pending", "lead_id": followup["lead_id"], "page_size": 1}).json()
    assert result["total"] == 1 and result["page_size"] == 1
    changed = client.patch(f"/api/followups/{followup['id']}", json={"status": "Completed", "notes": None})
    assert changed.status_code == 200 and changed.json()["status"] == "Completed"
    assert changed.json()["notes"] is None and changed.json()["title"] == followup["title"]
    assert client.get("/api/followups", params={"status": "Pending"}).json()["total"] == 0
    assert client.delete(f"/api/followups/{followup['id']}").status_code == 204
    assert client.get(f"/api/followups/{followup['id']}").status_code == 404

@pytest.mark.parametrize("changes", [
    {"due_date": "2027-01-01T10:00:00"}, {"due_date": "2027-02-30T10:00:00Z"},
    {"due_date": 0}, {"due_date": "123"}, {"title": " "}, {"status": "Unknown"}, {"lead_id": "invalid"}
])
def test_followup_validation(client, make_lead, changes):
    payload = {"lead_id": make_lead()["id"], "title": "Call", "due_date": "2027-01-15T10:00:00Z"}
    payload.update(changes)
    assert client.post("/api/followups", json=payload).status_code == 422
    assert client.get("/api/followups").json()["total"] == 0

def test_missing_lead_and_missing_followup(client, make_followup):
    payload = {"lead_id": str(uuid4()), "title": "Call", "due_date": "2027-01-15T10:00:00Z"}
    assert client.post("/api/followups", json=payload).status_code == 404
    followup = make_followup()
    assert client.patch(f"/api/followups/{followup['id']}", json={"lead_id": str(uuid4())}).status_code == 404
    for method in ("get", "patch", "delete"):
        kwargs = {"json": {"title": "Missing"}} if method == "patch" else {}
        assert getattr(client, method)(f"/api/followups/{uuid4()}", **kwargs).status_code == 404

@pytest.mark.parametrize("field", ["lead_id", "title", "due_date", "status"])
def test_followup_patch_null(client, make_followup, field):
    followup = make_followup()
    assert client.patch(f"/api/followups/{followup['id']}", json={field: None}).status_code == 422
