
# processor.py
import asyncio
import os
from pathlib import Path
from typing import List
import logging

from .base_generator import BaseSynonymGenerator

logger = logging.getLogger(__name__)

class BatchSynonymProcessor:
    def __init__(
        self,
        generator: BaseSynonymGenerator,
        input_dir: Path,
        max_concurrent: int = 5
    ):
        self.generator = generator
        self.input_dir = input_dir
        self.max_concurrent = max_concurrent
        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def _process_single_file(self, input_path: Path, output_path: Path) -> bool:
        async with self.semaphore:
            return await self.generator.process_file(input_path, output_path)
        
    def _iter_json_files_recursive(self):
        for root, dirs, files in os.walk(self.input_dir):
            root_path = Path(root)
            for file in files:
                if file.endswith(".json"):
                    yield root_path / file

    async def run(self) -> None:
        input_files = list(self._iter_json_files_recursive())
        if not input_files:
            logger.warning(f"Нет JSON-файлов в {self.input_dir}")
            return

        logger.info(f"Найдено {len(input_files)} файлов для обработки")

        tasks = []

        for input_path in input_files:
            # Папка, в которой лежит файл
            parent_dir = input_path.parent

            # Создаём внутри неё подпапку synonyms
            output_subdir = parent_dir / "synonyms"
            output_subdir.mkdir(exist_ok=True)

            output_path = output_subdir / input_path.name

            tasks.append(self._process_single_file(input_path, output_path))

        results = await asyncio.gather(*tasks, return_exceptions=True)

        success_count = sum(1 for r in results if r is True)
        error_count = len(results) - success_count
        logger.info(f"Обработка завершена. Успешно: {success_count}, Ошибок: {error_count}")
