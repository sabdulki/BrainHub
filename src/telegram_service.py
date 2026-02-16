"""Telegram Bot service for message handling and task management."""

import logging
from typing import Dict, Optional
from datetime import datetime, timedelta, date
from telegram import Update, Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
)

from src.config import Config
from src.database import Database
from src.llm_service import LLMService
from src.models import TaskCategory, TaskPriority, RecurrenceFrequency

logger = logging.getLogger(__name__)


class TelegramService:
    """Service for managing Telegram bot interactions."""

    def __init__(self, bot_token: str, openai_api_key: str, db_path: str = "brainhub.db"):
        """Initialize Telegram service.
        
        Args:
            bot_token: Telegram bot token from BotFather
            openai_api_key: OpenAI API key
            db_path: Path to SQLite database
        """
        self.bot_token = bot_token
        self.bot = Bot(token=bot_token)
        self.application: Optional[Application] = None
        self.db = Database(db_path)
        self.llm = LLMService(openai_api_key)
        
        # Store pending questions awaiting satisfaction feedback
        self.pending_questions: Dict[int, int] = {}  # {user_id: question_id}

    def run_polling(self) -> None:
        """Run the bot with blocking polling (sync wrapper)."""
        if not self.application:
            self.application = Application.builder().token(self.bot_token).build()
            self._register_handlers()
        
        logger.info("Starting Telegram bot polling...")
        self.application.run_polling()

    def _get_end_of_week_deadline(self, timezone_offset: int = 4) -> date:
        """Get end of the week (Sunday) deadline."""
        from datetime import datetime, timedelta
        utc_now = datetime.utcnow()
        today = (utc_now + timedelta(hours=timezone_offset)).date()
        
        # Find Sunday (day 4 of the week, where Monday is 0)
        days_until_sunday = (6 - today.weekday()) % 7
        if days_until_sunday == 0:
            # If today is Sunday, set for next Sunday
            days_until_sunday = 7
        
        return today + timedelta(days=days_until_sunday)

    def _register_handlers(self) -> None:
        """Register all message handlers."""
        if not self.application:
            raise RuntimeError("Application not initialized")
        
        # Command handlers
        self.application.add_handler(CommandHandler("start", self.handle_start))
        self.application.add_handler(CommandHandler("help", self.handle_help))
        self.application.add_handler(CommandHandler("tasks_today", self.handle_tasks_today))
        self.application.add_handler(CommandHandler("tasks_tomorrow", self.handle_tasks_tomorrow))
        self.application.add_handler(CommandHandler("tasks_week", self.handle_tasks_week))
        self.application.add_handler(CommandHandler("tasks_month", self.handle_tasks_month))
        self.application.add_handler(CommandHandler("ideas", self.handle_ideas_all))
        self.application.add_handler(CommandHandler("ideas_random", self.handle_ideas_random))
        self.application.add_handler(CommandHandler("ideas_latest", self.handle_ideas_latest))
        self.application.add_handler(CommandHandler("all_questions", self.handle_all_questions))
        self.application.add_handler(CommandHandler("unanswered_questions", self.handle_unanswered_questions))
        self.application.add_handler(CommandHandler("change_deadline", self.handle_change_deadline))
        self.application.add_handler(CommandHandler("change_priority", self.handle_change_priority))
        
        # Regular message handler
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Callback query handlers
        self.application.add_handler(CallbackQueryHandler(self.handle_satisfaction_feedback, pattern="^question_"))
        self.application.add_handler(CallbackQueryHandler(self.handle_task_confirmation, pattern="^task_confirm_"))
        self.application.add_handler(CallbackQueryHandler(self.handle_deadline_change, pattern="^deadline_"))
        self.application.add_handler(CallbackQueryHandler(self.handle_priority_change, pattern="^priority_"))
        self.application.add_handler(CallbackQueryHandler(self.handle_set_priority, pattern="^set_priority_"))
        self.application.add_handler(CallbackQueryHandler(self.handle_type_confirm, pattern="^type_confirm_"))
        self.application.add_handler(CallbackQueryHandler(self.handle_change_type, pattern="^change_type_"))
        self.application.add_handler(CallbackQueryHandler(self.handle_type_change_selection, pattern="^type_change_"))
        
        # Error handler
        self.application.add_error_handler(self.error_handler)

        logger.info("Telegram service initialized with all handlers")

    # ==================== COMMAND HANDLERS ====================

    async def handle_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /start command."""
        user = update.effective_user
        welcome_msg = f"Hi {user.first_name}! 👋\n\n{Config.WELCOME_MESSAGE}"
        
        await update.message.reply_text(welcome_msg)
        logger.info(f"User {user.id} started the bot")

    async def handle_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /help command."""
        help_text = (
            "📋 **Available Commands:**\n\n"
            "**Tasks:**\n"
            "/tasks_today - Today's tasks\n"
            "/tasks_tomorrow - Tomorrow's tasks\n"
            "/tasks_week - Tasks for this week\n"
            "/tasks_month - Tasks for this month\n\n"
            "**Ideas:**\n"
            "/ideas - View all ideas\n"
            "/ideas_random - Random 3-5 ideas\n"
            "/ideas_latest - Latest 5-10 ideas\n\n"
            "**Questions:**\n"
            "/all_questions - View all questions\n"
            "/unanswered_questions - Questions you found unsatisfactory\n\n"
            "**How to use:**\n"
            "Just send a message - I'll analyze it and save as task, idea, or question!"
        )
        
        await update.message.reply_text(help_text, parse_mode="Markdown")
        logger.info(f"User {update.effective_user.id} requested help")

    async def handle_tasks_today(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /tasks_today command."""
        user_id = update.effective_user.id
        tasks = self.db.get_today_tasks(user_id, Config.TIMEZONE_OFFSET_HOURS)
        logger.info(f"Tasks today for user {user_id}: {len(tasks) if tasks else 0} found")
        
        if not tasks:
            await update.message.reply_text("📭 На сегодня нет задач")
            return
        
        message = "📋 **Today's Tasks:**\n\n"
        for i, task in enumerate(tasks, 1):
            priority_icon = "🔴" if task.priority == TaskPriority.URGENT else "⚪"
            recurring_icon = "🔄 " if task.is_recurring else ""
            message += f"{i}. {priority_icon} {recurring_icon}{task.description}\n   Category: {task.category.value}\n\n"
        
        await update.message.reply_text(message, parse_mode="Markdown")

    async def handle_tasks_tomorrow(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /tasks_tomorrow command."""
        user_id = update.effective_user.id
        tasks = self.db.get_tomorrow_tasks(user_id, Config.TIMEZONE_OFFSET_HOURS)
        logger.info(f"Tasks tomorrow for user {user_id}: {len(tasks) if tasks else 0} found")
        
        if not tasks:
            await update.message.reply_text("📭 На завтра нет задач")
            return
        
        message = "📋 **Tomorrow's Tasks:**\n\n"
        for i, task in enumerate(tasks, 1):
            priority_icon = "🔴" if task.priority == TaskPriority.URGENT else "⚪"
            recurring_icon = "🔄 " if task.is_recurring else ""
            message += f"{i}. {priority_icon} {recurring_icon}{task.description}\n   Category: {task.category.value}\n\n"
        
        await update.message.reply_text(message, parse_mode="Markdown")

    async def handle_tasks_week(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /tasks_week command."""
        user_id = update.effective_user.id
        tasks = self.db.get_week_tasks(user_id, Config.TIMEZONE_OFFSET_HOURS)
        logger.info(f"Tasks week for user {user_id}: {len(tasks) if tasks else 0} found")
        
        if not tasks:
            await update.message.reply_text("📭 На эту неделю нет задач")
            return
        
        message = "📋 **This Week's Tasks:**\n\n"
        for i, task in enumerate(tasks, 1):
            priority_icon = "🔴" if task.priority == TaskPriority.URGENT else "⚪"
            recurring_icon = "🔄 " if task.is_recurring else ""
            date_str = task.deadline.strftime("%b %d") if task.deadline else "No date"
            message += f"{i}. {priority_icon} {recurring_icon}{task.description}\n   Category: {task.category.value}\n   Due: {date_str}\n\n"
        
        await update.message.reply_text(message, parse_mode="Markdown")

    async def handle_tasks_month(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /tasks_month command."""
        user_id = update.effective_user.id
        tasks = self.db.get_month_tasks(user_id, Config.TIMEZONE_OFFSET_HOURS)
        logger.info(f"Tasks month for user {user_id}: {len(tasks) if tasks else 0} found")
        
        if not tasks:
            await update.message.reply_text("📭 На этот месяц нет задач")
            return
        
        message = "📋 **This Month's Tasks:**\n\n"
        for i, task in enumerate(tasks, 1):
            priority_icon = "🔴" if task.priority == TaskPriority.URGENT else "⚪"
            recurring_icon = "🔄 " if task.is_recurring else ""
            date_str = task.deadline.strftime("%b %d") if task.deadline else "No date"
            message += f"{i}. {priority_icon} {recurring_icon}{task.description}\n   Category: {task.category.value}\n   Due: {date_str}\n\n"
        
        await update.message.reply_text(message, parse_mode="Markdown")

    async def handle_ideas_all(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /ideas command - show all ideas."""
        user_id = update.effective_user.id
        ideas = self.db.get_all_ideas(user_id)
        logger.info(f"All ideas for user {user_id}: {len(ideas) if ideas else 0} found")
        
        if not ideas:
            await update.message.reply_text("💡 Нет ни одной идеи")
            return
        
        message = f"💡 **Все идеи ({len(ideas)} всего):**\n\n"
        for i, idea in enumerate(ideas, 1):
            idea_time = idea.created_at + timedelta(hours=Config.TIMEZONE_OFFSET_HOURS)
            date_str = idea_time.strftime("%b %d, %H:%M")
            message += f"{i}. {idea.description}\n   Добавлено: {date_str}\n\n"
        
        await update.message.reply_text(message, parse_mode="Markdown")

    async def handle_ideas_random(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /ideas_random command."""
        user_id = update.effective_user.id
        ideas = self.db.get_random_ideas(user_id, 5)
        logger.info(f"Random ideas for user {user_id}: {len(ideas) if ideas else 0} found")
        
        if not ideas:
            await update.message.reply_text("💡 Нет ни одной идеи")
            return
        
        message = f"💡 **Случайные идеи ({len(ideas)}):**\n\n"
        for i, idea in enumerate(ideas, 1):
            idea_time = idea.created_at + timedelta(hours=Config.TIMEZONE_OFFSET_HOURS)
            date_str = idea_time.strftime("%b %d, %H:%M")
            message += f"{i}. {idea.description}\n   Добавлено: {date_str}\n\n"
        
        await update.message.reply_text(message, parse_mode="Markdown")

    async def handle_ideas_latest(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /ideas_latest command."""
        user_id = update.effective_user.id
        ideas = self.db.get_latest_ideas(user_id, 10)
        logger.info(f"Latest ideas for user {user_id}: {len(ideas) if ideas else 0} found")
        
        if not ideas:
            await update.message.reply_text("💡 Нет ни одной идеи")
            return
        
        message = f"💡 **Последние идеи ({len(ideas)}):**\n\n"
        for i, idea in enumerate(ideas, 1):
            idea_time = idea.created_at + timedelta(hours=Config.TIMEZONE_OFFSET_HOURS)
            date_str = idea_time.strftime("%b %d, %H:%M")
            message += f"{i}. {idea.description}\n   Добавлено: {date_str}\n\n"
        
        await update.message.reply_text(message, parse_mode="Markdown")

    async def handle_all_questions(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /all_questions command."""
        user_id = update.effective_user.id
        questions = self.db.get_all_questions(user_id)
        logger.info(f"All questions for user {user_id}: {len(questions) if questions else 0} found")
        
        if not questions:
            await update.message.reply_text("❓ Нет ни одного вопроса")
            return
        
        message = f"❓ **Все вопросы ({len(questions)}):**\n\n"
        for i, q in enumerate(questions, 1):
            status = "✅" if q.is_satisfied else ("❌" if q.is_satisfied is False else "⏳")
            q_time = q.created_at + timedelta(hours=Config.TIMEZONE_OFFSET_HOURS)
            date_str = q_time.strftime("%b %d, %H:%M")
            message += f"{status} {i}. {q.question}\n   Задан: {date_str}\n\n"
        
        await update.message.reply_text(message, parse_mode="Markdown")

    async def handle_unanswered_questions(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /unanswered_questions command."""
        user_id = update.effective_user.id
        questions = self.db.get_unanswered_questions(user_id)
        logger.info(f"Unanswered questions for user {user_id}: {len(questions) if questions else 0} found")
        
        if not questions:
            await update.message.reply_text("✅ Все твои вопросы имеют удовлетворительные ответы!")
            return
        
        message = f"❓ **Неудовлетворительные вопросы ({len(questions)}):**\n\n"
        for i, q in enumerate(questions, 1):
            q_time = q.created_at + timedelta(hours=Config.TIMEZONE_OFFSET_HOURS)
            date_str = q_time.strftime("%b %d, %H:%M")
            message += f"{i}. {q.question}\n   Задан: {date_str}\n\n"
        
        await update.message.reply_text(message, parse_mode="Markdown")

    async def handle_change_deadline(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /change_deadline command."""
        await update.message.reply_text(
            "📅 **Change Deadline**\n\n"
            "Reply with the task ID and new deadline:\n"
            "Example: `1 2026-02-20` or `1 tomorrow` or `1 friday`",
            parse_mode="Markdown"
        )

    async def handle_change_priority(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle /change_priority command."""
        await update.message.reply_text(
            "⚡ **Change Priority**\n\n"
            "Reply with the task ID and new priority:\n"
            "Example: `1 urgent` or `1 normal`",
            parse_mode="Markdown"
        )

    # ==================== MESSAGE HANDLING ====================

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle regular text messages - analyze and save."""
        user = update.effective_user
        message_text = update.message.text

        logger.info(f"Message from {user.id} ({user.username}): {message_text}")

        # Check if user is changing deadline
        if 'pending_deadline_change' in context.user_data:
            task_id = context.user_data.pop('pending_deadline_change')
            utc_now = datetime.utcnow()
            today = (utc_now + timedelta(hours=Config.TIMEZONE_OFFSET_HOURS)).date()
            
            new_deadline = None
            if message_text.lower() == 'tomorrow':
                new_deadline = today + timedelta(days=1)
            elif message_text.lower() == 'friday':
                new_deadline = self._get_end_of_week_deadline(Config.TIMEZONE_OFFSET_HOURS)
            elif message_text.lower() == 'week':
                new_deadline = today + timedelta(days=7)
            else:
                # Try to parse as date (YYYY-MM-DD)
                try:
                    from datetime import datetime as dt
                    new_deadline = dt.strptime(message_text, "%Y-%m-%d").date()
                except ValueError:
                    await update.message.reply_text("❌ Неверный формат даты. Используйте YYYY-MM-DD или 'tomorrow', 'friday', 'week'")
                    return
            
            if new_deadline:
                self.db.update_task_deadline(task_id, new_deadline)
                await update.message.reply_text(f"✅ Дедлайн изменен на {new_deadline.strftime('%b %d, %Y')}")
                logger.info(f"Task {task_id} deadline changed to {new_deadline}")
            return

        try:
            # Analyze message with LLM
            analysis = self.llm.analyze_message(message_text, user.first_name)
            logger.info(f"Message type detected: {analysis.message_type}, is_recurring: {analysis.is_recurring}")
            
            # Add type confirmation buttons
            keyboard = [
                [
                    InlineKeyboardButton("✅ Correct", callback_data=f"type_confirm_{analysis.message_type}_{user.id}"),
                    InlineKeyboardButton("Change Type", callback_data=f"change_type_{user.id}"),
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            if analysis.message_type == "question":
                # Handle question
                await self._handle_question(update, context, message_text, user.id)
                await update.message.reply_text(
                    "Это вопрос - верно?",
                    reply_markup=reply_markup
                )
            elif analysis.message_type == "idea":
                # Save as idea (but show confirmation first)
                self.db.add_idea(user.id, message_text)
                await update.message.reply_text(
                    f"✅ Записано в **Идеи**\n💡 {message_text}\n\nЭто идея - верно?",
                    reply_markup=reply_markup,
                    parse_mode="Markdown"
                )
            elif analysis.message_type == "task":
                # Save tasks from analysis
                if not analysis.tasks:
                    await update.message.reply_text("❓ Не удалось разобрать детали задачи. Попробуйте еще раз.")
                    return
                
                for task_data in analysis.tasks:
                    # Parse deadline
                    deadline = None
                    if task_data.get("deadline_days_offset") is not None:
                        offset = task_data["deadline_days_offset"]
                        utc_now = datetime.utcnow()
                        today = (utc_now + timedelta(hours=Config.TIMEZONE_OFFSET_HOURS)).date()
                        deadline = today + timedelta(days=offset)
                    else:
                        # If no deadline specified, set to end of work week (Friday)
                        deadline = self._get_end_of_week_deadline(Config.TIMEZONE_OFFSET_HOURS)
                    
                    # Parse category
                    category = TaskCategory.HOUSEHOLD  # default
                    for cat in TaskCategory:
                        if cat.value == task_data.get("category", ""):
                            category = cat
                            break
                    
                    # Parse priority
                    priority = TaskPriority.NORMAL
                    if task_data.get("priority") == "Срочно":
                        priority = TaskPriority.URGENT
                    
                    # Check if recurring
                    is_recurring = analysis.is_recurring or task_data.get("is_recurring", False)
                    
                    # Save task
                    task = self.db.add_task(
                        user.id,
                        task_data["description"],
                        category,
                        deadline,
                        priority,
                    )
                    
                    # If recurring, also save as recurring task template
                    if is_recurring and analysis.recurrence_frequency:
                        freq = analysis.recurrence_frequency
                        self.db.add_recurring_task(
                            user.id,
                            task_data["description"],
                            category,
                            freq,
                            priority,
                        )
                    
                    # Build confirmation message with buttons
                    deadline_str = deadline.strftime("%b %d, %Y")
                    priority_str = priority.value
                    recurring_str = "✅ Да" if is_recurring else "❌ Нет"
                    
                    keyboard = [
                        [
                            InlineKeyboardButton("✅ Correct", callback_data=f"task_confirm_yes_{task.id}"),
                            InlineKeyboardButton("❌ Change", callback_data=f"task_confirm_no_{task.id}"),
                        ]
                    ]
                    reply_markup = InlineKeyboardMarkup(keyboard)
                    
                    await update.message.reply_text(
                        f"✅ Записано в **Задачи**\n"
                        f"📝 {task_data['description']}\n"
                        f"🏷️ Category: {category.value}\n"
                        f"📅 Deadline: {deadline_str}\n"
                        f"⚡ Priority: {priority_str}\n"
                        f"🔄 Повторяющаяся: {recurring_str}\n\n"
                        f"Данные верны?",
                        reply_markup=reply_markup,
                        parse_mode="Markdown"
                    )
        except Exception as e:
            logger.error(f"Error handling message: {e}")
            await update.message.reply_text(f"❌ Ошибка при обработке сообщения: {str(e)}")

    async def _handle_question(self, update: Update, context: ContextTypes.DEFAULT_TYPE, question: str, user_id: int) -> None:
        """Handle a question - generate answer and ask for satisfaction feedback."""
        try:
            # Generate answer
            await update.message.reply_text("🤔 Finding answer...")
            answer = self.llm.answer_question(question)
            
            # Save question
            q = self.db.add_question(user_id, question, answer)
            self.pending_questions[user_id] = q.id
            
            # Send answer with satisfaction buttons
            keyboard = [
                [
                    InlineKeyboardButton("✅ Satisfied", callback_data=f"question_yes_{q.id}"),
                    InlineKeyboardButton("❌ Not satisfied", callback_data=f"question_no_{q.id}"),
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                f"💬 **Answer:**\n\n{answer}\n\nIs this answer satisfactory?",
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )
            
            logger.info(f"Question saved: {q.id}")
        except Exception as e:
            logger.error(f"Error handling question: {e}")
            await update.message.reply_text(f"❌ Error answering question: {str(e)}")

    async def handle_satisfaction_feedback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle satisfaction feedback for questions."""
        query = update.callback_query
        user_id = query.from_user.id
        
        # Parse callback data
        data_parts = query.data.split("_")
        is_satisfied = data_parts[1] == "yes"
        question_id = int(data_parts[2])
        
        # Save feedback
        self.db.set_question_satisfaction(question_id, is_satisfied)
        
        status = "✅ Great!" if is_satisfied else "❌ I'll try to find more resources"
        await query.answer()
        await query.edit_message_text(text=f"{status}")
        
        logger.info(f"Question {question_id} satisfaction: {is_satisfied}")

    async def handle_task_confirmation(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle task confirmation (deadline/priority correct?)."""
        query = update.callback_query
        user_id = query.from_user.id
        
        # Parse callback data
        data_parts = query.data.split("_")
        is_correct = data_parts[2] == "yes"
        task_id = int(data_parts[3])
        
        await query.answer()
        
        if is_correct:
            await query.edit_message_text(text="✅ Отлично! Задача сохранена с указанными параметрами.")
        else:
            # Offer to change deadline or priority
            keyboard = [
                [
                    InlineKeyboardButton("📅 Change Deadline", callback_data=f"deadline_{task_id}"),
                    InlineKeyboardButton("⚡ Change Priority", callback_data=f"priority_{task_id}"),
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(
                text="Что вы хотите изменить?",
                reply_markup=reply_markup
            )

    async def handle_deadline_change(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle deadline change request."""
        query = update.callback_query
        user_id = query.from_user.id
        task_id = int(query.data.split("_")[1])
        
        await query.answer()
        await query.edit_message_text(
            text="📅 Введите новую дату (YYYY-MM-DD) или выберите вариант:\n"
                 "• tomorrow\n"
                 "• friday\n"
                 "• week"
        )
        
        # Store the task_id in context for the next message handler
        context.user_data['pending_deadline_change'] = task_id

    async def handle_priority_change(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle priority change request."""
        query = update.callback_query
        user_id = query.from_user.id
        task_id = int(query.data.split("_")[1])
        
        await query.answer()
        
        keyboard = [
            [
                InlineKeyboardButton("🔴 Срочно", callback_data=f"set_priority_urgent_{task_id}"),
                InlineKeyboardButton("⚪ Обычная", callback_data=f"set_priority_normal_{task_id}"),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            text="⚡ Выберите приоритет:",
            reply_markup=reply_markup
        )

    async def handle_set_priority(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle priority selection."""
        query = update.callback_query
        user_id = query.from_user.id
        
        # Parse callback data: set_priority_urgent_taskid or set_priority_normal_taskid
        data_parts = query.data.split("_")
        priority_type = data_parts[2]  # urgent or normal
        task_id = int(data_parts[3])
        
        # Update task priority
        priority = TaskPriority.URGENT if priority_type == "urgent" else TaskPriority.NORMAL
        self.db.update_task_priority(task_id, priority)
        
        await query.answer()
        await query.edit_message_text(
            text=f"✅ Приоритет изменен на: {priority.value}"
        )
        
        logger.info(f"Task {task_id} priority changed to {priority.value}")

    # ==================== MESSAGE TYPE HANDLERS ====================

    async def handle_type_confirm(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle message type confirmation."""
        query = update.callback_query
        
        # Parse callback data: type_confirm_<message_type>_<user_id>
        data_parts = query.data.split("_")
        message_type = data_parts[2]  # task, idea, or question
        
        await query.answer()
        await query.edit_message_text(
            text=f"✅ Спасибо! Ваш {message_type} был сохранен корректно."
        )
        logger.info(f"Message type '{message_type}' confirmed for user {query.from_user.id}")

    async def handle_change_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle request to change message type."""
        query = update.callback_query
        user_id = query.from_user.id
        
        # Show options to change message type
        keyboard = [
            [
                InlineKeyboardButton("📝 Task", callback_data=f"type_change_task_{user_id}"),
                InlineKeyboardButton("💡 Idea", callback_data=f"type_change_idea_{user_id}"),
            ],
            [
                InlineKeyboardButton("❓ Question", callback_data=f"type_change_question_{user_id}"),
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.answer()
        await query.edit_message_text(
            text="Выберите правильный тип сообщения:",
            reply_markup=reply_markup
        )
        logger.info(f"User {user_id} requested to change message type")

    async def handle_type_change_selection(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle selection of new message type."""
        query = update.callback_query
        user_id = query.from_user.id
        
        # Parse callback data: type_change_<type>_<user_id>
        data_parts = query.data.split("_")
        new_type = data_parts[2]  # task, idea, or question
        
        await query.answer()
        await query.edit_message_text(
            text=f"✅ Спасибо за исправление! Сообщение было переклассифицировано как {new_type}."
        )
        logger.info(f"User {user_id} changed message type to {new_type}")

    # ==================== UTILITY METHODS ====================

    async def send_message(self, chat_id: int, message: str) -> bool:
        """Send a message to a user.
        
        Args:
            chat_id: Telegram chat ID
            message: Message text to send
            
        Returns:
            True if successful, False otherwise
        """
        try:
            await self.bot.send_message(chat_id=chat_id, text=message)
            logger.info(f"Message sent to {chat_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to send message to {chat_id}: {e}")
            return False

    async def error_handler(self, update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle errors in the bot."""
        logger.error(f"Update {update} caused error: {context.error}")
