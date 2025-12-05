import asyncio
import json
import logging
from pathlib import Path
from typing import List, Dict
import os
import aiofiles
import httpx
from tenacity import retry, wait_fixed, stop_after_attempt
from pydantic import BaseModel, ValidationError

# -------------------------------
# Logging
# -------------------------------
logger = logging.getLogger("EmbedPipeline")
logger.setLevel(logging.INFO)
ch = logging.StreamHandler()
formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
ch.setFormatter(formatter)
logger.addHandler(ch)

# -------------------------------
# Config
# -------------------------------
class Config(BaseModel):
    json_folder: str
    fastapi_url: str
    qdrant_url: str
    batch_size: int = 50
    max_retries: int = 3
    retry_wait: int = 5
    collection: str = "default"

    @classmethod
    def load_from_file(cls, path: str):
        with open(path, "r", encoding="utf-8") as f:
            return cls(**json.load(f))

# -------------------------------
# Pydantic Models
# -------------------------------
class QAItem(BaseModel):
    id: str
    brand: str
    model: str
    path: List[str]
    partName: str
    partNumber: str | None = None
    searchName: List[str]

class QdrantPoint(BaseModel):
    id: str
    vector: Dict[str, List[float]]
    payload: dict

class QdrantInsertRequest(BaseModel):
    points: List[QdrantPoint]

# -------------------------------
# JSON Loader
# -------------------------------
class JSONLoader:
    def __init__(self, root_folder: str):
        self.root_folder = Path(root_folder)

    async def load_files(self) -> List[QAItem]:
        items = []
        normalize_folders = []

        # ищем все папки normalize
        for dirpath, dirnames, filenames in os.walk(self.root_folder):
            p = Path(dirpath)
            if p.name == "normalize":
                normalize_folders.append(p)

        logger.info(f"🔍 Найдено {len(normalize_folders)} папок normalize")

        # загружаем json из всех normalize
        for folder in normalize_folders:
            for f in folder.glob("*.json"):
                async with aiofiles.open(f, "r", encoding="utf-8") as file:
                    content = await file.read()
                    try:
                        item = QAItem(**json.loads(content))
                        items.append(item)
                    except (json.JSONDecodeError, ValidationError) as e:
                        logger.warning(f"Файл {f} пропущен: {str(e)}")

        logger.info(f"✅ Загружено всего {len(items)} JSON файлов из всех normalize")
        return items

# -------------------------------
# Embed API Client
# -------------------------------
class EmbedAPI:
    def __init__(self, url: str):
        self.url = url
        self.client = httpx.AsyncClient(timeout=30)

    @retry(wait=wait_fixed(5), stop=stop_after_attempt(3))
    async def embed_batch(self, items: List[QAItem]) -> QdrantInsertRequest:
        payload = {"items": [item.model_dump() for item in items]}
        logger.info(f"➡️ Отправка батча на Embed API: {len(items)} items")

        try:
            resp = await self.client.post(f"{self.url}/embed", json=payload)
            if resp.status_code != 200:
                logger.error(f"🔥 API ERROR {resp.status_code}: {resp.text}")
                resp.raise_for_status()

            data = resp.json()
            logger.info(f"✅ Получен embedding для {len(data.get('points', []))} точек")
            return QdrantInsertRequest(**data)

        except httpx.HTTPStatusError as e:
            logger.error(f"⚠️ HTTPStatusError: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"⚠️ Ошибка Embed API: {str(e)}")
            raise

    async def close(self):
        await self.client.aclose()

# -------------------------------
# Qdrant Client
# -------------------------------
class QdrantClient:
    def __init__(self, url: str):
        self.url = url
        self.client = httpx.AsyncClient(timeout=60)

    @retry(wait=wait_fixed(5), stop=stop_after_attempt(3))
    async def upsert(self, points: List[QdrantPoint], collection: str):
        # Преобразуем объекты Pydantic в словарь
        payload = {"points": [p.model_dump() for p in points]}
        
        resp = await self.client.put(
            f"{self.url}/collections/{collection}/points?wait=true",
            json=payload
        )
        if resp.status_code != 200:
            logger.error(f"🔥 Qdrant upsert error {resp.status_code}: {resp.text}")
        resp.raise_for_status()
        logger.info(f"✅ Upsert: {len(points)} точек в коллекцию {collection}")

    async def close(self):
        await self.client.aclose()

# -------------------------------
# Pipeline
# -------------------------------
from tqdm.asyncio import tqdm
class EmbedPipeline:
    def __init__(self, config: Config):
        self.config = config
        self.loader = JSONLoader(config.json_folder)
        self.embed_api = EmbedAPI(config.fastapi_url)
        self.qdrant = QdrantClient(config.qdrant_url)

    async def run(self):
        items = await self.loader.load_files()
        batch_size = self.config.batch_size
        total_batches = (len(items) + batch_size - 1) // batch_size

        for i in tqdm(range(0, len(items), batch_size), total=total_batches, desc="Processing"):
            batch = items[i:i + batch_size]
            try:
                logger.info(f"➡️ Отправка батча на Embed API: {len(batch)} items")
                # Получаем embeddings из FastAPI
                insert_req = await self.embed_api.embed_batch(batch)

                # Создаём Qdrant точки с named vectors
                points = []
                for item, vector_dict in zip(batch, insert_req.points):
                    point = QdrantPoint(
                        id=item.id,
                        vector=vector_dict.vector, 
                        payload={
                            "brand": item.brand,
                            "model": item.model,
                            "path": item.path,
                            "partName": item.partName,
                            "partNumber": item.partNumber,
                            "searchName": item.searchName
                        }
                    )
                    points.append(point)

                logger.info(f"⬆️ Upsert {len(points)} точек в Qdrant")
                await self.qdrant.upsert(points, collection=self.config.collection)

            except Exception as e:
                logger.error(f"❌ Ошибка batch {i}: {str(e)}")

    async def close(self):
        await self.embed_api.close()
        await self.qdrant.close()

# -------------------------------
# Main
# -------------------------------
if __name__ == "__main__":
    config = Config.load_from_file("/root/Catalog/qdrant_json/app_qdrant_api/config.json")
    pipeline = EmbedPipeline(config)

    async def main():
        await pipeline.run()
        await pipeline.close()

    asyncio.run(main())
# cd /root/Catalog/qdrant_json/app_qdrant_api
# source /root/Catalog/.venv/bin/activate
# python3 load_to_qdrant.py




