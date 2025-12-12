from fastapi import Depends

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import update, insert
from typing import Optional, List, Annotated
from . import models, schemas
from .db_depends import get_session

session = Annotated[
    AsyncSession, Depends(get_session)
]  #Аннотация типа для зависимости сессии

async def create_operator(db: session, operator: schemas.OperatorCreate):
    """Создать оператора+"""
    db_operator = models.Operator(**operator.model_dump())
    db.add(db_operator)
    await db.commit()
    await db.refresh(db_operator)
    return db_operator

async def get_operators(db: session, skip: int = 0, limit: int = 100):
    """Получить список операторов+"""
    result = await db.execute(select(models.Operator).offset(skip).limit(limit))
    return result.scalars().all()

async def update_operator(db: AsyncSession, operator_id: int, operator: schemas.OperatorUpdate):
    """Обновить данные оператора +"""
    # Проверяем существование оператора
    result = await db.execute(select(models.Operator).where(models.Operator.id == operator_id))
    db_operator = result.scalar_one_or_none()
    if not db_operator:
        raise ValueError(f"Оператор с ID {operator_id} не найден")

    # Обновляем данные оператора
    await db.execute(
        update(models.Operator)
        .where(models.Operator.id == operator_id)
        .values(**operator.model_dump(exclude_unset=True))
    )

    # Получаем обновленные данные оператора
    result = await db.execute(select(models.Operator).where(models.Operator.id == operator_id))
    updated_operator = result.scalar_one()
    await db.commit()

    return updated_operator

async def create_source(db: session, source: schemas.SourceCreate):
    """Создать источник+"""
    db_source = models.Source(**source.model_dump())
    db.add(db_source)
    await db.commit()
    await db.refresh(db_source)
    return db_source

async def get_sources(db: session, skip: int = 0, limit: int = 100):
    """Получить список источников +"""
    result = await db.execute(select(models.Source).offset(skip).limit(limit))
    return result.scalars().all()

async def add_operator_to_source(db: session, source_id: int, operator_weight: schemas.OperatorWeightCreate):
    """Добавить оператора к источнику с указанием веса+"""
    # Проверяем существование оператора и источника
    operator = await db.execute(select(models.Operator).where(models.Operator.id == operator_weight.operator_id))
    operator = operator.scalar_one_or_none()
    if not operator:
        raise ValueError("Оператор не найден")

    source = await db.execute(select(models.Source).where(models.Source.id == source_id))
    source = source.scalar_one_or_none()
    if not source:
        raise ValueError("Источник не найден")

    # Проверяем существование связи
    result = await db.execute(
        select(models.operator_source_association)
        .where(
            models.operator_source_association.c.operator_id == operator_weight.operator_id,
            models.operator_source_association.c.source_id == source_id
        )
    )
    existing = result.one_or_none()

    if existing:
        # Обновляем вес, если связь уже существует
        await db.execute(
            update(models.operator_source_association)
            .where(
                models.operator_source_association.c.operator_id == operator_weight.operator_id,
                models.operator_source_association.c.source_id == source_id
            )
            .values(weight=operator_weight.weight)
        )
    else:
        # Создаем новую связь
        stmt = insert(models.operator_source_association).values(
            operator_id=operator_weight.operator_id,
            source_id=source_id,
            weight=operator_weight.weight
        )
        await db.execute(stmt)

    await db.commit()
    return schemas.SourceOperatorWeight(
        operator_id=operator_weight.operator_id,
        source_id=source_id,
        weight=operator_weight.weight,
        operator=operator
    )

async def get_source_operators(db: session, source_id: int):
    """Получить список операторов для источника с их весами+"""
    result = await db.execute(
        select(
            models.operator_source_association.c.operator_id,
            models.operator_source_association.c.weight
        )
        .where(models.operator_source_association.c.source_id == source_id)
    )
    operators_weights = result.all()

    operators = []
    for op_id, weight in operators_weights:
        operator = await db.execute(select(models.Operator).where(models.Operator.id == op_id))
        operator = operator.scalar_one()
        operators.append(schemas.SourceOperatorWeight(
            operator_id=op_id,
            source_id=source_id,
            weight=weight,
            operator=operator
        ))

    return operators

async def get_lead_by_external_id(db: session, external_id: str):
    """Найти лида по внешнему идентификатору"""
    result = await db.execute(select(models.Lead).where(models.Lead.external_id == external_id))
    return result.scalar_one_or_none()

async def create_lead(db: session, lead: schemas.LeadCreate):
    """Создать лида"""
    db_lead = models.Lead(**lead.model_dump())
    db.add(db_lead)
    await db.commit()
    await db.refresh(db_lead)
    return db_lead

async def create_contact(
    db: session,
    contact: schemas.ContactCreate,
    operator_id: Optional[int]
) -> models.Contact:
    """Создать обращение"""
    # Получаем лид по external_id или создаём новый
    lead = await get_lead_by_external_id(db, contact.lead_external_id)
    if not lead:
        lead = await create_lead(
            db, schemas.LeadCreate(external_id=contact.lead_external_id)
        )

    # Создаём контакт с явным указанием lead_external_id
    db_contact = models.Contact(
        lead_id=lead.id,
        source_id=contact.source_id,
        operator_id=operator_id,
        lead_external_id=contact.lead_external_id  # ← сохраняем в БД
    )

    db.add(db_contact)
    await db.commit()
    await db.refresh(db_contact)
    return db_contact
async def get_leads_with_contacts(db: session, skip: int = 0, limit: int = 100):
    """Получить список лидов с их обращениями+"""
    result = await db.execute(select(models.Lead).offset(skip).limit(limit))
    leads = result.scalars().all()

    leads_with_contacts = []
    for lead in leads:
        contacts_result = await db.execute(select(models.Contact).where(models.Contact.lead_id == lead.id))
        contacts = contacts_result.scalars().all()
        leads_with_contacts.append(schemas.LeadWithContacts(
            id=lead.id,
            external_id=lead.external_id,
            contacts=contacts
        ))

    return leads_with_contacts

async def get_operator_stats(db: session, operator_id: int):
    """Получить статистику по оператору+"""
    operator = await db.execute(select(models.Operator).where(models.Operator.id == operator_id))
    operator = operator.scalar_one_or_none()
    if not operator:
        raise ValueError("Оператор не найден")

    contacts_result = await db.execute(select(models.Contact).where(models.Contact.operator_id == operator_id))
    contacts = contacts_result.scalars().all()

    return schemas.OperatorStats(
        operator=operator,
        contacts_count=len(contacts),
        current_load=operator.current_load,
        max_load=operator.max_load
    )
