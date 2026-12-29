from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from datetime import timedelta, datetime, timezone
from typing import Annotated
from database import SessionLocal
from models import USER
from fastapi.responses import JSONResponse
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from jose import jwt
from typing import Optional

router= APIRouter()
bcrypt_context=CryptContext(schemes=['bcrypt'],deprecated='auto')
OAuth2_bearer=OAuth2PasswordBearer(tokenUrl='/auth/login')

SECRET_KEY='ffe3c82dca89046a97485f383d96f66289292a7578b23617682ab2eba3a33e68'
ALGORITHM = 'HS256' 

class Register_User(BaseModel):
    username:str
    email:str
    password:str


def authenticate_user(username,password,db):
    user=db.query(USER).filter(USER.username==username).first()
    if user is None:
        return False
    if bcrypt_context.verify(password, user.hashed_password):
        return user
    return False

def create_access_token(username: str, user_id: int, expires_delta: timedelta):
    encode = {'sub': username, 'id': user_id}
    expires = datetime.now(timezone.utc) + expires_delta
    encode.update({'exp': expires})
    return jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: Annotated[str, Depends(OAuth2_bearer)]):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get('sub')
        user_id: int = payload.get('id')
        if username is None or user_id is None:
            raise HTTPException(status_code=401, detail='User not found')
        return {'username': username, 'id': user_id}
    except:
        raise HTTPException(status_code=401, detail='User not found')


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_depend = Annotated[Session, Depends(get_db)]
user_depend=Annotated[dict,Depends(get_current_user)]

@router.post('/auth/register')
def user_registration(db:db_depend,new_user:Register_User):
    user_model=USER(
        username = new_user.username,
        email = new_user.email,
        hashed_password = bcrypt_context.hash(new_user.password)
    )
    db.add(user_model)
    db.commit()

    return JSONResponse(status_code=201,content={
                "username": user_model.username,
                "email":user_model.email
            })


@router.post('/auth/login')
def user_login(db:db_depend,from_data: Annotated[OAuth2PasswordRequestForm,Depends()]):

    user=authenticate_user(from_data.username,from_data.password,db)

    if not user:
        raise HTTPException(status_code=401,detail='Failed Authentication')
    
    token=create_access_token(user.username,user.id,timedelta(minutes=30))

    return {'access_token':token,'token_type':'bearer'}