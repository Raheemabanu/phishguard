import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import Column, DateTime, Float, Integer, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Session

from features import extract, normalize, reasons

BASE = Path(__file__).parent
engine = create_engine(os.getenv("DATABASE_URL", f"sqlite:///{BASE / 'history.db'}"))

# Exact host names only, so amazon.com.evil.top does not match
SITES = ["google.com", "google.co.in", "amazon.com", "amazon.in", "flipkart.com",
         "wikipedia.org", "en.wikipedia.org", "youtube.com", "github.com",
         "microsoft.com", "annauniv.edu"]
TRUSTED = set(SITES) | {"www." + s for s in SITES}


class Base(DeclarativeBase):
    pass


class Scan(Base):
    __tablename__ = "scans"
    id = Column(Integer, primary_key=True)
    url = Column(String(2048))
    risk = Column(Float)
    verdict = Column(String(20))
    created = Column(DateTime, default=lambda: datetime.now(timezone.utc))


Base.metadata.create_all(engine)
model = joblib.load(BASE / "model.joblib")
app = FastAPI(title="PhishGuard")


class UrlIn(BaseModel):
    url: str = Field(min_length=4, max_length=2000)


@app.post("/api/analyze")
def analyze(data: UrlIn):
    try:
        url = normalize(data.url)
        feats = extract(url)
        host = urlparse(url).hostname
    except ValueError:
        raise HTTPException(400, "That URL is not valid")
    prob = model.predict_proba(pd.DataFrame([feats]))[0][list(model.classes_).index(1)]
    risk = round(float(prob) * 100, 1)
    found = reasons(feats)
    if host in TRUSTED and "@" not in url:
        risk = min(risk, 10.0)
        found = ["This website is on the trusted list"]
    verdict = "High risk" if risk >= 70 else "Suspicious" if risk >= 40 else "Low risk"
    with Session(engine) as db:
        db.add(Scan(url=url, risk=risk, verdict=verdict))
        db.commit()
    return {"url": url, "risk": risk, "verdict": verdict, "reasons": found}


@app.get("/api/history")
def history():
    with Session(engine) as db:
        rows = db.scalars(select(Scan).order_by(Scan.id.desc()).limit(10))
        return [{"url": r.url, "risk": r.risk, "verdict": r.verdict} for r in rows]


app.mount("/", StaticFiles(directory=BASE.parent / "frontend", html=True), name="frontend")


