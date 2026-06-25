from sqlalchemy.orm import sessionmaker
from models import db, Marking, Student
from datetime import date, timedelta

def force_markings_to_today():
    SessionLocal = sessionmaker(bind=db)
    session = SessionLocal()
    today_str = date.today().isoformat()
    tomorrow_str = (date.today() + timedelta(days=1)).isoformat()
    
    # Busca todas as marcações de amanhã
    markings_tomorrow = session.query(Marking).filter(Marking.date == tomorrow_str).all()
    
    count = 0
    for m in markings_tomorrow:
        # Verifica se já existe uma marcação para hoje para não dar conflito
        existing_today = session.query(Marking).filter(Marking.student == m.student, Marking.date == today_str).first()
        
        if existing_today:
            # Sobrescreve a de hoje com o status de amanhã
            existing_today.presence = m.presence
            existing_today.consumed = False # Reseta consumo para teste
        else:
            # Muda a data da de amanhã para hoje
            m.date = today_str
            m.consumed = False
        count += 1
        
    session.commit()
    session.close()
    
    print(f"Sucesso! {count} reservas que eram para amanhã foram movidas para HOJE.")
    print("Agora você pode testar o Leitor de RA no Painel Admin Web!")

if __name__ == "__main__":
    force_markings_to_today()
