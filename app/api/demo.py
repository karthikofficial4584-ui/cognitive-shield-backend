from fastapi import APIRouter, Depends, status
from app.services.demo_service import demo_service
from app.auth.jwt_handler import get_current_user
from app.models.user import User

router = APIRouter(prefix="/demo", tags=["Demo Simulation"])

@router.post("/start", status_code=status.HTTP_202_ACCEPTED)
async def start_demo_simulation(
    current_user: User = Depends(get_current_user)
):
    demo_service.start_simulation(user_id=current_user.id)
    return {"message": "Demo simulation started", "status": demo_service.get_status(current_user.id)}

@router.post("/reset", status_code=status.HTTP_200_OK)
async def reset_demo_simulation(
    current_user: User = Depends(get_current_user)
):
    demo_service.reset_simulation(user_id=current_user.id)
    return {"message": "Demo simulation reset", "status": demo_service.get_status(current_user.id)}

@router.get("/status", status_code=status.HTTP_200_OK)
async def get_demo_simulation_status(
    current_user: User = Depends(get_current_user)
):
    return demo_service.get_status(current_user.id)
