from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from dependencies import join_session, verify_token
from models import SystemConfig
from schemas import SystemConfigSchema

config_router = APIRouter(prefix="/config", tags=["config"])

@config_router.get("/", response_model=SystemConfigSchema)
async def get_config(session: Session = Depends(join_session)):
    config = session.query(SystemConfig).first()
    if not config:
        # Create default if not exists
        config = SystemConfig(start_hour="06:00", end_hour="18:00")
        session.add(config)
        session.commit()
        session.refresh(config)
    return config

@config_router.put("/", response_model=SystemConfigSchema)
async def update_config(
    data: SystemConfigSchema, 
    session: Session = Depends(join_session), 
    student=Depends(verify_token)
):
    if not student.admin:
        raise HTTPException(status_code=403, detail="Apenas administradores podem alterar as configurações.")
    
    config = session.query(SystemConfig).first()
    if not config:
        config = SystemConfig(start_hour=data.start_hour, end_hour=data.end_hour)
        session.add(config)
    else:
        config.start_hour = data.start_hour
        config.end_hour = data.end_hour
    
    session.commit()
    session.refresh(config)
    return config
