from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import image

app = FastAPI(
    title="古籍残卷图像处理服务",
    description="基于 OpenCV 的清代古籍残卷修复 - 图像处理后端",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(image.router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "python-image-processor"}
