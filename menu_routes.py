from fastapi import APIRouter, Depends, HTTPException
from models import Menu, Student
from schemas import Menu_schema
from dependencies import join_session, verify_token, verify_admin
from sqlalchemy.orm import Session
from datetime import date, timedelta

menu_router = APIRouter(prefix="/menu", tags=["menu"])

@menu_router.post("/")
async def create_menu(menu_data: Menu_schema, session: Session = Depends(join_session), admin: Student = Depends(verify_admin)):
    existing_menu = session.query(Menu).filter(Menu.date == menu_data.date).first()
    if existing_menu:
        existing_menu.main_course = menu_data.main_dish
        existing_menu.side_dish = menu_data.side_dish
        existing_menu.salad = menu_data.salad
        existing_menu.dessert = menu_data.dessert
    else:
        new_menu = Menu(
            date=menu_data.date,
            main_course=menu_data.main_dish,
            side_dish=menu_data.side_dish,
            salad=menu_data.salad,
            dessert=menu_data.dessert
        )
        session.add(new_menu)
    
    session.commit()
    return {"message": "Cardápio salvo com sucesso!"}

@menu_router.get("/all")
async def get_all_menus(session: Session = Depends(join_session), admin: Student = Depends(verify_admin)):
    menus = session.query(Menu).order_by(Menu.date.desc()).all()
    return menus

@menu_router.put("/{menu_id}")
async def update_menu(menu_id: int, menu_data: Menu_schema, session: Session = Depends(join_session), admin: Student = Depends(verify_admin)):
    menu_item = session.query(Menu).filter(Menu.id == menu_id).first()
    if not menu_item:
        raise HTTPException(status_code=404, detail="Cardápio não encontrado")
    
    # Verifica se a nova data já existe em outro cardápio
    if menu_item.date != menu_data.date:
        existing_date = session.query(Menu).filter(Menu.date == menu_data.date).first()
        if existing_date:
            raise HTTPException(status_code=400, detail="Já existe um cardápio para esta data.")
            
    menu_item.date = menu_data.date
    menu_item.main_course = menu_data.main_dish
    menu_item.side_dish = menu_data.side_dish
    menu_item.salad = menu_data.salad
    menu_item.dessert = menu_data.dessert
    
    session.commit()
    return {"message": "Cardápio atualizado com sucesso!"}

@menu_router.delete("/{menu_id}")
async def delete_menu(menu_id: int, session: Session = Depends(join_session), admin: Student = Depends(verify_admin)):
    menu_item = session.query(Menu).filter(Menu.id == menu_id).first()
    if not menu_item:
        raise HTTPException(status_code=404, detail="Cardápio não encontrado")
    
    session.delete(menu_item)
    session.commit()
    return {"message": "Cardápio apagado com sucesso!"}

@menu_router.get("/")
async def menu(session: Session = Depends(join_session), student: Student = Depends(verify_token)):
    today = date.today()
    weekday = today.weekday()

    # Calcula a data alvo: sempre o próximo dia útil
    if weekday == 4:  # sexta
        target_date = today + timedelta(days=3)
    elif weekday in [5, 6]:  # sábado ou domingo
        target_date = today + timedelta(days=(7 - weekday))
    else:
        target_date = today + timedelta(days=1)

    target_date_str = target_date.strftime("%Y-%m-%d")

    # Consulta o cardápio do dia alvo
    menu_item = session.query(Menu).filter(Menu.date == target_date_str).first()

    # Se não houver cardápio, retorna padrão
    if not menu_item:
        return {
            "date": target_date_str,
            "main_course": "Sem cardápio cadastrado",
            "side_dish": "",
            "salad": "",
            "dessert": "",
            "img": "static/images/default.jpg"
        }

    # Retorna os dados do menu
    return {
        "date": menu_item.date,
        "main_course": menu_item.main_course,
        "side_dish": menu_item.side_dish,
        "salad": menu_item.salad,
        "dessert": menu_item.dessert,
        "img": menu_item.img or "static/images/default.jpg"
    }
