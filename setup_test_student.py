import os
from sqlalchemy.orm import sessionmaker
from models import db, Student, Marking
from datetime import date

Session = sessionmaker(bind=db)
session = Session()

# Check if student exists
ra_test = 9788598078304
student = session.query(Student).filter(Student.ra == ra_test).first()

if not student:
    student = Student(
        name="Aluno Teste Leitor",
        ra=ra_test,
        email="teste.leitor@example.com",
        password="123",
        active=True,
        admin=False
    )
    session.add(student)
    session.commit()
    print(f"Student created with RA {ra_test} and ID {student.id}")
else:
    print(f"Student already exists with ID {student.id}")

# Create a marking for today
today = date.today().isoformat()
marking = session.query(Marking).filter(
    Marking.student == student.id,
    Marking.date == today
).first()

if not marking:
    marking = Marking(
        student=student.id,
        date=today,
        presence=True,
        consumed=False
    )
    session.add(marking)
    session.commit()
    print(f"Marking created for {today} (presence=True, consumed=False)")
else:
    marking.presence = True
    marking.consumed = False
    session.add(marking)
    session.commit()
    print(f"Marking updated for {today} (presence=True, consumed=False)")

print("Success!")
