from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from .config import DATABASE_PATH, DEFAULT_DNS, DEFAULT_SITES


def connect() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    return db


def initialize() -> None:
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS dns_servers (
            ip TEXT PRIMARY KEY, name TEXT NOT NULL)""")
        db.execute("""CREATE TABLE IF NOT EXISTS sites (
            url TEXT PRIMARY KEY)""")
        db.execute("""CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
            device TEXT NOT NULL, dns_name TEXT NOT NULL, dns_ip TEXT NOT NULL,
            domain TEXT NOT NULL, protocol TEXT NOT NULL, latency_ms REAL,
            success INTEGER NOT NULL, detail TEXT NOT NULL)""")
        if db.execute("SELECT COUNT(*) FROM dns_servers").fetchone()[0] == 0:
            db.executemany("INSERT OR IGNORE INTO dns_servers VALUES (?, ?)",
                           [(ip, name) for name, ip in DEFAULT_DNS])
        if db.execute("SELECT COUNT(*) FROM sites").fetchone()[0] == 0:
            db.executemany("INSERT OR IGNORE INTO sites VALUES (?)", [(s,) for s in DEFAULT_SITES])


def dns_servers() -> list[tuple[str, str]]:
    with connect() as db:
        return [(r["ip"], r["name"]) for r in db.execute("SELECT ip,name FROM dns_servers ORDER BY name")]


def add_dns(ip: str, name: str) -> None:
    with connect() as db:
        db.execute("INSERT OR REPLACE INTO dns_servers(ip,name) VALUES (?,?)", (ip, name))


def delete_dns(ip: str) -> bool:
    with connect() as db:
        cur = db.execute("DELETE FROM dns_servers WHERE ip=?", (ip,))
        return cur.rowcount > 0


def sites() -> list[str]:
    with connect() as db:
        return [r[0] for r in db.execute("SELECT url FROM sites ORDER BY url")]


def add_site(url: str) -> None:
    with connect() as db:
        db.execute("INSERT OR IGNORE INTO sites(url) VALUES (?)", (url,))


def save_result(device: str, dns_name: str, dns_ip: str, domain: str,
                protocol: str, latency_ms: float | None, success: bool, detail: str) -> None:
    with connect() as db:
        db.execute("""INSERT INTO results(created_at,device,dns_name,dns_ip,domain,
            protocol,latency_ms,success,detail) VALUES (?,?,?,?,?,?,?,?,?)""",
            (datetime.now(timezone.utc).isoformat(), device, dns_name, dns_ip, domain,
             protocol, latency_ms, int(success), detail))


def recent_results(limit: int = 12) -> list[sqlite3.Row]:
    with connect() as db:
        return list(db.execute("SELECT * FROM results ORDER BY id DESC LIMIT ?", (limit,)))
