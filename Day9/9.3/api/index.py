from fastapi import FastAPI, Request
from slack_bolt.adapter.fastapi import SlackRequestHandler

from app import app as bolt_app

api = FastAPI()
handler = SlackRequestHandler(bolt_app)


@api.post("/slack/events")
async def slack_events(req: Request):
    return await handler.handle(req)


@api.get("/")
async def health():
    return {"status": "ok"}


# Vercel looks for an ASGI variable named `app`
app = api