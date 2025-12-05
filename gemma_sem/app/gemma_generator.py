import json
import asyncio
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional
import logging

import httpx  # ← будем использовать async-клиент

from .base_generator import BaseSynonymGenerator
from .models_json import SynonymsResponse, InputRecord, OutputRecord

logger = logging.getLogger(__name__)


class GemmaSynonymGenerator(BaseSynonymGenerator):
    def __init__(
        self,
        prompt_file: str,
        base_url: str = "http://127.0.0.1:11434",
        model_name: str = "gemma3:27b",
        max_retries: int = 3,
        temperature: float = 0.1,
        top_p: float = 0.9,
        repetition_penalty: float = 1.1,
        num_beams: int = 5,
        do_sample: bool = False,
        timeout: float = 60.0
    ):
        self.prompt_file = Path(prompt_file)
        if not self.prompt_file.is_file():
            raise FileNotFoundError(f"Файл промта не найден: {prompt_file}")
        self.system_prompt = self.prompt_file.read_text(encoding='utf-8').strip()

        self.base_url = base_url.rstrip('/')
        self.model_name = model_name
        self.max_retries = max_retries
        self.temperature = temperature
        self.top_p = top_p
        self.repetition_penalty = repetition_penalty
        self.num_beams = num_beams
        self.do_sample = do_sample
        self.timeout = timeout

    def _build_user_prompt(self, part_name: str, path: List[str]) -> str:
        path_str = " → ".join(path)
        return f"Название запчасти: {part_name}\nПуть в каталоге: {path_str}"

    async def generate_synonyms(self, part_name: str, path: List[str]) -> List[str]:
        user_prompt = self._build_user_prompt(part_name, path)
        full_prompt = f"{self.system_prompt}\n\n{user_prompt}"

        # Логируем полный запрос
        logger.info(f"Отправляем в Gemma:\n--- SYSTEM ---\n{self.system_prompt}\n--- USER ---\n{user_prompt}\n---")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            for attempt in range(1, self.max_retries + 1):
                try:
                    payload = {
                        "model": self.model_name,
                        "stream": False,
                        "messages": [
                            {"role": "system", "content": self.system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "temperature": self.temperature,
                        "top_p": self.top_p,
                        "repetition_penalty": self.repetition_penalty,
                        "num_beams": self.num_beams,
                        "do_sample": self.do_sample
                    }

                    response = await client.post(f"{self.base_url}/api/chat", json=payload)
                    response.raise_for_status()
                    result = response.json()

                    raw_content = result.get("message", {}).get("content", "").strip()
                    logger.info(f"Сырой ответ от Gemma (попытка {attempt}): {raw_content}")

                    # Очистка: иногда бывает обёрнут в markdown
                    if raw_content.startswith("```json"):
                        raw_content = raw_content[7:]
                    if raw_content.endswith("```"):
                        raw_content = raw_content.rstrip("```").rstrip()

                    parsed = json.loads(raw_content)
                    synonyms_response = SynonymsResponse(**parsed)
                    return synonyms_response.synonyms

                except (json.JSONDecodeError, ValueError, KeyError) as e:
                    logger.warning(f"Попытка {attempt} не удалась (невалидный JSON или структура): {e}")
                    if attempt == self.max_retries:
                        raise RuntimeError(f"Не удалось получить валидный ответ после {self.max_retries} попыток")
                    await asyncio.sleep(1 * attempt)  # экспоненциальная задержка

                except Exception as e:
                    logger.error(f"Неожиданная ошибка на попытке {attempt}: {e}")
                    if attempt == self.max_retries:
                        raise
                    await asyncio.sleep(1 * attempt)

        raise RuntimeError("Не достигнуто ни одной успешной попытки")  # формально unreachable