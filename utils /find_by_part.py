import json
from pathlib import Path

# === Укажите здесь ===
FOLDER_PATH = "/root/Catalog/KIA/ready/json_kia_CERATO 16/skipped_records"      # папка с JSON-файлами
TARGET_PART_NUMBER = "28220A7000"        # искомый partNumber
# =====================

def find_files_by_part_number(folder_path: str, target_part_number: str):
    folder = Path(folder_path)
    if not folder.is_dir():
        print(f"Ошибка: папка не найдена — {folder_path}")
        return

    found = False
    for file_path in folder.glob("*.json"):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if data.get("partNumber") == target_part_number:
                print(file_path.name)
                found = True
        except (json.JSONDecodeError, OSError, KeyError):
            continue  # пропускаем повреждённые файлы

    if not found:
        print("Файлы с таким partNumber не найдены.")

if __name__ == "__main__":
    find_files_by_part_number(FOLDER_PATH, TARGET_PART_NUMBER)