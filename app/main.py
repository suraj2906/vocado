
import hmac
import json
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, PlainTextResponse, Response
from pydantic import BaseModel

from . import agent, config, prompts, reports
from .brains import default_brain
from .channels import whatsapp
from .db import ThreadLocalConnection, connect, one, rows, tx
from .phone import normalize_uae
from .seed import seed_demo

WEB = Path(__file__).resolve().parent.parent / "web"


def create_app(db_path: str | None = None, brain=None) -> FastAPI:
    app = FastAPI(title="Vocado booking desk", version="0.1.0")
    path = db_path or config.db_path()
    conn = connect(path) if path == ":memory:" else ThreadLocalConnection(path)  # :memory: = single-thread demos only
    app.state.conn = conn
    app.state.brain = brain or default_brain()
    demo = seed_demo(conn) if config.env("VOCADO_SEED_DEMO", "1") == "1" else None
    if demo:
        print(f"[vocado] demo company '{demo['slug']}' api key: {demo['api_key']}")

    def company_by_slug(slug: str) -> dict:
        co = one(conn, "SELECT * FROM companies WHERE slug=?", (slug,))
        if not co:
            raise HTTPException(404, "unknown company")
        return co

    def auth(x_api_key: str | None = Header(default=None)) -> dict:
        co = one(conn, "SELECT * FROM companies WHERE api_key=?", (x_api_key or "",)) if x_api_key else None
        if not co:
            raise HTTPException(401, "missing or invalid X-API-Key")
        return co

    # ---------------- voice: a text-in/text-out turn endpoint your telephony bridge calls ----------------
    class VoiceTurn(BaseModel):
        call_id: str
        caller_phone: str = ""
        text: str

    @app.post("/api/voice/{slug}/turn")
    def voice_turn(slug: str, body: VoiceTurn, background: BackgroundTasks, x_voice_secret: str | None = Header(default=None)):
        expected = config.env("VOICE_SHARED_SECRET")
        if expected and not hmac.compare_digest(x_voice_secret or "", expected):
            raise HTTPException(401, "bad voice secret")
        co = company_by_slug(slug)
        phone = normalize_uae(body.caller_phone)
        r = agent.handle_message(conn, app.state.brain, co, "voice", body.call_id, phone, body.text)
        background.add_task(whatsapp.send_pending, conn, co["id"])
        # transfer_to is set only for emergencies (on-call technician); other hand-offs are callbacks.
        return {"reply": r["reply"], "conversation_id": r["conversation_id"], "transfer_to": r["transfer_to"], "end_call": False}

    @app.get("/api/voice/{slug}/greeting")
    def voice_greeting(slug: str, x_voice_secret: str | None = Header(default=None)):
        expected = config.env("VOICE_SHARED_SECRET")
        if expected and not hmac.compare_digest(x_voice_secret or "", expected):
            raise HTTPException(401, "bad voice secret")
        return prompts.greeting(company_by_slug(slug))

    # ---------------- WhatsApp ----------------
    @app.get("/webhook/whatsapp")
    def wa_verify(mode: str = Query("", alias="hub.mode"), token: str = Query("", alias="hub.verify_token"), challenge: str = Query("", alias="hub.challenge")):
        if mode == "subscribe" and hmac.compare_digest(token, config.env("WHATSAPP_VERIFY_TOKEN", "change-me")):
            return PlainTextResponse(challenge)
        raise HTTPException(403, "verification failed")

    @app.post("/webhook/whatsapp")
    async def wa_inbound(request: Request, background: BackgroundTasks):
        raw = await request.body()
        if not whatsapp.verify_signature(raw, request.headers.get("x-hub-signature-256")):
            raise HTTPException(401, "bad signature")
        handled = 0
        for m in whatsapp.parse_inbound(json.loads(raw or b"{}")):
            co = one(conn, "SELECT * FROM companies WHERE wa_phone_number_id=?", (m["phone_number_id"],))
            if not co:
                continue
            r = agent.handle_message(conn, app.state.brain, co, "whatsapp", m["from"], m["from"], m["text"])
            if r["reply"]:
                from . import tools
                tools.enqueue(conn, co["id"], m["from"], "agent_reply", r["reply"])
            handled += 1
        background.add_task(whatsapp.send_pending, conn)
        return {"handled": handled}  # always 200 so Meta does not retry-storm

    # ---------------- dashboard API (per-company key) ----------------
    @app.get("/api/me")
    def me(co: dict = Depends(auth)):
        return {"name": co["name"], "slug": co["slug"]}

    @app.get("/api/jobs")
    def jobs(co: dict = Depends(auth), status: str | None = None):
        q = ("SELECT j.*, t.name technician FROM jobs j LEFT JOIN technicians t ON t.id=j.technician_id WHERE j.company_id=?")
        args: list = [co["id"]]
        if status:
            q += " AND j.status=?"
            args.append(status)
        return rows(conn, q + " ORDER BY j.slot_start DESC LIMIT 200", tuple(args))

    class JobPatch(BaseModel):
        status: str | None = None
        technician_id: int | None = None

    @app.patch("/api/jobs/{job_id}")
    def patch_job(job_id: int, body: JobPatch, co: dict = Depends(auth)):
        j = one(conn, "SELECT * FROM jobs WHERE id=? AND company_id=?", (job_id, co["id"]))
        if not j:
            raise HTTPException(404, "job not found")
        if body.status and body.status not in ("booked", "dispatched", "done", "cancelled", "no_show"):
            raise HTTPException(400, "bad status")
        if body.technician_id is not None and not one(conn, "SELECT 1 x FROM technicians WHERE id=? AND company_id=?", (body.technician_id, co["id"])):
            raise HTTPException(400, "technician not in your company")
        with tx(conn):
            if body.status:
                conn.execute("UPDATE jobs SET status=? WHERE id=?", (body.status, job_id))
            if body.technician_id is not None:
                conn.execute("UPDATE jobs SET technician_id=? WHERE id=?", (body.technician_id, job_id))
        return one(conn, "SELECT * FROM jobs WHERE id=?", (job_id,))

    @app.get("/api/jobs.csv")
    def jobs_csv(co: dict = Depends(auth)):
        import csv
        import io
        cols = ["id", "slot_start", "status", "customer_name", "customer_phone", "area", "address", "service_code", "issue",
                "technician", "quote_aed", "fee_aed", "source", "created_at"]
        data = rows(conn, "SELECT j.*, t.name technician FROM jobs j LEFT JOIN technicians t ON t.id=j.technician_id WHERE j.company_id=? ORDER BY j.slot_start", (co["id"],))
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for d in data:
            # neutralise spreadsheet formula injection from customer-typed fields
            w.writerow({k: ("'" + v if isinstance(v, str) and v[:1] in "=+-@" else v) for k, v in d.items()})
        return Response(buf.getvalue(), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f"attachment; filename={co['slug']}-jobs.csv"})

    @app.get("/api/technicians")
    def technicians(co: dict = Depends(auth)):
        return rows(conn, "SELECT id,name,phone,areas,active FROM technicians WHERE company_id=?", (co["id"],))

    @app.get("/api/handoffs")
    def handoffs(co: dict = Depends(auth)):
        return rows(conn, "SELECT * FROM handoffs WHERE company_id=? ORDER BY id DESC LIMIT 100", (co["id"],))

    @app.get("/api/conversations")
    def conversations(co: dict = Depends(auth)):
        return rows(conn, "SELECT * FROM conversations WHERE company_id=? ORDER BY id DESC LIMIT 100", (co["id"],))

    @app.get("/api/conversations/{cid}/messages")
    def conv_messages(cid: int, co: dict = Depends(auth)):
        if not one(conn, "SELECT 1 x FROM conversations WHERE id=? AND company_id=?", (cid, co["id"])):
            raise HTTPException(404, "not found")
        out = []
        for m in rows(conn, "SELECT role,content,ts FROM messages WHERE conversation_id=? ORDER BY id", (cid,)):
            c = json.loads(m["content"])
            if isinstance(c, list):
                text = " ".join(b.get("text", "") for b in c if b.get("type") == "text")
                tool = [b["name"] for b in c if b.get("type") == "tool_use"]
                if not text and not tool:
                    continue
                out.append({"role": m["role"], "text": text, "tools": tool, "ts": m["ts"]})
            else:
                out.append({"role": m["role"], "text": c, "tools": [], "ts": m["ts"]})
        return out

    @app.get("/api/amc-leads")
    def amc(co: dict = Depends(auth)):
        return rows(conn, "SELECT * FROM amc_leads WHERE company_id=? ORDER BY id DESC LIMIT 100", (co["id"],))

    @app.get("/api/outbox")
    def outbox(co: dict = Depends(auth)):
        return rows(conn, "SELECT * FROM outbox WHERE company_id=? ORDER BY id DESC LIMIT 100", (co["id"],))

    @app.get("/api/report/weekly")
    def weekly(days: int = 7, co: dict = Depends(auth)):
        r = reports.weekly(conn, co["id"], max(1, min(days, 90)))
        return {**r, "text": reports.as_text(r)}

    # ---------------- demo chat (no auth; only for the seeded demo tenant) ----------------
    class DemoMsg(BaseModel):
        session: str
        text: str

    @app.post("/api/demo/chat")
    def demo_chat(body: DemoMsg):
        co = one(conn, "SELECT * FROM companies WHERE slug='demo-cool-air'")
        if not co:
            raise HTTPException(404, "demo disabled")
        r = agent.handle_message(conn, app.state.brain, co, "web-demo", body.session[:64], "+971500000099", body.text)
        return {"reply": r["reply"], "handed_off": r["handed_off"], "booked_job_id": r["booked_job_id"]}

    @app.get("/healthz")
    def health():
        return {"ok": True}

    @app.get("/")
    def dash():
        return FileResponse(WEB / "dashboard.html")

    return app


def app_factory() -> FastAPI:  # uvicorn --factory app.main:app_factory
    return create_app()
