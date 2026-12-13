from datetime import datetime
from uuid import UUID, uuid4
import pytest

def test_lead_crud_and_partial_update(client, make_lead):
    lead = make_lead(notes="Keep this", bedrooms=2)
    UUID(lead["id"])
    assert lead["status"] == "New"
    assert lead["budget"] == "5000000.00"
    assert datetime.fromisoformat(lead["created_at"].replace("Z", "+00:00")).utcoffset().total_seconds() == 0
    assert client.get(f"/api/leads/{lead['id']}").json() == lead
    assert client.get("/api/leads").json()["total"] == 1
    response = client.patch(f"/api/leads/{lead['id']}", json={"status": "Interested", "budget": None})
    assert response.status_code == 200
    updated = response.json()
    assert updated["budget"] is None and updated["status"] == "Interested"
    assert updated["notes"] == "Keep this" and updated["name"] == lead["name"]
    assert updated["updated_at"] >= lead["updated_at"]
    response = client.delete(f"/api/leads/{lead['id']}")
    assert response.status_code == 204 and response.content == b""
    assert client.get(f"/api/leads/{lead['id']}").status_code == 404

def test_shared_contact_details_and_normalization(client, make_lead):
    first = make_lead(phone="+91 98765-43210")
    second = make_lead(name="Rahul Sharma", phone="+919876543210")
    assert first["id"] != second["id"] and first["phone"] == second["phone"]

def test_search_filters_pagination_sorting(client, make_lead):
    make_lead(name="Zara", status="Lost", preferred_location="Guntur")
    anna = make_lead(name="Anna", status="Interested", phone="+919111111111")
    make_lead(name="100% Homes")
    assert client.get("/api/leads", params={"search": "ANNA"}).json()["items"][0]["id"] == anna["id"]
    assert client.get("/api/leads", params={"search": "+91 91111-11111"}).json()["total"] == 1
    assert client.get("/api/leads", params={"status": "Interested", "location": "VIJAYA"}).json()["total"] == 1
    page = client.get("/api/leads", params={"sort_by": "name", "sort_order": "asc", "page_size": 1, "page": 2}).json()
    assert page["total"] == 3 and len(page["items"]) == 1 and page["items"][0]["name"] == "Anna"
    assert client.get("/api/leads", params={"search": "%"}).json()["total"] == 1
    assert client.get("/api/leads", params={"search": "' OR 1=1 --"}).json()["total"] == 0
    assert client.get("/api/leads", params={"page": 100}).json()["items"] == []

@pytest.mark.parametrize("change", [
    {"name": ""}, {"name": "   "}, {"phone": "123"}, {"phone": "123456789a"},
    {"phone": "+91++9876543210"}, {"email": "bad@"}, {"budget": -1},
    {"budget": 0}, {"budget": "NaN"}, {"budget": "12.345"}, {"bedrooms": -1},
    {"bedrooms": 2.5}, {"bedrooms": True}, {"status": "Unknown"},
    {"property_type": ""}, {"preferred_location": " "}, {"unexpected": "no"}
])
def test_invalid_lead_data(client, change):
    data = {"name": "Priya", "phone": "9876543210", "property_type": "Apartment", "preferred_location": "Guntur"}
    data.update(change)
    response = client.post("/api/leads", json=data)
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "validation_error"
    assert client.get("/api/leads").json()["total"] == 0

@pytest.mark.parametrize("field", ["name", "phone", "status", "property_type", "preferred_location"])
def test_patch_rejects_null_required_fields(client, make_lead, field):
    lead = make_lead()
    assert client.patch(f"/api/leads/{lead['id']}", json={field: None}).status_code == 422
    assert client.get(f"/api/leads/{lead['id']}").json()[field] == lead[field]

def test_empty_patch_and_missing_lead(client, make_lead):
    lead = make_lead()
    assert client.patch(f"/api/leads/{lead['id']}", json={}).status_code == 400
    for method in ("get", "patch", "delete"):
        kwargs = {"json": {"name": "Missing"}} if method == "patch" else {}
        assert getattr(client, method)(f"/api/leads/{uuid4()}", **kwargs).status_code == 404

@pytest.mark.parametrize("params", [{"page": 0}, {"page_size": 101}, {"page_size": -1}, {"sort_by": "name;DROP TABLE leads"}, {"status": "invalid"}])
def test_query_validation(client, params):
    assert client.get("/api/leads", params=params).status_code == 422

@pytest.mark.parametrize("resource", ["leads", "visits", "followups"])
def test_uuid_validation(client, resource):
    assert client.get(f"/api/{resource}/not-a-uuid").status_code == 422

def test_related_records_block_lead_deletion(client, make_visit, make_followup):
    visit = make_visit()
    followup = make_followup(lead_id=visit["lead_id"])
    url = f"/api/leads/{visit['lead_id']}"
    response = client.delete(url)
    assert response.status_code == 409 and response.json()["error"]["code"] == "related_records"
    assert client.delete(f"/api/visits/{visit['id']}").status_code == 204
    assert client.delete(url).status_code == 409
    assert client.delete(f"/api/followups/{followup['id']}").status_code == 204
    assert client.delete(url).status_code == 204
