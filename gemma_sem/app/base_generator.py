import json
import asyncio
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional
import logging

import httpx  # ← будем использовать async-клиент

from .models_json import SynonymsResponse, InputRecord, OutputRecord

logger = logging.getLogger(__name__)


class BaseSynonymGenerator(ABC):
    @abstractmethod
    async def generate_synonyms(self, part_name: str, path: List[str]) -> List[str]:
        pass

    async def process_file(
        self,
        input_path: Path,
        output_path: Path,
        skip_if_exists: bool = True
    ) -> bool:
        """Обрабатывает один файл. Возвращает True, если успешно."""
        try:
            # Добавляем суффикс _sem к output_path
            stem = output_path.stem
            suffix = output_path.suffix
            output_path = output_path.parent / f"{stem}_sym{suffix}"

            with open(input_path, 'r', encoding='utf-8') as f:
                raw_data = json.load(f)

            # Проверка: уже есть synonyms?
            if skip_if_exists and 'synonyms' in raw_data:
                logger.info(f"Пропускаем (уже обработан): {input_path.name}")
                return True

            record = InputRecord(**raw_data)
            synonyms = await self.generate_synonyms(record.partName, record.path)

            output_record = OutputRecord(
                **record.dict(),
                synonyms=synonyms
            )

            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(output_record.dict(), f, ensure_ascii=False, indent=2)

            logger.info(f"Успешно сохранён: {output_path.name}")
            return True

        except Exception as e:
            logger.error(f"Ошибка обработки {input_path.name}: {e}")
            return False