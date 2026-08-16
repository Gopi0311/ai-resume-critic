"""
database/database.py

Minimal SQLite access layer for analysis history + analytics. No ORM —
the schema is small enough that plain sqlite3 + short helper functions
stay more readable than adding a dependency.

Every public function catches sqlite3 errors and returns a clean
failure signal instead of raising, so a corrupt/locked DB degrades the
History and Analytics pages gracefully rather than crashing the app.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from database.models import SCHEMA, AnalysisRecord

DB_PATH = Path(__file__).resolve().parent / "resumex.db"


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH, timeout=5)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> bool:
    """Create the analyses table if it doesn't exist. Safe to call every run."""
    try:
        with _connect() as conn:
            conn.executescript(SCHEMA)
        return True
    except sqlite3.Error:
        return False


def save_analysis(
    resume_name: str,
    target_job: str,
    experience_level: str,
    analysis_result: dict[str, Any],
    analysis_id: str | None = None,
) -> str | None:
    """Persist one analysis. Returns the record id on success, None on failure."""
    record = AnalysisRecord(
        id=analysis_id or str(uuid.uuid4()),
        resume_name=resume_name or "Untitled resume",
        target_job=target_job or "Unspecified role",
        experience_level=experience_level or "Unspecified",
        overall_score=int(analysis_result.get("overall_score", 0)),
        ats_score=int(analysis_result.get("ats_score", 0)),
        keyword_score=int(analysis_result.get("keyword_match_score", 0)),
        skills_score=int(analysis_result.get("skills_score", 0)),
        created_at=datetime.now(timezone.utc).isoformat(),
        result_json=json.dumps(analysis_result),
        missing_keywords_json=json.dumps(analysis_result.get("missing_keywords", [])),
    )
    try:
        with _connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO analyses
                    (id, resume_name, target_job, experience_level, overall_score,
                     ats_score, keyword_score, skills_score, created_at, result_json,
                     missing_keywords_json)
                VALUES (:id, :resume_name, :target_job, :experience_level, :overall_score,
                        :ats_score, :keyword_score, :skills_score, :created_at, :result_json,
                        :missing_keywords_json)
                """,
                asdict(record),
            )
        return record.id
    except sqlite3.Error:
        return None


def list_analyses(limit: int = 50) -> list[dict[str, Any]]:
    """Return recent analyses (without the full result_json) for the History list view."""
    try:
        with _connect() as conn:
            rows = conn.execute(
                """
                SELECT id, resume_name, target_job, experience_level,
                       overall_score, ats_score, keyword_score, skills_score, created_at
                FROM analyses
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error:
        return []


def get_analysis(analysis_id: str) -> dict[str, Any] | None:
    """Return one full saved analysis (including the parsed result dict), or None."""
    try:
        with _connect() as conn:
            row = conn.execute(
                "SELECT * FROM analyses WHERE id = ?", (analysis_id,)
            ).fetchone()
        if row is None:
            return None
        data = dict(row)
        data["result"] = json.loads(data.pop("result_json"))
        data["missing_keywords"] = json.loads(data.pop("missing_keywords_json") or "[]")
        return data
    except (sqlite3.Error, json.JSONDecodeError):
        return None


def delete_analysis(analysis_id: str) -> bool:
    try:
        with _connect() as conn:
            conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
        return True
    except sqlite3.Error:
        return False


def get_analytics_summary() -> dict[str, Any]:
    """Aggregate stats for the Analytics page: totals, averages, best score."""
    try:
        with _connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    AVG(ats_score) AS avg_ats,
                    MAX(ats_score) AS best_ats,
                    AVG(keyword_score) AS avg_keyword
                FROM analyses
                """
            ).fetchone()
        if row is None or row["total"] == 0:
            return {"total": 0, "avg_ats": 0, "best_ats": 0, "avg_keyword": 0}
        return {
            "total": row["total"],
            "avg_ats": round(row["avg_ats"] or 0, 1),
            "best_ats": row["best_ats"] or 0,
            "avg_keyword": round(row["avg_keyword"] or 0, 1),
        }
    except sqlite3.Error:
        return {"total": 0, "avg_ats": 0, "best_ats": 0, "avg_keyword": 0}


def get_most_missing_skills(top_n: int = 8) -> list[dict[str, Any]]:
    """Tally missing_keywords across every saved analysis for the Analytics chart."""
    try:
        with _connect() as conn:
            rows = conn.execute("SELECT missing_keywords_json FROM analyses").fetchall()
    except sqlite3.Error:
        return []

    counts: dict[str, int] = {}
    for row in rows:
        try:
            keywords = json.loads(row["missing_keywords_json"] or "[]")
        except json.JSONDecodeError:
            continue
        for kw in keywords:
            skill = kw.get("skill") if isinstance(kw, dict) else kw
            if not skill:
                continue
            counts[skill] = counts.get(skill, 0) + 1

    ranked = sorted(counts.items(), key=lambda item: item[1], reverse=True)[:top_n]
    return [{"Skill": skill, "Count": count} for skill, count in ranked]
