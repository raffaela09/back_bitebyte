from pydantic import BaseModel
from typing import Optional
#classes do pydantic - forca a tipagem do python
#o objetivo de utilizar isso eh deixar mais rapido 

class Student_schema(BaseModel):
    name: str
    ra: str
    email: str
    password: str
    active: Optional[bool] = True
    admin: Optional[bool] = False

    class Config:
        from_attributes = True
#-----------------------------------------------------------------------------

class Menu_schema(BaseModel):
    date: str
    main_dish: str
    side_dish: Optional[str] = None
    salad: Optional[str] = None
    dessert: Optional[str] = None

    class Config: 
        from_attributes = True #converte para json
#-----------------------------------------------------------------------------

class Marking_schema(BaseModel):
    student: Student_schema
    date: str
    presence: bool

    class Config:
        orm_mode = True  # 
#-----------------------------------------------------------------------------

class Login_schema(BaseModel):
    email: str
    password: str

    class Config:
        from_attributes = True
#-----------------------------------------------------------------------------

class RefreshTokenSchema(BaseModel):
    refresh_token: str
#-----------------------------------------------------------------------------

class MarkingRequest(BaseModel):
    presence: bool

#-----------------------------------------------------------------------------

class Validate_schema(BaseModel):
    ra: str
#-----------------------------------------------------------------------------

class SystemConfigSchema(BaseModel):
    start_hour: str
    end_hour: str

    class Config:
        from_attributes = True

class TodayHistorySchema(BaseModel):
    ra: str
    name: str
    consumed: bool
    presence: bool

    class Config:
        from_attributes = True
