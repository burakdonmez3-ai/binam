"""Demo API for Bina Kartı. Uses SQLite so the flow works without cloud setup."""

from __future__ import annotations

import json
import os
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


DB_PATH = Path(os.getenv("DATABASE_PATH", "data/bina_karti_demo.sqlite3"))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="Bina Kartı Demo API", version="0.2.0")
cors_origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "*").split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def db():
    connection = sqlite3.connect(DB_PATH, timeout=20)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    with db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS buildings (
              id TEXT PRIMARY KEY, name TEXT NOT NULL, address TEXT NOT NULL,
              latitude REAL NOT NULL, longitude REAL NOT NULL,
              manager_device_id TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS apartments (
              id TEXT PRIMARY KEY, building_id TEXT NOT NULL REFERENCES buildings(id),
              floor INTEGER NOT NULL, number TEXT NOT NULL, join_code TEXT NOT NULL UNIQUE,
              UNIQUE(building_id, floor, number)
            );
            CREATE TABLE IF NOT EXISTS residents (
              id TEXT PRIMARY KEY, apartment_id TEXT NOT NULL REFERENCES apartments(id),
              display_name TEXT NOT NULL, device_id TEXT NOT NULL, joined_at TEXT NOT NULL,
              UNIQUE(apartment_id, device_id)
            );
            CREATE TABLE IF NOT EXISTS incidents (
              id TEXT PRIMARY KEY, building_id TEXT NOT NULL REFERENCES buildings(id),
              kind TEXT NOT NULL, state TEXT NOT NULL, created_at TEXT NOT NULL, ended_at TEXT
            );
            CREATE TABLE IF NOT EXISTS dependents (
              id TEXT PRIMARY KEY, apartment_id TEXT NOT NULL REFERENCES apartments(id),
              display_name TEXT NOT NULL, created_at TEXT NOT NULL,
              UNIQUE(apartment_id, display_name)
            );
            CREATE UNIQUE INDEX IF NOT EXISTS one_active_incident_per_building
              ON incidents(building_id) WHERE state='active';
            CREATE TABLE IF NOT EXISTS checkins (
              id TEXT PRIMARY KEY, incident_id TEXT NOT NULL REFERENCES incidents(id),
              resident_id TEXT NOT NULL REFERENCES residents(id), status TEXT NOT NULL,
              details TEXT NOT NULL, created_at TEXT NOT NULL,
              UNIQUE(incident_id, resident_id)
            );
            CREATE TABLE IF NOT EXISTS events (
              id INTEGER PRIMARY KEY AUTOINCREMENT, building_id TEXT NOT NULL,
              incident_id TEXT NOT NULL, kind TEXT NOT NULL, created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS dependent_checkins (
              id TEXT PRIMARY KEY, incident_id TEXT NOT NULL REFERENCES incidents(id),
              dependent_id TEXT NOT NULL REFERENCES dependents(id),
              reported_by_id TEXT NOT NULL REFERENCES residents(id), status TEXT NOT NULL,
              details TEXT NOT NULL, created_at TEXT NOT NULL,
              UNIQUE(incident_id, dependent_id)
            );
            CREATE TABLE IF NOT EXISTS neighbor_observations (
              id TEXT PRIMARY KEY, incident_id TEXT NOT NULL REFERENCES incidents(id),
              target_kind TEXT NOT NULL, target_id TEXT NOT NULL,
              observer_id TEXT NOT NULL REFERENCES residents(id),
              status TEXT NOT NULL CHECK(status IN ('seen','not_seen')),
              created_at TEXT NOT NULL,
              UNIQUE(incident_id, target_kind, target_id, observer_id)
            );
            CREATE INDEX IF NOT EXISTS events_building_id ON events(building_id, id);
            """
        )


@app.on_event("startup")
def startup() -> None:
    init_db()


class ApartmentInput(BaseModel):
    floor: int
    number: str = Field(min_length=1, max_length=12)


class BuildingInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    address: str = Field(min_length=3, max_length=240)
    manager_device_id: str = Field(min_length=6, max_length=100)
    latitude: float = Field(default=40.756, ge=-90, le=90)
    longitude: float = Field(default=30.366, ge=-180, le=180)
    apartments: list[ApartmentInput] = Field(min_length=1, max_length=500)


class JoinInput(BaseModel):
    code: str = Field(min_length=8, max_length=8)
    display_name: str = Field(min_length=1, max_length=80)
    device_id: str = Field(min_length=6, max_length=100)


class DependentStatusInput(BaseModel):
    display_name: str = Field(min_length=1, max_length=80)
    status: Literal["safe", "need_help", "not_in_building"]


class CheckInInput(BaseModel):
    resident_id: str
    status: Literal["safe", "need_help", "not_in_building"]
    details: str = Field(default="", max_length=500)
    dependent_names: list[str] = Field(default_factory=list, max_length=30)
    dependent_statuses: list[DependentStatusInput] = Field(default_factory=list, max_length=30)


class NeighborObservationInput(BaseModel):
    observer_id: str
    target_id: str
    target_kind: Literal["resident", "dependent"]
    status: Literal["seen", "not_seen"]


def dictrow(row: sqlite3.Row | None) -> dict | None:
    return dict(row) if row else None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "database": "sqlite"}


@app.post("/api/buildings")
def create_building(payload: BuildingInput) -> dict:
    building_id = str(uuid.uuid4())
    with db() as conn:
        conn.execute(
            "INSERT INTO buildings VALUES (?, ?, ?, ?, ?, ?, ?)",
            (building_id, payload.name, payload.address, payload.latitude,
             payload.longitude, payload.manager_device_id, now()),
        )
        apartments = []
        for item in payload.apartments:
            apartment_id = str(uuid.uuid4())
            code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
            conn.execute(
                "INSERT INTO apartments VALUES (?, ?, ?, ?, ?)",
                (apartment_id, building_id, item.floor, item.number, code),
            )
            apartments.append({"id": apartment_id, "floor": item.floor,
                               "number": item.number, "code": code,
                               "joined_count": 0})
    return {"id": building_id, "name": payload.name, "address": payload.address,
            "latitude": payload.latitude, "longitude": payload.longitude,
            "apartments": apartments}


@app.post("/api/join")
def join_apartment(payload: JoinInput) -> dict:
    code = payload.code.upper().strip()
    with db() as conn:
        apartment = conn.execute(
            "SELECT a.*, b.id AS bid, b.name AS building_name, b.address "
            "FROM apartments a JOIN buildings b ON b.id=a.building_id WHERE a.join_code=?",
            (code,),
        ).fetchone()
        if not apartment:
            raise HTTPException(404, "Bu daire kodu bulunamadı.")
        resident = conn.execute(
            "SELECT * FROM residents WHERE apartment_id=? AND device_id=?",
            (apartment["id"], payload.device_id),
        ).fetchone()
        if resident:
            conn.execute("UPDATE residents SET display_name=? WHERE id=?",
                         (payload.display_name.strip(), resident["id"]))
            resident_id = resident["id"]
        else:
            resident_id = str(uuid.uuid4())
            conn.execute("INSERT INTO residents VALUES (?, ?, ?, ?, ?)",
                         (resident_id, apartment["id"], payload.display_name.strip(),
                          payload.device_id, now()))
        return {"resident_id": resident_id, "apartment_id": apartment["id"],
                "building_id": apartment["bid"], "building_name": apartment["building_name"],
                "address": apartment["address"], "floor": apartment["floor"],
                "apartment_number": apartment["number"], "display_name": payload.display_name.strip()}


@app.get("/api/buildings/{building_id}")
def get_building(building_id: str) -> dict:
    with db() as conn:
        building = conn.execute("SELECT * FROM buildings WHERE id=?", (building_id,)).fetchone()
        if not building:
            raise HTTPException(404, "Bina bulunamadı.")
        apartments = conn.execute(
            "SELECT a.id,a.floor,a.number,a.join_code,COUNT(r.id) AS joined_count "
            "FROM apartments a LEFT JOIN residents r ON r.apartment_id=a.id "
            "WHERE a.building_id=? GROUP BY a.id ORDER BY a.floor,a.number", (building_id,)
        ).fetchall()
        return {**dictrow(building), "apartments": [dictrow(a) for a in apartments]}


@app.post("/api/apartments/{apartment_id}/renew-code")
def renew_code(apartment_id: str) -> dict:
    code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
    with db() as conn:
        apartment = conn.execute("SELECT id FROM apartments WHERE id=?", (apartment_id,)).fetchone()
        if not apartment:
            raise HTTPException(404, "Daire bulunamadı.")
        conn.execute("UPDATE apartments SET join_code=? WHERE id=?", (code, apartment_id))
    return {"apartment_id": apartment_id, "code": code}


@app.post("/api/buildings/{building_id}/incidents/simulate")
def simulate_earthquake(building_id: str) -> dict:
    with db() as conn:
        building = conn.execute("SELECT id FROM buildings WHERE id=?", (building_id,)).fetchone()
        if not building:
            raise HTTPException(404, "Bina bulunamadı.")
        current = conn.execute(
            "SELECT * FROM incidents WHERE building_id=? AND state='active'", (building_id,)
        ).fetchone()
        if current:
            return {**dictrow(current), "already_active": True}
        incident_id, created_at = str(uuid.uuid4()), now()
        conn.execute("INSERT INTO incidents VALUES (?, ?, 'earthquake_simulation', 'active', ?, NULL)",
                     (incident_id, building_id, created_at))
        conn.execute("INSERT INTO events(building_id,incident_id,kind,created_at) VALUES(?,?,?,?)",
                     (building_id, incident_id, "earthquake_started", created_at))
        return {"id": incident_id, "building_id": building_id, "kind": "earthquake_simulation",
                "state": "active", "created_at": created_at,
                "message": "Deprem simülasyonu başladı. Yanıt vermeyen sakinlerin durumu teyit bekliyor."}


@app.post("/api/incidents/{incident_id}/check-ins")
def submit_checkin(incident_id: str, payload: CheckInInput) -> dict:
    with db() as conn:
        incident = conn.execute("SELECT * FROM incidents WHERE id=? AND state='active'",
                                (incident_id,)).fetchone()
        if not incident:
            raise HTTPException(404, "Aktif deprem oturumu bulunamadı.")
        resident = conn.execute("SELECT * FROM residents WHERE id=?", (payload.resident_id,)).fetchone()
        if not resident or conn.execute(
            "SELECT building_id FROM apartments WHERE id=?", (resident["apartment_id"],)
        ).fetchone()["building_id"] != incident["building_id"]:
            raise HTTPException(403, "Bu sakin bu binaya bağlı değil.")
        timestamp = now()
        conn.execute(
            "INSERT INTO checkins VALUES (?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(incident_id,resident_id) DO UPDATE SET status=excluded.status,"
            "details=excluded.details,created_at=excluded.created_at",
            (str(uuid.uuid4()), incident_id, payload.resident_id, payload.status,
             payload.details.strip(), timestamp),
        )
        apartment_id = resident["apartment_id"]
        dependent_count = 0
        dependent_reports = payload.dependent_statuses or [
            DependentStatusInput(display_name=name, status=payload.status)
            for name in payload.dependent_names
        ]
        for dependent_report in dependent_reports:
            name = dependent_report.display_name.strip()[:80]
            if not name:
                continue
            conn.execute("INSERT OR IGNORE INTO dependents VALUES (?, ?, ?, ?)",
                         (str(uuid.uuid4()), apartment_id, name, timestamp))
            dependent = conn.execute("SELECT id FROM dependents WHERE apartment_id=? AND display_name=?",
                                     (apartment_id, name)).fetchone()
            conn.execute(
                "INSERT INTO dependent_checkins VALUES (?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(incident_id,dependent_id) DO UPDATE SET status=excluded.status,"
                "details=excluded.details,reported_by_id=excluded.reported_by_id,created_at=excluded.created_at",
                (str(uuid.uuid4()), incident_id, dependent["id"], payload.resident_id,
                 dependent_report.status, payload.details.strip(), timestamp),
            )
            dependent_count += 1
        conn.execute("INSERT INTO events(building_id,incident_id,kind,created_at) VALUES(?,?,?,?)",
                     (incident["building_id"], incident_id, "status_updated", timestamp))
        return {"incident_id": incident_id, "resident_id": payload.resident_id,
                "status": payload.status, "dependent_count": dependent_count,
                "created_at": timestamp}


@app.post("/api/incidents/{incident_id}/observations")
def submit_neighbor_observation(incident_id: str, payload: NeighborObservationInput) -> dict:
    with db() as conn:
        incident = conn.execute(
            "SELECT * FROM incidents WHERE id=? AND state='active'", (incident_id,)
        ).fetchone()
        if not incident:
            raise HTTPException(404, "Aktif deprem oturumu bulunamadı.")
        observer = conn.execute(
            "SELECT apartment_id FROM residents WHERE id=?", (payload.observer_id,)
        ).fetchone()
        if not observer:
            raise HTTPException(403, "Gözlemci hesabı bulunamadı.")
        observer_building = conn.execute(
            "SELECT building_id FROM apartments WHERE id=?", (observer["apartment_id"],)
        ).fetchone()
        if not observer_building or observer_building["building_id"] != incident["building_id"]:
            raise HTTPException(403, "Bu kişi deprem binasına bağlı değil.")

        target_table = "residents" if payload.target_kind == "resident" else "dependents"
        target = conn.execute(
            f"SELECT apartment_id FROM {target_table} WHERE id=?", (payload.target_id,)
        ).fetchone()
        if not target:
            raise HTTPException(404, "Gözlemlenecek kişi bulunamadı.")
        target_building = conn.execute(
            "SELECT building_id FROM apartments WHERE id=?", (target["apartment_id"],)
        ).fetchone()
        if not target_building or target_building["building_id"] != incident["building_id"]:
            raise HTTPException(403, "Bu kişi aynı binada değil.")

        timestamp = now()
        conn.execute(
            "INSERT INTO neighbor_observations VALUES (?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(incident_id,target_kind,target_id,observer_id) DO UPDATE SET "
            "status=excluded.status,created_at=excluded.created_at",
            (str(uuid.uuid4()), incident_id, payload.target_kind, payload.target_id,
             payload.observer_id, payload.status, timestamp),
        )
        conn.execute(
            "INSERT INTO events(building_id,incident_id,kind,created_at) VALUES(?,?,?,?)",
            (incident["building_id"], incident_id, "status_updated", timestamp),
        )
        return {"incident_id": incident_id, "target_id": payload.target_id,
                "target_kind": payload.target_kind, "status": payload.status,
                "created_at": timestamp}


@app.get("/api/buildings/{building_id}/status")
def building_status(building_id: str) -> dict:
    with db() as conn:
        building = conn.execute("SELECT * FROM buildings WHERE id=?", (building_id,)).fetchone()
        if not building:
            raise HTTPException(404, "Bina bulunamadı.")
        incident = conn.execute("SELECT * FROM incidents WHERE building_id=? AND state='active'",
                                (building_id,)).fetchone()
        apartments = conn.execute(
            "SELECT * FROM apartments WHERE building_id=? ORDER BY floor,number", (building_id,)
        ).fetchall()
        result, summary = [], {"safe": 0, "need_help": 0, "not_in_building": 0, "no_response": 0}
        for apartment in apartments:
            members = conn.execute(
                "SELECT r.id,r.display_name,c.status,c.details,c.created_at FROM residents r "
                "LEFT JOIN checkins c ON c.resident_id=r.id AND c.incident_id=? "
                "WHERE r.apartment_id=? ORDER BY r.joined_at", (incident["id"] if incident else "", apartment["id"])
            ).fetchall()
            people = []
            for member in members:
                status = member["status"] or ("no_response" if incident else "not_reported")
                if incident:
                    summary[status] += 1
                observation = conn.execute(
                    "SELECT status,created_at FROM neighbor_observations "
                    "WHERE incident_id=? AND target_kind='resident' AND target_id=? "
                    "ORDER BY created_at DESC LIMIT 1",
                    (incident["id"] if incident else "", member["id"]),
                ).fetchone()
                people.append({"id": member["id"], "name": member["display_name"],
                               "status": status, "details": member["details"] or "",
                               "updated_at": member["created_at"],
                               "neighbor_observation": observation["status"] if observation else None,
                               "observed_at": observation["created_at"] if observation else None})
            dependents = conn.execute(
                "SELECT d.id,d.display_name,c.status,c.details,c.created_at FROM dependents d "
                "LEFT JOIN dependent_checkins c ON c.dependent_id=d.id AND c.incident_id=? "
                "WHERE d.apartment_id=? ORDER BY d.created_at",
                (incident["id"] if incident else "", apartment["id"]),
            ).fetchall()
            for member in dependents:
                status = member["status"] or ("no_response" if incident else "not_reported")
                if incident:
                    summary[status] += 1
                observation = conn.execute(
                    "SELECT status,created_at FROM neighbor_observations "
                    "WHERE incident_id=? AND target_kind='dependent' AND target_id=? "
                    "ORDER BY created_at DESC LIMIT 1",
                    (incident["id"] if incident else "", member["id"]),
                ).fetchone()
                people.append({"id": member["id"], "name": member["display_name"],
                               "status": status, "details": member["details"] or "",
                               "updated_at": member["created_at"], "is_dependent": True,
                               "neighbor_observation": observation["status"] if observation else None,
                               "observed_at": observation["created_at"] if observation else None})
            if incident and not people:
                apartment_status = "no_response"
            elif people and all(p["status"] == "safe" for p in people):
                apartment_status = "safe"
            elif any(p["status"] == "need_help" for p in people):
                apartment_status = "need_help"
            elif any(p["neighbor_observation"] == "seen" for p in people):
                apartment_status = "probable"
            else:
                apartment_status = "mixed"
            result.append({"id": apartment["id"], "floor": apartment["floor"],
                           "number": apartment["number"], "members": people,
                           "joined_count": len(people),
                           "status": apartment_status})
        return {"building": {"id": building["id"], "name": building["name"],
                             "address": building["address"], "latitude": building["latitude"],
                             "longitude": building["longitude"]},
                "incident": dictrow(incident), "summary": summary, "apartments": result}


@app.get("/api/events")
def poll_events(device_id: str, after_id: int = 0) -> dict:
    with db() as conn:
        rows = conn.execute(
            "SELECT e.* FROM events e JOIN residents r ON r.device_id=? "
            "JOIN apartments a ON a.id=r.apartment_id AND a.building_id=e.building_id "
            "JOIN incidents i ON i.id=e.incident_id AND i.state='active' "
            "WHERE e.id>? ORDER BY e.id LIMIT 100", (device_id, after_id)
        ).fetchall()
        events = [dictrow(row) for row in rows]
        return {"events": events, "last_id": events[-1]["id"] if events else after_id}


@app.get("/api/map/heat")
def map_heat() -> dict:
    with db() as conn:
        buildings = conn.execute("SELECT * FROM buildings").fetchall()
        features = []
        for building in buildings:
            active = conn.execute("SELECT id FROM incidents WHERE building_id=? AND state='active'",
                                  (building["id"],)).fetchone()
            total = conn.execute("SELECT COUNT(*) FROM residents r JOIN apartments a "
                                 "ON a.id=r.apartment_id WHERE a.building_id=?",
                                 (building["id"],)).fetchone()[0]
            total += conn.execute("SELECT COUNT(*) FROM dependents d JOIN apartments a "
                                  "ON a.id=d.apartment_id WHERE a.building_id=?",
                                  (building["id"],)).fetchone()[0]
            reports = conn.execute("SELECT COUNT(*) FROM checkins c JOIN residents r ON r.id=c.resident_id "
                                   "JOIN apartments a ON a.id=r.apartment_id WHERE a.building_id=? "
                                   "AND c.incident_id=?", (building["id"], active["id"] if active else "")).fetchone()[0]
            reports += conn.execute("SELECT COUNT(*) FROM dependent_checkins c JOIN dependents d "
                                    "ON d.id=c.dependent_id JOIN apartments a ON a.id=d.apartment_id "
                                    "WHERE a.building_id=? AND c.incident_id=?",
                                    (building["id"], active["id"] if active else "")).fetchone()[0]
            unconfirmed = max(total - reports, 0) if active else 0
            features.append({"id": building["id"], "name": building["name"],
                             "latitude": building["latitude"], "longitude": building["longitude"],
                             "households": total, "reports": reports,
                             "unconfirmed": unconfirmed,
                             "incident_active": bool(active)})
        return {"features": features, "updated_at": now()}


@app.post("/api/incidents/{incident_id}/end")
def end_incident(incident_id: str) -> dict:
    with db() as conn:
        incident = conn.execute("SELECT * FROM incidents WHERE id=? AND state='active'",
                                (incident_id,)).fetchone()
        if not incident:
            raise HTTPException(404, "Aktif oturum bulunamadı.")
        ended = now()
        conn.execute("UPDATE incidents SET state='ended',ended_at=? WHERE id=?", (ended, incident_id))
        conn.execute("INSERT INTO events(building_id,incident_id,kind,created_at) VALUES(?,?,?,?)",
                     (incident["building_id"], incident_id, "earthquake_ended", ended))
        return {"id": incident_id, "state": "ended", "ended_at": ended}
