from uuid import uuid4
import pytest

def test_visit_crud_filters_and_reschedule(client, make_visit, make_lead):
    visit = make_visit()
    assert visit["status"] == "Scheduled"
    assert client.get(f"/api/visits/{visit['id']}").json()["id"] == visit["id"]
    filtered = client.get("/api/visits", params={"date": "2027-01-15", "status": "Scheduled", "lead_id": visit["lead_id"], "page_size": 1}).json()
    assert filtered["total"] == 1 and filtered["items"][0]["id"] == visit["id"]
    assert client.get("/api/visits", params={"date": "2027-01-16"}).json()["total"] == 0
    response = client.patch(f"/api/visits/{visit['id']}", json={"visit_date": "2027-01-16", "visit_time": "14:30"})
    assert response.status_code == 200
    assert response.json()["status"] == "Rescheduled"
    assert response.json()["visit_date"] == "2027-01-16" and response.json()["visit_time"] == "14:30:00"
    for status in ["Completed", "Cancelled"]:
        assert client.patch(f"/api/visits/{visit['id']}", json={"status": status}).json()["status"] == status
    other = make_lead(name="Other")
    assert client.patch(f"/api/visits/{visit['id']}", json={"lead_id": other["id"], "notes": None}).json()["lead_id"] == other["id"]
    assert client.delete(f"/api/visits/{visit['id']}").status_code == 204
    assert client.get(f"/api/visits/{visit['id']}").status_code == 404

def test_visit_missing_lead(client, make_visit):
    response = client.post("/api/visits", json={"lead_id": str(uuid4()), "property_name": "A", "property_location": "B", "visit_date": "2027-01-01", "visit_time": "10:00"})
    assert response.status_code == 404
    visit = make_visit()
    assert client.patch(f"/api/visits/{visit['id']}", json={"lead_id": str(uuid4())}).status_code == 404
    assert client.get(f"/api/visits/{visit['id']}").json()["lead_id"] == visit["lead_id"]

@pytest.mark.parametrize("changes", [
    {"visit_date": "2027-02-30"}, {"visit_date": 123}, {"visit_date": "2027-01-01T00:00:00"},
    {"visit_time": "25:00"}, {"visit_time": "11:00+05:30"}, {"visit_time": 100},
    {"property_name": ""}, {"status": "Unknown"}, {"lead_id": "invalid"}
])
def test_invalid_visit_input(client, make_lead, changes):
    payload = {"lead_id": make_lead()["id"], "property_name": "River View", "property_location": "Guntur", "visit_date": "2027-01-15", "visit_time": "10:00"}
    payload.update(changes)
    assert client.post("/api/visits", json=payload).status_code == 422
    assert client.get("/api/visits").json()["total"] == 0

@pytest.mark.parametrize("field", ["lead_id", "property_name", "property_location", "visit_date", "visit_time", "status"])
def test_visit_patch_required_null(client, make_visit, field):
    visit = make_visit()
    assert client.patch(f"/api/visits/{visit['id']}", json={field: None}).status_code == 422

def test_visit_query_and_missing_ids(client):
    assert client.get("/api/visits", params={"date": "2027-99-99"}).status_code == 422
    assert client.get("/api/visits", params={"page_size": 1000}).status_code == 422
    for method in ("get", "patch", "delete"):
        kwargs = {"json": {"notes": "Missing"}} if method == "patch" else {}
        assert getattr(client, method)(f"/api/visits/{uuid4()}", **kwargs).status_code == 404
