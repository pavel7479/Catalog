import json
import re
from pathlib import Path
from typing import Dict, List

# Нориализация !!! Обрабатывает одну папку

class JsonPartNormalize:
    def __init__(self, input_dir: str, output_dir: str):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def normalize_text(text: str) -> str:
        """нижний регистр, убираем переносы, лишние символы и пробелы"""
        text = text.lower().replace("\n", " ")
        text = re.sub(r"[^a-zа-я0-9\s]", " ", text)  # удаляем символы
        text = re.sub(r"\s+", " ", text).strip()     # сжимаем пробелы
        return text

    def process_synonyms(self, part_name: str, synonyms: List[str]) -> List[str]:
        """добавляем partName первым, нормализуем все строки"""
        if part_name:
            synonyms = [part_name] + synonyms
        return [self.normalize_text(s) for s in synonyms]

    def process_file(self, file_path: Path) -> Dict:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        if data.get("model") is None:
            data["model"] = ""
        part_name = data.get("partName", "")
        synonyms = data.get("synonyms", [])

        data["searchName"] = self.process_synonyms(part_name, synonyms)
        data.pop("synonyms", None)
        return data

    def save_output(self, data: Dict, original_name: str):
        new_name = original_name.replace(".json", "_qdrant.json")
        out_path = self.output_dir / new_name

        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def run(self):
        for file in self.input_dir.glob("*.json"):
            processed = self.process_file(file)
            self.save_output(processed, file.name)


if __name__ == "__main__":
    input_folder = "/root/Catalog/KIA/work_dir/json_kia_CARENS 06_ NOV.2006/synonyms"    # ← папка с исходными json
    output_folder = "/root/Catalog/KIA/work_dir/json_kia_CARENS 06_ NOV.2006/synonyms/normalize"  # ← папка для сохранения результата

    processor = JsonPartNormalize(input_folder, output_folder)
    processor.run()
    print("✅ Готово — файлы обработаны.")
