"""Database operations and management."""

import logging
from typing import List, Optional
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from src.models import Base, Task, Idea, Question, RecurringTask, TaskCategory, TaskPriority, RecurrenceFrequency

logger = logging.getLogger(__name__)


class Database:
    """Database manager for BrainHub."""

    def __init__(self, db_path: str = "brainhub.db"):
        """Initialize database.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.engine = create_engine(f"sqlite:///{db_path}")
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)
        logger.info(f"Database initialized: {db_path}")

    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()

    # ==================== TASK OPERATIONS ====================

    def add_task(
        self,
        user_id: int,
        description: str,
        category: TaskCategory,
        deadline: Optional[date] = None,
        priority: TaskPriority = TaskPriority.NORMAL,
    ) -> Task:
        """Add a new task."""
        session = self.get_session()
        try:
            task = Task(
                user_id=user_id,
                description=description,
                category=category,
                deadline=deadline,
                priority=priority,
            )
            session.add(task)
            session.commit()
            logger.info(f"Task added: {task.id}")
            return task
        finally:
            session.close()

    def get_tasks_by_date(self, user_id: int, target_date: date) -> List[Task]:
        """Get all tasks for a specific date."""
        session = self.get_session()
        try:
            tasks = session.query(Task).filter(
                Task.user_id == user_id,
                Task.deadline == target_date,
                Task.is_completed == False,
            ).all()
            return tasks
        finally:
            session.close()

    def get_tasks_by_date_range(self, user_id: int, start_date: date, end_date: date) -> List[Task]:
        """Get all tasks within a date range."""
        session = self.get_session()
        try:
            tasks = session.query(Task).filter(
                Task.user_id == user_id,
                Task.deadline >= start_date,
                Task.deadline <= end_date,
                Task.is_completed == False,
            ).order_by(Task.deadline).all()
            return tasks
        finally:
            session.close()

    def get_today_tasks(self, user_id: int, timezone_offset: int = 4) -> List[Task]:
        """Get tasks for today."""
        # Calculate today in user's timezone
        utc_now = datetime.utcnow()
        today = (utc_now + timedelta(hours=timezone_offset)).date()
        return self.get_tasks_by_date(user_id, today)

    def get_tomorrow_tasks(self, user_id: int, timezone_offset: int = 4) -> List[Task]:
        """Get tasks for tomorrow."""
        utc_now = datetime.utcnow()
        today = (utc_now + timedelta(hours=timezone_offset)).date()
        tomorrow = today + timedelta(days=1)
        return self.get_tasks_by_date(user_id, tomorrow)

    def get_week_tasks(self, user_id: int, timezone_offset: int = 4) -> List[Task]:
        """Get tasks for the week."""
        utc_now = datetime.utcnow()
        today = (utc_now + timedelta(hours=timezone_offset)).date()
        end_of_week = today + timedelta(days=7)
        return self.get_tasks_by_date_range(user_id, today, end_of_week)

    def get_month_tasks(self, user_id: int, timezone_offset: int = 4) -> List[Task]:
        """Get tasks for the month."""
        utc_now = datetime.utcnow()
        today = (utc_now + timedelta(hours=timezone_offset)).date()
        end_of_month = today + timedelta(days=30)
        return self.get_tasks_by_date_range(user_id, today, end_of_month)

    def complete_task(self, task_id: int) -> bool:
        """Mark task as completed."""
        session = self.get_session()
        try:
            task = session.query(Task).filter(Task.id == task_id).first()
            if task:
                task.is_completed = True
                session.commit()
                return True
            return False
        finally:
            session.close()

    def delete_task(self, task_id: int) -> bool:
        """Delete a task."""
        session = self.get_session()
        try:
            task = session.query(Task).filter(Task.id == task_id).first()
            if task:
                session.delete(task)
                session.commit()
                return True
            return False
        finally:
            session.close()

    def update_task_deadline(self, task_id: int, new_deadline: date) -> bool:
        """Update task deadline."""
        session = self.get_session()
        try:
            task = session.query(Task).filter(Task.id == task_id).first()
            if task:
                task.deadline = new_deadline
                session.commit()
                return True
            return False
        finally:
            session.close()

    def update_task_priority(self, task_id: int, new_priority: TaskPriority) -> bool:
        """Update task priority."""
        session = self.get_session()
        try:
            task = session.query(Task).filter(Task.id == task_id).first()
            if task:
                task.priority = new_priority
                session.commit()
                return True
            return False
        finally:
            session.close()

    # ==================== IDEA OPERATIONS ====================

    def add_idea(self, user_id: int, description: str) -> Idea:
        """Add a new idea."""
        session = self.get_session()
        try:
            idea = Idea(user_id=user_id, description=description)
            session.add(idea)
            session.commit()
            logger.info(f"Idea added: {idea.id}")
            return idea
        finally:
            session.close()

    def get_all_ideas(self, user_id: int) -> List[Idea]:
        """Get all ideas for a user."""
        session = self.get_session()
        try:
            ideas = session.query(Idea).filter(Idea.user_id == user_id).order_by(Idea.created_at.desc()).all()
            return ideas
        finally:
            session.close()

    def get_latest_ideas(self, user_id: int, limit: int = 10) -> List[Idea]:
        """Get latest ideas."""
        session = self.get_session()
        try:
            ideas = session.query(Idea).filter(Idea.user_id == user_id).order_by(Idea.created_at.desc()).limit(limit).all()
            return ideas
        finally:
            session.close()

    def get_random_ideas(self, user_id: int, count: int = 5) -> List[Idea]:
        """Get random ideas."""
        session = self.get_session()
        try:
            ideas = session.query(Idea).filter(Idea.user_id == user_id).order_by("RANDOM()").limit(count).all()
            return ideas
        finally:
            session.close()

    def delete_idea(self, idea_id: int) -> bool:
        """Delete an idea."""
        session = self.get_session()
        try:
            idea = session.query(Idea).filter(Idea.id == idea_id).first()
            if idea:
                session.delete(idea)
                session.commit()
                return True
            return False
        finally:
            session.close()

    def update_idea(self, idea_id: int, description: str) -> bool:
        """Update an idea."""
        session = self.get_session()
        try:
            idea = session.query(Idea).filter(Idea.id == idea_id).first()
            if idea:
                idea.description = description
                session.commit()
                return True
            return False
        finally:
            session.close()

    # ==================== QUESTION OPERATIONS ====================

    def add_question(self, user_id: int, question: str, answer: Optional[str] = None) -> Question:
        """Add a new question."""
        session = self.get_session()
        try:
            q = Question(
                user_id=user_id,
                question=question,
                answer=answer,
                answered_at=datetime.utcnow() if answer else None,
            )
            session.add(q)
            session.commit()
            logger.info(f"Question added: {q.id}")
            return q
        finally:
            session.close()

    def set_question_satisfaction(self, question_id: int, is_satisfied: bool) -> bool:
        """Set whether the answer satisfied the user."""
        session = self.get_session()
        try:
            q = session.query(Question).filter(Question.id == question_id).first()
            if q:
                q.is_satisfied = is_satisfied
                session.commit()
                return True
            return False
        finally:
            session.close()

    def get_all_questions(self, user_id: int) -> List[Question]:
        """Get all questions for a user."""
        session = self.get_session()
        try:
            questions = session.query(Question).filter(Question.user_id == user_id).order_by(Question.created_at.desc()).all()
            return questions
        finally:
            session.close()

    def get_unanswered_questions(self, user_id: int) -> List[Question]:
        """Get all unsatisfactory questions (is_satisfied = False)."""
        session = self.get_session()
        try:
            questions = session.query(Question).filter(
                Question.user_id == user_id,
                Question.is_satisfied == False,
            ).order_by(Question.created_at.desc()).all()
            return questions
        finally:
            session.close()

    # ==================== RECURRING TASK OPERATIONS ====================

    def add_recurring_task(
        self,
        user_id: int,
        description: str,
        category: TaskCategory,
        frequency: RecurrenceFrequency,
        priority: TaskPriority = TaskPriority.NORMAL,
    ) -> RecurringTask:
        """Add a recurring task template."""
        session = self.get_session()
        try:
            recurring_task = RecurringTask(
                user_id=user_id,
                description=description,
                category=category,
                frequency=frequency,
                priority=priority,
            )
            session.add(recurring_task)
            session.commit()
            logger.info(f"Recurring task added: {recurring_task.id}")
            return recurring_task
        finally:
            session.close()

    def get_recurring_tasks(self, user_id: int) -> List[RecurringTask]:
        """Get all active recurring tasks for a user."""
        session = self.get_session()
        try:
            tasks = session.query(RecurringTask).filter(
                RecurringTask.user_id == user_id,
                RecurringTask.is_active == True,
            ).all()
            return tasks
        finally:
            session.close()

    def deactivate_recurring_task(self, recurring_task_id: int) -> bool:
        """Deactivate a recurring task."""
        session = self.get_session()
        try:
            task = session.query(RecurringTask).filter(RecurringTask.id == recurring_task_id).first()
            if task:
                task.is_active = False
                session.commit()
                return True
            return False
        finally:
            session.close()
