def test_health_swagger_and_documented_paths(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/docs").status_code == 200
    document = client.get("/openapi.json").json()
    expected = {"/health", "/api/leads", "/api/leads/{lead_id}", "/api/visits",
                "/api/visits/{visit_id}", "/api/followups", "/api/followups/{followup_id}", "/api/dashboard/stats", "/api/auth/register", "/api/auth/login", "/api/auth/logout", "/api/auth/me", "/api/auth/mcp-token"}
    assert set(document["paths"]) == expected
    assert document["paths"]["/api/leads"]["post"]["responses"]["201"]
    assert "error" in document["components"]["schemas"]["ErrorResponse"]["properties"]
    assert "examples" in document["components"]["schemas"]["LeadCreate"]

def test_cors_allows_mutations_and_blocks_other_origin(client):
    for method in ["POST", "PATCH", "DELETE"]:
        response = client.options("/api/leads", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": method})
        assert response.status_code == 200
    assert client.options("/api/leads", headers={"Origin": "https://untrusted.invalid", "Access-Control-Request-Method": "POST"}).status_code == 400

def test_errors_do_not_echo_inputs(client):
    response = client.post("/api/leads", json={"name": "private-marker", "secret": "private-marker"})
    assert response.status_code == 422 and "private-marker" not in response.text
    assert client.get("/missing").json()["error"]["code"] == "http_error"
