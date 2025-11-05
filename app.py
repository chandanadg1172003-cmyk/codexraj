import time
import psutil
import sqlite3
import bcrypt
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from typing import Optional
import secrets

app = FastAPI(title="CodeXRay Observability & Security Microservice")

conn = sqlite3.connect("system.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password_hash TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    username TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metric TEXT,
    value REAL,
    threshold REAL,
    timestamp REAL
)
""")

conn.commit()

class RegisterUser(BaseModel):
    username: str
    password: str

class LoginUser(BaseModel):
    username: str
    password: str

@app.post("/register")
def register(user: RegisterUser):
    hashed = bcrypt.hashpw(user.password.encode(), bcrypt.gensalt()).decode()
    try:
        cur.execute("INSERT INTO users VALUES (?, ?)", (user.username, hashed))
        conn.commit()
    except:
        raise HTTPException(status_code=400, detail="User already exists")
    return {"message": "User registered successfully"}

@app.post("/login")
def login(user: LoginUser):
    cur.execute("SELECT password_hash FROM users WHERE username=?", (user.username,))
    row = cur.fetchone()
    if not row or not bcrypt.checkpw(user.password.encode(), row[0].encode()):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    session_id = secrets.token_hex(16)
    cur.execute("INSERT INTO sessions VALUES (?, ?)", (session_id, user.username))
    conn.commit()
    return {"session_id": session_id}

def validate_session(session_id: str):
    cur.execute("SELECT username FROM sessions WHERE session_id=?", (session_id,))
    return cur.fetchone()

CPU_THRESHOLD = 80.0
MEM_THRESHOLD = 75.0

def check_metrics():
    cpu = psutil.cpu_percent()
    mem = psutil.virtual_memory().percent
    alerts = []
    if cpu > CPU_THRESHOLD:
        alerts.append(("CPU", cpu, CPU_THRESHOLD))
    if mem > MEM_THRESHOLD:
        alerts.append(("Memory", mem, MEM_THRESHOLD))
    for metric, value, threshold in alerts:
        cur.execute("INSERT INTO alerts(metric, value, threshold, timestamp) VALUES (?, ?, ?, ?)",
                    (metric, value, threshold, time.time()))
    conn.commit()
    return {"cpu": cpu, "memory": mem, "alerts_triggered": alerts}

@app.get("/metrics")
def metrics(session_id: str):
    if not validate_session(session_id):
        raise HTTPException(status_code=401, detail="Invalid session")
    return check_metrics()

@app.get("/summary")
def summary(session_id: str):
    if not validate_session(session_id):
        raise HTTPException(status_code=401, detail="Invalid session")
    cur.execute("SELECT COUNT(*) FROM alerts")
    total_alerts = cur.fetchone()[0]
    cur.execute("SELECT metric, COUNT(*) FROM alerts GROUP BY metric")
    breakdown = dict(cur.fetchall())
    cur.execute("SELECT timestamp FROM alerts ORDER BY timestamp DESC LIMIT 10")
    last_alerts = [row[0] for row in cur.fetchall()]
    return {
        "total_alerts": total_alerts,
        "breakdown": breakdown,
        "last_10_timestamps": last_alerts
    }

@app.get("/")
def home():
    return {"message": "CodeXRay Observability Microservice Running"}