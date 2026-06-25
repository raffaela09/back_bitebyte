from fastapi import APIRouter, Body, Depends, HTTPException
from models import Student
from dependencies import join_session, verify_token
from main import bcrypt_context, ALGORITHM, ACESS_TOKEN_EXPIRE_MINUTES, SECRET_KEY
from schemas import Student_schema, Login_schema, RefreshTokenSchema
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from datetime import datetime, timedelta, timezone
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
import requests

# --- SCHEMA ADICIONAL (Para login com RA) ---
class RALoginSchema(BaseModel):
    ra: str
# --------------------------------------------------

auth_router = APIRouter(prefix="/auth", tags=["auth"]) 

# --- FUNÇÕES AUXILIARES ---

def create_token(id_student, duration_token=timedelta(minutes=ACESS_TOKEN_EXPIRE_MINUTES)):
    now = datetime.now(timezone.utc)
    expiration_date = now + duration_token

    dict_info = {
        "sub": str(id_student),
        "iat": now,
        "exp": expiration_date
    }

    encoded_jwt = jwt.encode(dict_info, SECRET_KEY, ALGORITHM)
    return encoded_jwt

def authenticate_student(email: str, password: str, session: Session = Depends(join_session)):
    student = session.query(Student).filter(Student.email== email).first() 
    if not student:
        return False
    elif not bcrypt_context.verify(password, student.password):
        return False
    return student

# --- ROTAS ---

@auth_router.get("/")
async def home():   
    """
    Rota padrão de teste
    """
    return {"mensagem": "vc acessou a rota padrao de autenticacao", "autenticado": False}

@auth_router.post("/register")
async def register(student_schema: Student_schema, session: Session = Depends(join_session)):
    student = session.query(Student).filter(Student.email == student_schema.email).first()
    if student:
        raise HTTPException(status_code=400, detail="E-mail do usuário já cadastrado.") 
    else:
        encrypted_password = bcrypt_context.hash(student_schema.password) 
        new_student = Student(
            name=student_schema.name, 
            ra=student_schema.ra, 
            email=student_schema.email, 
            password=encrypted_password, 
            active=student_schema.active, 
            admin=student_schema.admin
        )
        session.add(new_student)
        session.commit()
        return {"mensagem": "Usuário cadastrado com sucesso."}

@auth_router.post("/login")
async def login(login_schema: Login_schema, session: Session = Depends(join_session)):
    student = authenticate_student(login_schema.email, login_schema.password, session)
    if not student:
        raise HTTPException(status_code=400, detail="Usuário não encontrado ou credencias inválidas.")
    else:
        access_token = create_token(student.id) 
        refresh_token = create_token(student.id, duration_token=timedelta(days=7)) 
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer"
        }

# === NOVA ROTA: LOGIN APENAS COM RA ===
@auth_router.post("/login-ra-only")
async def login_ra_only(data: RALoginSchema, session: Session = Depends(join_session)):
    # 1. Verifica se o usuário já existe
    student = session.query(Student).filter(Student.ra == data.ra).first()
    
    is_new = False

    # 2. Se NÃO existir, cria automaticamente
    if not student:
        is_new = True
        student = Student(
            name="Novo Usuário", 
            ra=data.ra,            
            email=f"{data.ra}@ifsp.edu.br",
            password="",        
            active=True,
            admin=False
        )
        session.add(student)
        session.commit()
        session.refresh(student) # Garante que temos o ID

    # 3. Gera tokens
    access_token = create_token(student.id)
    refresh_token = create_token(student.id, duration_token=timedelta(days=7))

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer",
        "user": {
            "id": student.id,
            "ra": student.ra,
            "is_new": is_new
        }
    }

@auth_router.post("/login-form")
async def login_form(data_form: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(join_session)):
    student = authenticate_student(data_form.username, data_form.password, session)
    if not student:
        raise HTTPException(status_code=400, detail="Usuário não encontrado ou credencias inválidas.")
    else:
        access_token = create_token(student.id) 
        return {
            "access_token": access_token,
            "token_type": "Bearer"
        }

@auth_router.post("/refresh")
def refresh_token(data: RefreshTokenSchema, session: Session = Depends(join_session)):
    try:
        payload = jwt.decode(data.refresh_token, SECRET_KEY, ALGORITHM)
        user_id = int(payload.get("sub"))
    except JWTError:
        raise HTTPException(status_code=401, detail="Refresh token inválido ou expirado")
    
    student = session.query(Student).filter(Student.id == user_id).first()
    if not student:
        raise HTTPException(status_code=401, detail="Usuário não encontrado")
    
    access_token = create_token(student.id)
    return {
        "access_token": access_token,
        "token_type": "Bearer"
    }
