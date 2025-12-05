from typing import Any, Dict

from ..base_generator import BaseSynonymGenerator
from ..gemma_generator import GemmaSynonymGenerator


def create_generator(config: Dict[str, Any]) -> BaseSynonymGenerator:
    """
    Создаёт экземпляр генератора на основе конфигурации.
    
    Пример config:
    {
        "type": "gemma",
        "gemma": {
            "prompt_file": "...",
            "base_url": "...",
            ...
        }
    }
    """
    gen_type = config.get("type")
    if gen_type == "gemma":
        gemma_config = config.get("gemma", {})
        return GemmaSynonymGenerator(**gemma_config)
    else:
        raise ValueError(f"Неизвестный тип генератора: {gen_type}")