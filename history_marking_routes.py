from fastapi import APIRouter, HTTPException, Depends
from models import Menu, Student, Marking
from dependencies import join_session, verify_token
from sqlalchemy.orm import Session
from datetime import date, timedelta

history_marking_router = APIRouter(prefix="/history_marking", tags=["history_marking"])

@history_marking_router.get("/")
async def get_history(session: Session = Depends(join_session), student: Student = Depends(verify_token)):
    today = date.today()
    
    # 1. Define o intervalo: 
    # De: 7 dias atrás 
    # Até: 1 dia na frente (Amanhã)
    start_date = today - timedelta(days=7)
    end_date = today + timedelta(days=1) 

    # 2. Busca os cardápios
    menus = (
        session.query(Menu)
        .filter(Menu.date >= start_date, Menu.date <= end_date)
        .order_by(Menu.date.desc())
        .all()
    )

    history = []

    for menu in menus:
        marking = (
            session.query(Marking)
            .filter(Marking.student == student.id, Marking.date == menu.date) 
            .first()
        )

        status_presenca = marking.presence if marking else False

        history.append({
            "date": menu.date,
            "prato_principal": menu.main_course,
            "presenca": status_presenca 
        })

    if not history:
        raise HTTPException(status_code=404, detail="Nenhum histórico encontrado.")

    return history