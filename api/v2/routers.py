# api/v1/router.py
from fastapi import APIRouter
from .endpoints import documents, chat, analysis, visuals
from .endpoints import auth, customers, users, system
router = APIRouter(prefix="/api/v2")

router.include_router(auth.router)
router.include_router(customers.router)
router.include_router(users.router)
router.include_router(system.router)

router.include_router(documents.router, prefix="/documents", tags=["documents"])
router.include_router(chat.router, prefix="/chat", tags=["chat"])
router.include_router(analysis.router, prefix="/analysis", tags=["analysis"])
router.include_router(visuals.router, prefix="/visuals", tags=["visuals"])
