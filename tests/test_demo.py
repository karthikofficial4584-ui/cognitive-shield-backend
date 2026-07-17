import pytest
from unittest.mock import patch, AsyncMock
from fastapi import status
from app.services.demo_service import demo_service

def test_demo_endpoints_sync(client, auth_headers):
    # 1. Start simulation endpoint
    resp = client.post("/api/v1/demo/start", headers=auth_headers)
    assert resp.status_code == status.HTTP_202_ACCEPTED
    assert resp.json()["status"]["is_running"] is True
    
    # 2. Get status endpoint
    status_resp = client.get("/api/v1/demo/status", headers=auth_headers)
    assert status_resp.status_code == status.HTTP_200_OK
    assert "current_step" in status_resp.json()
    
    # 3. Reset simulation endpoint
    reset_resp = client.post("/api/v1/demo/reset", headers=auth_headers)
    assert reset_resp.status_code == status.HTTP_200_OK
    assert reset_resp.json()["status"]["is_running"] is False

@pytest.mark.anyio
async def test_demo_service_simulation():
    # Mock asyncio.sleep to run instantly
    with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
        user_id = "test-demo-user-id"
        # Directly run the simulation steps
        await demo_service._run_simulation(user_id=user_id)
        
        status_info = demo_service.get_status(user_id)
        assert status_info["current_step"] == 7
        assert status_info["status"] == "Completed"
