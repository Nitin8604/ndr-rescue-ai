from fastapi import FastAPI

app = FastAPI(
    title="NDR Rescue AI",
    description="AI-powered failed delivery resolution system",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "project": "NDR Rescue AI",
        "message": "Backend is running successfully"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
