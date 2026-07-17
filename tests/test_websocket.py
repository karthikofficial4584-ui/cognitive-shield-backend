def test_websocket_focus_channel(client):
    # Test short route /ws/focus
    with client.websocket_connect("/ws/focus") as websocket:
        websocket.send_text("test-focus")
        data = websocket.receive_json()
        assert data["status"] == "connected"
        assert data["payload"] == "test-focus"

    # Test versioned route /ws/v1/focus
    with client.websocket_connect("/ws/v1/focus") as websocket:
        websocket.send_text("test-focus-v1")
        data = websocket.receive_json()
        assert data["status"] == "connected"
        assert data["payload"] == "test-focus-v1"

def test_websocket_telemetry_channel(client):
    with client.websocket_connect("/ws/telemetry") as websocket:
        websocket.send_text("test-telemetry")
        data = websocket.receive_json()
        assert data["status"] == "connected"
        assert data["payload"] == "test-telemetry"

def test_websocket_notifications_channel(client):
    with client.websocket_connect("/ws/notifications") as websocket:
        websocket.send_text("test-notifications")
        data = websocket.receive_json()
        assert data["status"] == "connected"
        assert data["payload"] == "test-notifications"

def test_websocket_queue_channel(client):
    with client.websocket_connect("/ws/queue") as websocket:
        websocket.send_text("test-queue")
        data = websocket.receive_json()
        assert data["status"] == "connected"
        assert data["payload"] == "test-queue"

def test_websocket_analytics_channel(client):
    with client.websocket_connect("/ws/analytics") as websocket:
        websocket.send_text("test-analytics")
        data = websocket.receive_json()
        assert data["status"] == "connected"
        assert data["payload"] == "test-analytics"
