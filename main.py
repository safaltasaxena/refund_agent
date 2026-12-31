import os
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from database import init_db, get_db
from agent import chat
from tools import set_chaos_mode, get_chaos_mode, execute_refund

app = FastAPI(title="OpsLedger")

app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")


class ChatRequest(BaseModel):
    message: str
    history: list[dict] = []


class RefundConfirmRequest(BaseModel):
    order_id: str
    amount: float
    reason: str
    idempotency_key: str = None


class ChaosModeRequest(BaseModel):
    enabled: bool


@app.on_event("startup")
def startup():
    init_db()


@app.get("/", response_class=HTMLResponse)
def index():
    with open(os.path.join(os.path.dirname(__file__), "static", "index.html")) as f:
        return f.read()


@app.post("/api/chat")
def api_chat(req: ChatRequest):
    messages = [{"role": "user", "content": req.message}]
    result = chat(messages, req.history)
    return JSONResponse(content=result)


@app.post("/api/confirm-refund")
def api_confirm_refund(req: RefundConfirmRequest):
    result = execute_refund(req.order_id, req.amount, req.reason, req.idempotency_key)
    return JSONResponse(content=result)


@app.post("/api/chaos-mode")
def api_chaos_mode(req: ChaosModeRequest):
    set_chaos_mode(req.enabled)
    return {"chaos_mode": get_chaos_mode()}


@app.get("/api/chaos-mode")
def api_get_chaos_mode():
    return {"chaos_mode": get_chaos_mode()}


@app.get("/api/orders")
def api_orders():
    conn = get_db()
    orders = conn.execute(
        "SELECT o.*, c.name as customer_name, c.tier as customer_tier "
        "FROM orders o JOIN customers c ON o.customer_id = c.id ORDER BY o.order_date DESC"
    ).fetchall()
    conn.close()
    return [dict(o) for o in orders]


@app.get("/api/refunds")
def api_refunds():
    conn = get_db()
    refunds = conn.execute("SELECT * FROM refunds ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in refunds]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=int(os.environ.get("PORT", 8000)), reload=False)
