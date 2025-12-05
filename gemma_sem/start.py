
# main.py
import asyncio
import logging
from pathlib import Path
import yaml
from app.processor import BatchSynonymProcessor
from app.utils.create_generator import create_generator
import os
# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def main():
    # Путь относительно расположения start.py
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    generator = create_generator(config["generator"])

    processor = BatchSynonymProcessor(
        generator=generator,
        input_dir=Path(config["input_dir"]),
        max_concurrent=config.get("max_concurrent", 3)
    )

    await processor.run()

if __name__ == "__main__":
    asyncio.run(main())

# команда запуска
# python3 /root/Catalog/gemma_sem/start.py