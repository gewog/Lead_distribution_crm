import random
from typing import Annotated

from fastapi import Depends

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import Optional
from . import models, schemas, crud
from .db_depends import get_session

session = Annotated[
    AsyncSession, Depends(get_session)
]  #Аннотация типа для зависимости сессии


async def distribute_contact(db: session, contact: schemas.ContactCreate) -> schemas.Contact:
    """
    Распределить обращение между операторами с учётом весов и лимитов.
    Возвращает созданное обращение.
    Если подходящих операторов нет, создается обращение без оператора.
    """
    source = await db.execute(select(models.Source).where(models.Source.id == contact.source_id))
    source = source.scalar_one_or_none()
    if not source:
        raise ValueError("Источник не найден")

    # Получаем операторов для данного источника с их весами
    result = await db.execute(
        select(
            models.operator_source_association.c.operator_id,
            models.operator_source_association.c.weight
        )
        .where(models.operator_source_association.c.source_id == contact.source_id)
    )
    operators_weights = result.all()

    # Получаем информацию об операторах и фильтруем доступных
    available_operators = []
    for op_id, weight in operators_weights:
        operator = await db.execute(select(models.Operator).where(models.Operator.id == op_id))
        operator = operator.scalar_one_or_none()
        if operator and operator.is_active and operator.current_load < operator.max_load:
            available_operators.append((operator, weight))

    if not available_operators:
        # Если нет доступных операторов, создаём обращение без оператора
        return await crud.create_contact(db, contact, None)

    # Выбираем оператора с учётом весов
    operators, weights = zip(*available_operators)
    total_weight = sum(weights)
    normalized_weights = [w / total_weight for w in weights]

    chosen_operator = random.choices(operators, weights=normalized_weights, k=1)[0]
    chosen_operator.current_load += 1
    await db.commit()

    return await crud.create_contact(db, contact, chosen_operator.id)
