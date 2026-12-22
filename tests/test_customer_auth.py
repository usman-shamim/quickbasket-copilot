from fastapi.testclient import TestClient

from copilot.api import create_app
from copilot.store import Store
from copilot.tickets import TicketDesk
from tests.fakes import FakeChatModel


def test_A1_wrong_customer_and_wrong_digits_same_response(tmp_path):
    customers = {"C-101": {"customer_id": "C-101", "phone": "0300-1234567", "name": "Ayesha"}}
    app = create_app(customers=customers, log_path=str(tmp_path / "log.jsonl"))
    client = TestClient(app)

    wrong_id = client.post("/api/login", json={"customer_id": "C-999", "last4": "4567"})
    wrong_digits = client.post("/api/login", json={"customer_id": "C-101", "last4": "0000"})

    assert wrong_id.status_code == wrong_digits.status_code == 401
    assert wrong_id.json() == wrong_digits.json()


def test_A2_customer_token_required_and_logout_revokes(tmp_path):
    customers = {"C-101": {"customer_id": "C-101", "phone": "0300-1234567", "name": "Ayesha"}}
    client = TestClient(create_app(customers=customers, log_path=str(tmp_path / "log.jsonl")))

    assert client.get("/api/tickets").status_code == 401
    login = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"})
    token = login.json()["token"]
    assert len(token) >= 32
    assert client.post("/api/logout", headers={"Authorization": f"Bearer {token}"}).json() == {"ok": True}
    assert client.get("/api/tickets", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_G16_access_is_locked_after_five_wrong_logins(tmp_path):
    customers = {"C-101": {"phone": "0300-1234567"}}
    client = TestClient(create_app(customers=customers, log_path=str(tmp_path / "log.jsonl")))
    for _ in range(5):
        assert client.post("/api/login", json={"customer_id": "C-101", "last4": "0000"}).status_code == 401
    assert client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"}).status_code == 429


def test_A8_G15_chat_uses_session_and_limits_turns(tmp_path):
    customers = {"C-101": {"phone": "0300-1234567"}}
    model = FakeChatModel(responses=["Hello from QuickBasket."])
    client = TestClient(create_app(model=model, store=Store(), desk=TicketDesk(), customers=customers,
                                   max_messages=1, log_path=str(tmp_path / "log.jsonl")))
    request = {"chat_id": "one", "message": "Hello", "customer_id": "C-999"}
    assert client.post("/api/chat", json=request).status_code == 401
    session = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"}).json()
    headers = {"Authorization": f"Bearer {session['token']}"}

    response = client.post("/api/chat", json=request, headers=headers)

    assert response.json() == {"chat_id": "one", "reply": "Hello from QuickBasket.", "sources": [], "ticket": None}
    assert client.post("/api/chat", json=request, headers=headers).status_code == 429
    assert client.post("/approve", json={}, headers=headers).status_code == 404
    logs = (tmp_path / "log.jsonl").read_text()
    assert "C-101:one" in logs
    assert "C-999" not in logs
    assert session["token"] not in logs


def test_A10_session_token_cannot_be_used_as_chat_id(tmp_path):
    customers = {"C-101": {"phone": "0300-1234567"}}
    client = TestClient(create_app(model=FakeChatModel(responses=["Hello"]), store=Store(),
                                  desk=TicketDesk(), customers=customers, log_path=str(tmp_path / "log.jsonl")))
    session = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"}).json()
    token = session["token"]

    response = client.post("/api/chat", headers={"Authorization": f"Bearer {token}"},
                           json={"chat_id": token, "message": "Hello"})

    assert response.status_code == 400
    assert token not in response.text
    assert token not in (tmp_path / "log.jsonl").read_text()


def test_A11_outer_customer_failure_creates_tool_error_ticket(tmp_path):
    customers = {"C-101": {"phone": "0300-1234567"}}
    desk = TicketDesk()
    client = TestClient(create_app(model=FakeChatModel(), store=Store(), desk=desk, customers=customers,
                                   log_path=str(tmp_path / "log.jsonl")))
    session = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"}).json()

    response = client.post("/api/chat", headers={"Authorization": f"Bearer {session['token']}"},
                           json={"chat_id": "failure", "message": "Hello"})

    assert response.status_code == 200
    assert response.json()["ticket"] is not None
    assert desk.get(response.json()["ticket"]["ticket_id"])["reason"] == "tool_error"


def test_W8_customer_web_is_served_by_customer_app(tmp_path):
    client = TestClient(create_app(customers={}, log_path=str(tmp_path / "log.jsonl")))

    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert client.get("/assets/chat.js").status_code == 200
    assert client.get("/assets/chat.css").status_code == 200
    assert client.post("/approve", json={}).status_code == 404


def test_G4_three_blocked_messages_create_one_customer_ticket(tmp_path):
    customers = {"C-101": {"phone": "0300-1234567"}}
    desk = TicketDesk()
    model = FakeChatModel()
    client = TestClient(create_app(model=model, store=Store(), desk=desk, customers=customers,
                                   log_path=str(tmp_path / "log.jsonl")))
    session = client.post("/api/login", json={"customer_id": "C-101", "last4": "4567"}).json()
    headers = {"Authorization": f"Bearer {session['token']}"}
    replies = [client.post("/api/chat", headers=headers,
                           json={"chat_id": "blocked", "message": " "}).json() for _ in range(4)]

    assert [response["ticket"] is not None for response in replies] == [False, False, True, False]
    assert "24 hours" in replies[2]["reply"]
    assert len(desk.for_customer("C-101")) == 1
    assert model.response_index == 0
