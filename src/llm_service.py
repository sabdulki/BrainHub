"""LLM service for message analysis and question answering."""

import json
import logging
from typing import Optional, List, Dict, Any
from openai import OpenAI
from src.models import TaskCategory, TaskPriority, RecurrenceFrequency

logger = logging.getLogger(__name__)


class MessageAnalysis:
    """Result of message analysis by LLM."""

    def __init__(self, data: Dict[str, Any]):
        self.raw_data = data
        self.message_type = data.get("message_type")  # "task", "idea", "question"
        self.tasks = data.get("tasks", [])  # List of parsed tasks
        self.is_recurring = data.get("is_recurring", False)
        self.recurrence_frequency = data.get("recurrence_frequency")

    def __repr__(self):
        return f"<MessageAnalysis(type={self.message_type}, tasks_count={len(self.tasks)})>"


class LLMService:
    """Service for LLM-based message analysis."""

    def __init__(self, api_key: str):
        """Initialize LLM service.
        
        Args:
            api_key: OpenAI API key
        """
        self.client = OpenAI(api_key=api_key)
        self.model = "gpt-4.1-mini"
        logger.info("LLM Service initialized")

    def analyze_message(self, message: str, user_name: str = "User") -> MessageAnalysis:
        """Analyze a message to determine type, extract tasks, categories, dates, etc.
        
        Args:
            message: User's message
            user_name: User's name for personalization
            
        Returns:
            MessageAnalysis object with parsed data
        """
        prompt = f"""Analyze this message from {user_name} and determine:
1. Message type: "task" (что-то что нужно сделать), "idea" (идея), or "question" (вопрос)
2. If there are multiple tasks, split them into separate items
3. For each task, determine:
   - category: one of {self._get_category_options()}
   - priority: "Срочно" (need to do today) or "Обычная" (normal)
   - deadline_days_offset: if mentioned, or null (number of days from today, 0 = today, 1 = tomorrow)
   - is_recurring: true if message contains keywords like "каждый день", "каждую неделю", "каждый месяц", "раз в X дней" etc.
4. Also check overall message for recurring keywords - if message type is task and contains "каждый/каждую" set is_recurring to true
5. If is_recurring is true, detect frequency: "каждый день", "каждую неделю", "раз в две недели", "каждый месяц", "каждый год"
6. If message type is "question", just return message_type = "question" with other fields as shown below

Return ONLY valid JSON (no markdown, no backticks) with this structure:
{{
    "message_type": "task|idea|question",
    "is_recurring": false,
    "recurrence_frequency": null,
    "tasks": [
        {{
            "description": "task description (without recurrence keywords)",
            "category": "category",
            "priority": "Срочно|Обычная",
            "deadline_days_offset": null or number,
            "is_recurring": false
        }}
    ]
}}

Examples:
- "Записать расходы в профинансы" -> is_recurring: false
- "Каждый день записывать расходы в профинансы" -> is_recurring: true, recurrence_frequency: "каждый день", description: "Записать расходы в профинансы"
- "Позвонить маме по четвергам" -> is_recurring: true, description: "Позвонить маме"

Message: {message}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that analyzes user messages for task management. Always respond with valid JSON only. Pay special attention to recurring keywords.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=1000,
            )

            result_text = response.choices[0].message.content.strip()

            # Remove markdown code blocks if present
            if result_text.startswith("```"):
                result_text = result_text.split("```")[1]
                if result_text.startswith("json"):
                    result_text = result_text[4:]
                result_text = result_text.strip()
            if result_text.endswith("```"):
                result_text = result_text[:-3].strip()

            result_json = json.loads(result_text)
            logger.info(f"Message analyzed: {result_json['message_type']}")
            return MessageAnalysis(result_json)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            # Return default question type if parsing fails
            return MessageAnalysis({"message_type": "question", "tasks": []})
        except Exception as e:
            logger.error(f"Error analyzing message: {e}")
            raise

    def answer_question(self, question: str) -> str:
        """Answer a user's question using LLM.
        
        Args:
            question: User's question
            
        Returns:
            Answer to the question
        """
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant. Provide clear, concise answers to user questions.",
                    },
                    {"role": "user", "content": question},
                ],
                temperature=0.7,
                max_tokens=500,
            )

            answer = response.choices[0].message.content.strip()
            logger.info(f"Question answered (length: {len(answer)})")
            return answer

        except Exception as e:
            logger.error(f"Error answering question: {e}")
            raise

    def detect_recurrence(self, message: str) -> Optional[RecurrenceFrequency]:
        """Detect if a message indicates a recurring task.
        
        Args:
            message: User's message
            
        Returns:
            RecurrenceFrequency enum or None
        """
        prompt = f"""Check if this message indicates a recurring task. 
Look for keywords like "каждый", "каждую", "еженедельно", "ежедневно", "ежемесячно", "каждый день", "каждую неделю", "каждый месяц" etc.

Return ONLY a JSON with:
{{
    "is_recurring": true/false,
    "frequency": null or one of: "каждый день", "каждую неделю", "раз в две недели", "каждый месяц", "каждый год"
}}

Message: {message}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that detects recurring patterns in user messages. Always respond with valid JSON only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.5,
                max_tokens=100,
            )

            result_text = response.choices[0].message.content.strip()

            # Clean markdown
            if "```" in result_text:
                result_text = result_text.split("```")[1]
                if result_text.startswith("json"):
                    result_text = result_text[4:]
                result_text = result_text.strip()

            result_json = json.loads(result_text)

            if result_json.get("is_recurring") and result_json.get("frequency"):
                frequency_str = result_json["frequency"]
                # Map to enum
                for freq in RecurrenceFrequency:
                    if freq.value == frequency_str:
                        return freq

            return None

        except Exception as e:
            logger.error(f"Error detecting recurrence: {e}")
            return None

    @staticmethod
    def _get_category_options() -> str:
        """Get available task categories as a string."""
        return ", ".join([f"'{cat.value}'" for cat in TaskCategory])
