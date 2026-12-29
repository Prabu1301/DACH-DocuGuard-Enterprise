# Bring in TestClient — a "fake web browser" that lets Python test your FastAPI app
# without you having to open Chrome or Swagger UI manually.
from fastapi.testclient import TestClient

# Import your FastAPI app from app/main.py
from app.main import app

# Create our fake web browser connected to your app
client = TestClient(app)


# ------------------------------------------------------------------
# TEST 1: Is the app alive? (Like checking if a shop's door is open)
# ------------------------------------------------------------------
def test_health_endpoint():
    # Send a GET request (ask for info) to the /health web address
    res = client.get("/health")
    # Check that the server replies with 200 ("OK, I'm working!")
    assert res.status_code == 200
    # Check that the JSON reply literally says {"status": "ok"}
    assert res.json()["status"] == "ok"


# ------------------------------------------------------------------
# TEST 2: Security guard test — block unauthorized departments (RBAC)
# ------------------------------------------------------------------
def test_rbac_denies_unauthorized_department():
    # Send a POST request (ask a question) pretending to be from "finance"
    # Note: headers act like the user's ID badge around their neck
    res = client.post(
        "/query",
        headers={"X-Department": "finance", "X-User-Role": "employee"},
        json={"query": "What is the vacation policy?", "mode": "live"},
    )
    # Check that the API slams the door shut with 403 ("Forbidden — not allowed!")
    assert res.status_code == 403


# ------------------------------------------------------------------
# TEST 3: Valid HR employee asks an HR question in "live" mode
# ------------------------------------------------------------------
def test_hr_grounded_query():
    # Send a question wearing a valid "hr" ID badge
    res = client.post(
        "/query",
        headers={"X-Department": "hr", "X-User-Role": "employee"},
        json={"query": "How many vacation days do DACH employees get?", "mode": "live"},
    )
    # Check that the request succeeded (200 OK)
    assert res.status_code == 200
    # Save the JSON answer into a variable called "data" so we can inspect it
    data = res.json()
    # Check that the AI auto-approved the answer because it found a strong match
    assert data["decision"] == "AUTO_APPROVED_GROUNDED"
    # Check that the match score is at least 0.42 (our safety cutoff line)
    assert data["top_similarity_score"] >= 0.42
    # Check that it attached at least 1 real source citation as proof
    assert len(data["citations"]) >= 1


# ------------------------------------------------------------------
# TEST 4: Shadow Mode test — hide the answer & flag for human review
# ------------------------------------------------------------------
def test_shadow_mode_hides_answer():
    # Send a Legal question with mode set to "shadow" (practice/test mode)
    res = client.post(
        "/query",
        headers={"X-Department": "legal", "X-User-Role": "employee"},
        json={"query": "What is the confidence threshold?", "mode": "shadow"},
    )
    # Check that the request succeeded (200 OK)
    assert res.status_code == 200
    # Save the JSON answer into "data"
    data = res.json()
    # Confirm the app actually ran in "shadow" mode
    assert data["mode"] == "shadow"
    # Confirm the citations list is EMPTY (answer is hidden from the employee!)
    assert data["citations"] == []
    # Confirm it tells n8n that a human MUST sign off before anyone sees this
    assert data["n8n_agent_routing"]["requires_human_signoff"] is True


# ------------------------------------------------------------------
# TEST 5: Admin hot-reload test — refresh all policy files live
# ------------------------------------------------------------------
def test_admin_ingest_endpoint():
    # Call /ingest wearing an "admin" ID badge to reload all policy files
    res = client.post("/ingest", headers={"X-User-Role": "admin"})
    # Check that the reload succeeded (200 OK)
    assert res.status_code == 200
    # Grab the dictionary showing how many text chunks were loaded per department
    counts = res.json()["chunks_per_department"]
    # Confirm HR, Legal, and IT each have more than 0 chunks loaded (none are empty!)
    assert counts["hr"] > 0 and counts["legal"] > 0 and counts["it"] > 0