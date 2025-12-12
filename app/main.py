import uvicorn

from typing import Annotated, Optional

from typing import List

from fastapi import FastAPI, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from .database import engine, Base
from .db_depends import get_session
from . import crud, models, schemas, services


app = FastAPI()

session = Annotated[
    AsyncSession, Depends(get_session)
]  #Аннотация типа для зависимости сессии


# Управление операторами
@app.post("/operators/", response_model=schemas.Operator)
async def create_operator(operator: schemas.OperatorCreate, db: session):
    """Создать нового оператора"""
    return await crud.create_operator(db, operator)

@app.get("/operators/", response_model=List[schemas.Operator])
async def read_operators(db: session, skip: int = 0, limit: int = 100):
    """Получить список операторов с пагинацией"""
    return await crud.get_operators(db, skip, limit)

@app.patch("/operators/{operator_id}", response_model=schemas.Operator)
async def update_operator(operator_id: int, operator: schemas.OperatorUpdate, db: session):
    """Обновить данные оператора"""
    return await crud.update_operator(db, operator_id, operator)

# Управление источниками
@app.post("/sources/", response_model=schemas.Source)
async def create_source(source: schemas.SourceCreate, db: session):
    """Создать новый источник"""
    return await crud.create_source(db, source)

@app.get("/sources/", response_model=List[schemas.Source])
async def read_sources(db: session, skip: int = 0, limit: int = 100):
    """Получить список источников с пагинацией"""
    return await crud.get_sources(db, skip, limit)

# Настройка распределения по источникам
@app.post("/sources/{source_id}/operators/", response_model=schemas.SourceOperatorWeight)
async def add_operator_to_source(
    source_id: int,
    operator_weight: schemas.OperatorWeightCreate,
    db: session
):
    """Добавить оператора к источнику с указанием веса"""
    return await crud.add_operator_to_source(db, source_id, operator_weight)

@app.get("/sources/{source_id}/operators/", response_model=List[schemas.SourceOperatorWeight])
async def get_source_operators(source_id: int, db: session):
    """Получить список операторов для источника с их весами"""
    return await crud.get_source_operators(db, source_id)

# Регистрация обращения
@app.post("/contacts/", response_model=schemas.Contact)
async def create_contact(contact: schemas.ContactCreate, db: session):
    """Создать новое обращение и распределить его между операторами"""
    return await services.distribute_contact(db, contact)

@app.post("/leads/", response_model=schemas.Lead)
async def create_lead_handler(lead: schemas.LeadCreate, db: session):
    """Создать лида через API"""
    return await crud.create_lead(db, lead)

@app.get("/leads/external/{external_id}", response_model=Optional[schemas.Lead])
async def get_lead_by_external_id_handler(external_id: str, db: Annotated[AsyncSession, Depends(get_session)]):
    """Найти лида по внешнему ID через API"""
    return await crud.get_lead_by_external_id(db, external_id)

# Просмотр состояния
@app.get("/leads/", response_model=List[schemas.LeadWithContacts])
async def read_leads(db: session, skip: int = 0, limit: int = 100):
    """Получить список лидов с их обращениями"""
    return await crud.get_leads_with_contacts(db, skip, limit)

@app.get("/operators/{operator_id}/stats/", response_model=schemas.OperatorStats)
async def get_operator_stats(operator_id: int, db: session):
    """Получить статистику по оператору """
    return await crud.get_operator_stats(db, operator_id)


