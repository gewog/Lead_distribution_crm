from typing import List, Optional
from sqlalchemy import Integer, String, Boolean, ForeignKey, Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

from typing import List, Optional
from sqlalchemy import Integer, String, Boolean, ForeignKey, Table, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship, DeclarativeBase


# Ассоциативная таблица для связи операторов и источников с весами
operator_source_association = Table(
    "operator_source_association",
    Base.metadata,
    Column("operator_id", Integer, ForeignKey("operators.id"), primary_key=True),
    Column("source_id", Integer, ForeignKey("sources.id"), primary_key=True),
    Column("weight", Integer, nullable=False)
)

class Operator(Base):
    """Модель оператора с учетом нагрузки и активности"""
    __tablename__ = "operators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    max_load: Mapped[int] = mapped_column(Integer, default=10)  # Максимальное количество активных обращений
    current_load: Mapped[int] = mapped_column(Integer, default=0)  # Текущая нагрузка

    sources: Mapped[List["Source"]] = relationship(
        "Source",
        secondary=operator_source_association,
        back_populates="operators"
    )

class Lead(Base):
    """Модель лида с уникальным внешним идентификатором"""
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    external_id: Mapped[str] = mapped_column(String(50), unique=True, index=True)  # Уникальный идентификатор лида

    contacts: Mapped[List["Contact"]] = relationship("Contact", back_populates="lead")

class Source(Base):
    """Модель источника (бота)"""
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, index=True)

    operators: Mapped[List["Operator"]] = relationship(
        "Operator",
        secondary=operator_source_association,
        back_populates="sources"
    )

class Contact(Base):
    """Модель обращения"""
    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lead_id: Mapped[int] = mapped_column(Integer, ForeignKey("leads.id"))
    source_id: Mapped[int] = mapped_column(Integer, ForeignKey("sources.id"))
    operator_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("operators.id"), nullable=True
    )
    lead_external_id: Mapped[str] = mapped_column(
        String,
        nullable=False,
        server_default=''  # ← значение по умолчанию для существующих строк
    )


    # Отношения
    lead: Mapped["Lead"] = relationship("Lead", back_populates="contacts")
    source: Mapped["Source"] = relationship("Source")
    operator: Mapped[Optional["Operator"]] = relationship("Operator")
