
from uuid import uuid4


def test_dispatch_endpoint_is_registered(client):
    response = client.post(
        "/v1/notifications/dispatch",
        json={},
    )

    # An empty request should fail validation,
    # not return 404.
    assert response.status_code == 422


def test_unsupported_channel_is_rejected(client):
    response = client.post(
        "/v1/notifications/dispatch",
        json={
            "event_id": str(uuid4()),
            "event_type": "USER_WELCOME",
            "channels": ["telegram"],
            "payload": {
                "message": "Welcome",
            },
        },
    )

    assert response.status_code == 422


def test_dispatch_persists_notification(client):
    event_id = str(uuid4())

    response = client.post(
        "/v1/notifications/dispatch",
        json={
            "event_id": event_id,
            "event_type": "USER_WELCOME",
            "channels": ["email"],
            "payload": {
                "email": "dev@example.com",
                "message": "Welcome",
            },
        },
    )

    assert response.status_code == 202

    response_data = response.json()

    assert response_data["event_id"] == event_id
    assert response_data["status"] == "accepted"
    assert response_data["channels"] == ["email"]
    assert response_data["notification_id"] is not None
