"""Database models for BrainHub."""

from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Date, Boolean, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import enum

Base = declarative_base()


class TaskCategory(str, enum.Enum):
    """Task categories."""
    HOUSEHOLD = "Быт"
    WORK = "Работа"
    EDUCATION = "Учеба"
    SELF_DEVELOPMENT = "Саморазвитие"
    HEALTH = "Здоровье"
    BEAUTY = "Красота"
    RELATIONSHIPS = "Отношения"


class TaskPriority(str, enum.Enum):
    """Task priority levels."""
    URGENT = "Срочно"
    NORMAL = "Обычная"


class TaskType(str, enum.Enum):
    """Task types."""
    TASK = "Задача"
    IDEA = "Идея"
    QUESTION = "Вопрос"


class RecurrenceFrequency(str, enum.Enum):
    """Recurrence frequency for recurring tasks."""
    DAILY = "каждый день"
    WEEKLY = "каждую неделю"
    BIWEEKLY = "раз в две недели"
    MONTHLY = "каждый месяц"
    YEARLY = "каждый год"


class Task(Base):
    """Task model."""
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    description = Column(Text, nullable=False)
    category = Column(Enum(TaskCategory), nullable=False)
    deadline = Column(Date, nullable=True)
    priority = Column(Enum(TaskPriority), default=TaskPriority.NORMAL)
    is_completed = Column(Boolean, default=False)
    is_recurring = Column(Boolean, default=False)
    recurring_task_id = Column(Integer, nullable=True)  # Link to recurring task template
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Task(id={self.id}, user_id={self.user_id}, description={self.description[:50]})>"


class RecurringTask(Base):
    """Recurring task template."""
    __tablename__ = "recurring_tasks"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    description = Column(Text, nullable=False)
    category = Column(Enum(TaskCategory), nullable=False)
    priority = Column(Enum(TaskPriority), default=TaskPriority.NORMAL)
    frequency = Column(Enum(RecurrenceFrequency), nullable=False)
    is_active = Column(Boolean, default=True)
    last_generated = Column(Date, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<RecurringTask(id={self.id}, user_id={self.user_id}, frequency={self.frequency})>"


class Idea(Base):
    """Idea model."""
    __tablename__ = "ideas"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    description = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<Idea(id={self.id}, user_id={self.user_id}, description={self.description[:50]})>"


class Question(Base):
    """Question model."""
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    is_satisfied = Column(Boolean, nullable=True)  # True = satisfied, False = not satisfied, None = not answered
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    answered_at = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<Question(id={self.id}, user_id={self.user_id}, is_satisfied={self.is_satisfied})>"
