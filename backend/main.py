# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import graph_router, chat_router

app = FastAPI(
    title="IT 智能运维助手",
    description="基于 GraphRAG 的根因分析系统",
    version="1.0.0"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(graph_router)
app.include_router(chat_router)


@app.get("/")
async def root():
    return {"message": "IT 智能运维助手 API", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
