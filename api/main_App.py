import os
import torch
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional

# Запуск
# uvicorn api.main_App:app --host 0.0.0.0 --port 11201 --reload

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

logger.info(f"CUDA доступна: {torch.cuda.is_available()}")
if torch.cuda.is_available():
    logger.info(f"Используемое железо: {torch.cuda.get_device_name(0)}")
else:
    logger.warning("CUDA недоступна, использую CPU.")

try:
    model = SentenceTransformer(
        # "BAAI/bge-m3-safetensors", 
        "BAAI/bge-m3",
        device="cuda:0" if torch.cuda.is_available() else "cpu",
        # use_safetensors=True
        )
    
    # model = SentenceTransformer("BAAI/bge-m3", device="cuda:0" if torch.cuda.is_available() else "cpu") # нужна весрия PyTorch 2.6.0.
    logger.info("Модель успешно загружена")
except Exception as e:
    logger.error(f"Ошибка загрузки модели: {str(e)}")
    raise

class QAItem(BaseModel):
    id: str
    brand: str
    model: str
    path: List[str]
    partName: str
    partNumber: str
    searchName: List[str]

class EmbedRequest(BaseModel):
    items: List[QAItem]

class SingleEmbedRequest(BaseModel):
    text: str
    normalize: Optional[bool] = True 

class QdrantPoint(BaseModel):
    id: str
    vector: Dict[str, List[float]]
    payload: dict

class QdrantInsertRequest(BaseModel):
    points: List[QdrantPoint]

class SingleEmbedResponse(BaseModel):
    vector: List[float]
    dim: int
    normalized: bool

@app.post("/embed", response_model=QdrantInsertRequest)
async def embed_batch_qdrant(req: EmbedRequest):
    try:
        logger.info(f"Обработано {len(req.items)} записей")
        
        points = []
        for item in req.items:
            if len(item.searchName) != 8:
                raise HTTPException(
                    status_code=400,
                    detail=f"Ожидалось 8 записей, получено: {len(item.searchName)}"
                )
            
            embeddings = model.encode(item.searchName, normalize_embeddings=True)
            
            vector_dict = {
                "mainpart": embeddings[0].tolist(),
                "syn1": embeddings[1].tolist(),
                "syn2": embeddings[2].tolist(),
                "syn3": embeddings[3].tolist(),
                "syn4": embeddings[4].tolist(),
                "syn5": embeddings[5].tolist(),
                "syn6": embeddings[6].tolist(),
                "syn7": embeddings[7].tolist()
            }
            
            points.append({
                "id": item.id,
                "vector": vector_dict,
                "payload": {
                    "brand": item.brand,
                    "model": item.model,
                    "path": item.path,
                    "partName": item.partName,
                    "partNumber": item.partNumber,
                    "searchName": item.searchName
                }
            })
        
        return {"points": points}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Ошибка обработки: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/embed-single", response_model=SingleEmbedResponse)
async def embed_single(req: SingleEmbedRequest):
    try:
        logger.info(f"Обрабатываю одиночный запрос")
        
        # Генерация эмбеддинга для одной строки
        embedding = model.encode(req.text, normalize_embeddings=req.normalize)
        
        return {
            "vector": embedding.tolist(),
            "dim": len(embedding),
            "normalized": req.normalize
        }
    except Exception as e:
        logger.error(f"Ошибка обработки запроса: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
