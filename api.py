from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from agent import run_agent
from tools import list_files
from config import REPORTS_DIR
from ecommerce_report import generate_ecommerce_report

app = FastAPI(title="Hybrid AI Automation Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    provider: str = "local"

@app.get("/health")
def health():
    return {"status": "online"}

@app.post("/chat")
def chat(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    if request.provider not in ["local", "cloud"]:
        raise HTTPException(status_code=400, detail="Invalid provider")

    try:
        response = run_agent(request.message, request.provider)
        return {"response": response}
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))
@app.get("/files")
def get_workspace_files():
    try:
        result = list_files(".")
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))
@app.get("/reports")   
def get_reports():
    reports = []

    for file in REPORTS_DIR.iterdir():
        if file.is_file() and file.suffix.lower() in [".xlsx", ".csv", ".pdf"]:
            reports.append({
                "name": file.name,
                "path": str(file),
                "type": file.suffix.lower(),
                "size_kb": round(file.stat().st_size / 1024, 2)
            })

    return {
        "count": len(reports),
        "reports": reports
    }


@app.post("/reports/generate")
def generate_report():
    try:
        result = generate_ecommerce_report()

        if result.get("status") != "success":
            raise HTTPException(status_code=500, detail=str(result))

        return result

    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))