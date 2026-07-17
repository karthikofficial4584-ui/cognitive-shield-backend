from typing import List, Optional
from datetime import date, datetime, time, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.schemas.analytics import AnalyticsInDB, ChartAnalyticsResponse
from app.services.analytics_service import analytics_service
from app.repositories.analytics import analytics_repository
from app.auth.jwt_handler import get_current_user
from app.models.user import User

router = APIRouter(prefix="/analytics", tags=["Analytics Dashboard"])

@router.get("/daily", response_model=AnalyticsInDB)
def get_daily_analytics(
    report_date: Optional[date] = Query(None, description="Select date for report, default is today"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    target_date = report_date or date.today()
    return analytics_service.aggregate_daily_metrics(db, user_id=current_user.id, report_date=target_date)

@router.get("/history", response_model=List[AnalyticsInDB])
def get_analytics_history(
    limit: int = 30,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return analytics_repository.get_history(db, user_id=current_user.id, limit=limit)

@router.get("", response_model=ChartAnalyticsResponse)
def get_custom_analytics(
    start_date: Optional[date] = Query(None, description="Start date for analytics (YYYY-MM-DD)"),
    end_date: Optional[date] = Query(None, description="End date for analytics (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    s_date = start_date or date.today()
    e_date = end_date or date.today()
    
    start_dt = datetime.combine(s_date, time.min)
    end_dt = datetime.combine(e_date, time.max)
    
    return analytics_service.get_chart_analytics(db, user_id=current_user.id, start_date=start_dt, end_date=end_dt)

@router.get("/today", response_model=ChartAnalyticsResponse)
def get_today_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    today = date.today()
    start_dt = datetime.combine(today, time.min)
    end_dt = datetime.combine(today, time.max)
    
    return analytics_service.get_chart_analytics(db, user_id=current_user.id, start_date=start_dt, end_date=end_dt)

@router.get("/week", response_model=ChartAnalyticsResponse)
def get_week_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    today = date.today()
    start_date = today - timedelta(days=7)
    start_dt = datetime.combine(start_date, time.min)
    end_dt = datetime.combine(today, time.max)
    
    return analytics_service.get_chart_analytics(db, user_id=current_user.id, start_date=start_dt, end_date=end_dt)

@router.get("/month", response_model=ChartAnalyticsResponse)
def get_month_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    today = date.today()
    start_date = today - timedelta(days=30)
    start_dt = datetime.combine(start_date, time.min)
    end_dt = datetime.combine(today, time.max)
    
    return analytics_service.get_chart_analytics(db, user_id=current_user.id, start_date=start_dt, end_date=end_dt)
