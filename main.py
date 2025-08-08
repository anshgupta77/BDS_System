from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging


# SQLAlchemy base + engine
from database.base import Base, engine
from api.v2.routers import router as api_v2_router

# Create FastAPI app
app = FastAPI(
    title="PDF Insights AI - Full Setup",
    description="Backend API's for PDF insights",
    version="1.0.0",
)


# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # NOTE: Use specific origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(api_v2_router, prefix="")

# Startup Hook
@app.on_event("startup")
async def startup_event():
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("✅ Database tables created successfully.")
    except Exception as e:
        logger.error(f"❌ Error creating database tables: {e}")

# Health Check Endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    return JSONResponse(
        content={"status": "healthy"},
        status_code=200
    )

# Uvicorn Entry Point
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
