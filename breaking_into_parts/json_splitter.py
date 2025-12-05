import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Set


class JsonSplitter:
    def __init__(self, input_path: str, output_dir: str, debug_skip_dir: Optional[str] = None):
        self.input_path = Path(input_path)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.debug_skip_dir = Path(debug_skip_dir) if debug_skip_dir else None
        if self.debug_skip_dir:
            self.debug_skip_dir.mkdir(parents=True, exist_ok=True)

        self.brand: str
        self.model: Optional[str]
        self.catalog: List[Dict[str, Any]] = []
        self.existing_keys: Set[Tuple[str, Tuple[str, ...]]] = set()
        self.created_count = 0
        self.skipped_count = 0  # для лога

    def load_source_data(self) -> None:
        """Загружает исходный JSON и извлекает бренд, модель и каталог."""
        try:
            with open(self.input_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as e:
            raise RuntimeError(f"Не удалось прочитать исходный файл: {e}")

        if "brand" not in data:
            raise ValueError("В исходном JSON отсутствует поле 'brand'")
        self.brand = data["brand"]

        self.model = data.get("model", None)

        if "catalog" not in data or not isinstance(data["catalog"], list):
            raise ValueError("Поле 'catalog' должно присутствовать и быть списком")
        self.catalog = data["catalog"]

    @staticmethod
    def normalize_path_key(path: List[str]) -> Tuple[str, ...]:
        """Преобразует путь в неизменяемый и сравнимый ключ."""
        if not isinstance(path, list):
            raise ValueError("Поле 'path' должно быть списком строк")
        return tuple(str(item) for item in path)

    def scan_existing_files(self) -> None:
        """Сканирует выходную директорию и строит индекс существующих (partNumber, path)."""
        self.existing_keys.clear()
        for file_path in self.output_dir.glob("*.json"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    record = json.load(f)
                part_number = record.get("partNumber")
                path = record.get("path")
                if part_number is None or path is None:
                    continue  # пропускаем некорректные файлы
                path_key = self.normalize_path_key(path)
                self.existing_keys.add((str(part_number), path_key))
            except (json.JSONDecodeError, OSError, ValueError):
                # Игнорируем повреждённые или нечитаемые файлы
                continue

    def _is_duplicate(self, part_number: str, path: List[str]) -> bool:
        path_key = self.normalize_path_key(path)
        return (str(part_number), path_key) in self.existing_keys

    def _build_output_record(self, part_name: str, part_number: str, path: List[str]) -> Dict[str, Any]:
        path_key = self.normalize_path_key(path)
        return {
            "id": str(uuid.uuid4()),
            "brand": self.brand,
            "model": self.model,
            "partName": part_name,
            "partNumber": part_number,
            "path": list(path_key)
        }

    def _save_new_record(self, record: Dict[str, Any]) -> None:
        output_file = self.output_dir / f"{record['id']}.json"
        self._save_record(record, output_file)
        path_key = self.normalize_path_key(record["path"])
        self.existing_keys.add((str(record["partNumber"]), path_key))
        self.created_count += 1

    def _handle_skipped_record(self, part_name: str, part_number: str, path: List[str]) -> None:
        if not self.debug_skip_dir:
            return
        # Сохраняем без id — это не основная запись
        skipped_record = {
            "brand": self.brand,
            "model": self.model,
            "partName": part_name,
            "partNumber": part_number,
            "path": path
        }
        skip_id = str(uuid.uuid4())
        skip_file = self.debug_skip_dir / f"skipped_{skip_id}.json"
        self._save_record(skipped_record, skip_file)

    def process_catalog(self) -> None:
        self.created_count = 0
        self.skipped_count = 0

        for item in self.catalog:
            try:
                part_name = item["partName"]
                part_number = item["partNumber"]
                path = item["path"]
            except KeyError as e:
                raise ValueError(f"Отсутствует обязательное поле в элементе catalog: {e}")

            if self._is_duplicate(part_number, path):
                self._handle_skipped_record(part_name, part_number, path)
                self.skipped_count += 1
                continue

            record = self._build_output_record(part_name, part_number, path)
            self._save_new_record(record)

    def _save_record(self, record: Dict[str, Any], output_path: Path) -> None:
        """Сохраняет запись в JSON-файл."""
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(record, f, ensure_ascii=False, indent=2)
        except Exception as e:
            raise RuntimeError(f"Не удалось сохранить файл {output_path}: {e}")

    def run(self) -> None:
        """Основной метод запуска всей логики."""
        self.load_source_data()
        total = len(self.catalog)
        print(f"Всего записей в catalog: {total}")

        self.scan_existing_files()
        existing = len(self.existing_keys)
        print(f"Уже существующих записей (partNumber + path): {existing}")

        self.process_catalog()

        print(f"Создано новых файлов: {self.created_count}")
        if self.skipped_count > 0:
            print(f"Пропущено (дубликатов): {self.skipped_count}")
            if self.debug_skip_dir:
                print(f"Пропущенные записи сохранены в: {self.debug_skip_dir}")