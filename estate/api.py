"""Local, single-worker demo. Keep conversation content out of access logs."""

import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from copy import deepcopy
from threading import RLock
from typing import Annotated

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from .catalog import ROOT
from .flow import CHOICES, Session, graph

app = FastAPI(title="Ashcombe & Rowe | Enquiries")
sessions = {}
lock = RLock()


class Message(BaseModel):
    session: str = ""
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)
    ]


def save(s):
    with closing(sqlite3.connect(os.getenv("LEAD_DB", "leads.sqlite"))) as con, con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS leads (created TEXT DEFAULT CURRENT_TIMESTAMP, name TEXT, intent TEXT, category TEXT, budget INTEGER, postcode TEXT, properties TEXT, phone TEXT, email TEXT)"
        )
        con.execute(
            "INSERT INTO leads(name,intent,category,budget,postcode,properties,phone,email) VALUES(?,?,?,?,?,?,?,?)",
            (
                s.name,
                s.intent,
                s.category,
                s.budget,
                s.area,
                json.dumps(s.matches),
                s.phone,
                s.email,
            ),
        )


@app.post("/api/chat")
def chat(message: Message):
    start = time.monotonic()
    with lock:
        for key, (_, updated, _) in list(sessions.items()):
            if start - updated > 1800:
                del sessions[key]
        key = message.session or secrets.token_urlsafe(32)
        if message.session and key not in sessions:
            raise HTTPException(410, "Session expired")
        if key not in sessions:
            sessions[key] = (Session(), start, RLock())
        mutex = sessions[key][2]
    with mutex:
        state = deepcopy(sessions[key][0])
        result = graph.invoke(dict(state=state, text=message.text))
        state = result["state"]
        if result.get("save"):
            save(state)
        with lock:
            sessions[key] = (state, time.monotonic(), mutex)
        return dict(
            session=key,
            reply=result["reply"],
            step=state.step,
            choices=CHOICES.get(state.step, []),
            elapsed_ms=round((time.monotonic() - start) * 1000),
        )


app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
