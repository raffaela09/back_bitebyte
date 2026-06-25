from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from models import Marking, SystemConfig
from dependencies import join_session, verify_token
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, time
from schemas import MarkingRequest, Validate_schema

marking_router = APIRouter(prefix="/marking", tags=["marking"])

@marking_router.post("/")
async def marking_presence(
    data: MarkingRequest,
    session: Session = Depends(join_session),
    student = Depends(verify_token)
):
    #pega a hora atual
    now = datetime.now().time()

    # Pega config do banco de dados
    config = session.query(SystemConfig).first()
    if config:
        start_hour_str = config.start_hour
        end_hour_str = config.end_hour
    else:
        start_hour_str = "06:00"
        end_hour_str = "18:00"

    start_hour = datetime.strptime(start_hour_str, "%H:%M").time()
    end_hour = datetime.strptime(end_hour_str, "%H:%M").time()

    #verifica se está dentro do horário permitido
    if not (start_hour <= now <= end_hour):
        raise HTTPException(
            status_code=400,
            detail=f"Você só pode marcar ou alterar entre {start_hour.strftime('%H:%M')} e {end_hour.strftime('%H:%M')}"
        )

    #pega a data de amanhã para marcar o cardápio de amanhã
    tomorrow = (datetime.now() + timedelta(days=1)).date().isoformat()

    #verifica se já existe marcação
    existing = session.query(Marking).filter(
        Marking.student == student.id,
        Marking.date == tomorrow
    ).first()

    #atualiza se já existe
    if existing:
        existing.presence = data.presence
        # Força o update no banco para garantir
        session.add(existing) 
        msg = "Marcação atualizada com sucesso."
    else:
        # cria nova marcação
        new_marking = Marking(
            student=student.id,
            date=tomorrow,
            presence=data.presence
        )
        session.add(new_marking)
        msg = "Marcação registrada com sucesso."

    session.commit()
    # session.refresh não é estritamente necessário se você não for devolver o objeto, 
    # mas garante que tudo foi salvo corretamente.
    
    return {"mensagem": msg}

@marking_router.post("/validate")
async def validate_meal(
    data: Validate_schema,
    session: Session = Depends(join_session)
):
    from models import Student, Marking
    from datetime import date
    
    # 1. Encontrar o aluno pelo RA
    ra_str = data.ra.strip()
    
    if not ra_str.isdigit() or len(ra_str) < 4 or len(ra_str) > 10:
        raise HTTPException(status_code=400, detail="RA inválido. O RA deve conter apenas números.")
        
    student = session.query(Student).filter(Student.ra == ra_str).first()
    
    if not student:
        # Se o aluno não tem o app ainda, criamos um cadastro básico para ele na hora
        student = Student(
            name=f"Aluno {ra_str}",
            ra=ra_str,
            email=f"{ra_str}@ifsp.edu.br",
            password="",
            active=True,
            admin=False
        )
        session.add(student)
        session.commit()
        session.refresh(student)
        
    today = date.today().isoformat()
    
    # 2. Encontrar a marcação do aluno para o dia de hoje
    marking = session.query(Marking).filter(
        Marking.student == student.id,
        Marking.date == today
    ).first()
    
    if marking and marking.consumed:
        raise HTTPException(status_code=400, detail=f"{student.name} já retirou a refeição hoje!")
        
    warning_msg = None
    if not marking:
        # Registra que consumiu, mas não tinha reserva
        new_marking = Marking(
            student=student.id,
            date=today,
            presence=False,
            consumed=True
        )
        session.add(new_marking)
        warning_msg = f"{student.name} retirou, mas NÃO havia feito reserva!"
    elif not marking.presence:
        marking.consumed = True
        session.add(marking)
        warning_msg = f"{student.name} retirou, mas NÃO havia feito reserva!"
    else:
        marking.consumed = True
        session.add(marking)
        
    session.commit()
    
    if warning_msg:
        return {"message": warning_msg, "warning": True}
    return {"message": f"{student.name} liberado!", "warning": False}

@marking_router.get("/today_history")
async def get_today_history(
    session: Session = Depends(join_session),
    student = Depends(verify_token)
):
    from models import Student, Marking
    from datetime import date
    from sqlalchemy import or_
    
    if not student.admin:
        raise HTTPException(status_code=403, detail="Acesso negado")
        
    today = date.today().isoformat()
    
    markings = session.query(Marking, Student).join(Student, Marking.student == Student.id).filter(
        Marking.date == today,
        or_(Marking.presence == True, Marking.consumed == True)
    ).all()
    
    history = []
    for marking, s in markings:
        history.append({
            "ra": s.ra,
            "name": s.name,
            "consumed": marking.consumed,
            "presence": marking.presence
        })
    return history

@marking_router.get("/history_marking")
async def get_history(session: Session = Depends(join_session), student = Depends(verify_token)):
    from models import Menu, Student, Marking
    from datetime import date, timedelta
    
    today = date.today()
    
    start_date = today - timedelta(days=7)
    end_date = today + timedelta(days=1) 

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

@marking_router.get("/today")
async def check_today_marking(
    session: Session = Depends(join_session),
    student = Depends(verify_token)
):
    from models import Marking, Student
    from datetime import date, timedelta
    
    target_date = (date.today() + timedelta(days=1)).isoformat()

    marking = session.query(Marking).filter_by(student=student.id, date=target_date).first()

    return {
        "marked": bool(marking),
        "message": "Você já marcou a presença para amanhã!" if marking else ""
    }