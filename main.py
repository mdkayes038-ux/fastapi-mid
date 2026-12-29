
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Annotated, Optional
from datetime import date as Date
import models
from models import TRANSACTIONS
from database import engine, SessionLocal
from fastapi.responses import JSONResponse
from router import auth
from router.auth import get_current_user

app = FastAPI()

models.Base.metadata.create_all(bind=engine)

app.include_router(auth.router)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_depend= Annotated[Session, Depends(get_db)]
user_depend= Annotated[ dict, Depends(get_current_user)]

class TransactionCreate(BaseModel):
    title: str
    amount: float = Field(gt=0)
    type: str
    category: str
    date: Date

class TransactionUpdate(BaseModel):
    title: Optional[str] = Field(default=None)
    amount: Optional[float] = Field(default=None, gt=0)
    type: Optional[str] = Field(default=None)
    category: Optional[str] = Field(default=None)
    date: Optional[Date] = Field(default=None)



@app.post('/transactions')
def create_transaction(user: user_depend,db: db_depend,new_transaction: TransactionCreate):
    if user is None:
        raise HTTPException(status_code=401,detail='Failed Authentication')

    transaction_models = TRANSACTIONS(**new_transaction.model_dump(),owner_id=user.get('id'))
    db.add(transaction_models)
    db.commit()

    return JSONResponse(status_code=201,content={
            "id": transaction_models.id,
            "title": transaction_models.title,
            "amount": transaction_models.amount,
            "type": transaction_models.type,
            "category": transaction_models.category,
            "date": str(transaction_models.date),
            "owner_id": transaction_models.owner_id})


@app.get('/transactions')
def read_transactions(user: user_depend,db: db_depend):
    if user is None:
        raise HTTPException(status_code=401,detail='Failed Authentication')

    return db.query(TRANSACTIONS).filter(TRANSACTIONS.owner_id == user.get('id')).all()


@app.get('/transactions/filter')
def filter_transaction(db:db_depend,user:user_depend,type: str = Query(None, description="Filter by transaction type: income or expense"),category: str = Query(None, description="Filter by transaction category"),minimum_amount: float = Query(None, description="Minimum transaction amount"),maximum_amount: float = Query(None, description="Maximum transaction amount")):
    if user is None:
        raise HTTPException(status_code=401,detail='Failed Authentication')


    if(minimum_amount is not None and maximum_amount is not None and minimum_amount > maximum_amount):
        raise HTTPException(status_code=400,detail='Minimum amount cannot exceed maximum amount')

    query = db.query(TRANSACTIONS).filter( TRANSACTIONS.owner_id == user.get('id'))

    if type is not None:
        query = query.filter(TRANSACTIONS.type == type)

    if category is not None:
        query = query.filter(TRANSACTIONS.category == category)

    if minimum_amount is not None:
        query = query.filter(TRANSACTIONS.amount >= minimum_amount)

    if maximum_amount is not None:
        query = query.filter(TRANSACTIONS.amount <= maximum_amount)

    return query.all()



@app.get('/transactions/{transaction_id}')
def read_specific_transactions(user:user_depend,db:db_depend,transaction_id:int):
    if user is None:
        raise HTTPException(status_code=401,detail="Failed Authentication")
    specific_transactions=db.query(TRANSACTIONS).filter(TRANSACTIONS.owner_id==user.get('id')).filter(TRANSACTIONS.id==transaction_id).first()
    if specific_transactions is not None:
        return specific_transactions
    else:
        raise HTTPException(status_code=404,detail='Transaction Not Found')


@app.put('/transactions/{transaction_id}')
def update_transaction(user:user_depend,db:db_depend,transaction_id:int,update_transaction:TransactionUpdate):
    if user is None:
        raise HTTPException(status_code=401,detail='Failed Authentication')
    transaction=db.query(TRANSACTIONS).filter(TRANSACTIONS.owner_id==user.get('id')).filter(TRANSACTIONS.id==transaction_id).first()
    if transaction is None:
        raise HTTPException(status_code=404,detail='Transaction Not Found')
    update_data=update_transaction.model_dump(exclude_unset=True)

    for key,value in update_data.items():
        setattr(transaction,key,value)

    db.commit()
    

@app.delete('/transactions/{transaction_id}')
def delete_transaction(user:user_depend,db:db_depend,transaction_id:int):
    if user is None:
        raise HTTPException(status_code=401,detail='Failed Authentication')
    transaction=db.query(TRANSACTIONS).filter(TRANSACTIONS.owner_id==user.get('id')).filter(TRANSACTIONS.id == transaction_id).first()
    if transaction is None:
        raise HTTPException(status_code=404,detail='Transaction Not Found')
    db.delete(transaction)
    db.commit()
    return JSONResponse(status_code=200,content={'message':'Transaction Deleted Successfully'})
