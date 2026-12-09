"""PostgreSQL database access and idempotent schema initialization."""

from datetime import date
import logging
from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.config import get_database_url

log = logging.getLogger("app.db")

TEST_RESULT_STATUSES = ("Geçti", "Kaldı", "Bloke")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS projects (
    id SERIAL PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS requirements (
    id SERIAL PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    code TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    priority TEXT NOT NULL DEFAULT 'Orta',
    status TEXT NOT NULL DEFAULT 'Taslak',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (project_id, code)
);

CREATE TABLE IF NOT EXISTS epics (
    id SERIAL PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'Açık',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sprints (
    id SERIAL PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    goal TEXT NOT NULL DEFAULT '',
    start_date DATE,
    end_date DATE,
    status TEXT NOT NULL DEFAULT 'Planlandı',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE requirements
    ADD COLUMN IF NOT EXISTS epic_id INTEGER REFERENCES epics(id) ON DELETE SET NULL;
ALTER TABLE requirements
    ADD COLUMN IF NOT EXISTS sprint_id INTEGER REFERENCES sprints(id) ON DELETE SET NULL;

CREATE TABLE IF NOT EXISTS test_cases (
    id SERIAL PRIMARY KEY,
    requirement_id INTEGER NOT NULL REFERENCES requirements(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    priority TEXT NOT NULL DEFAULT 'Orta',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS test_steps (
    id SERIAL PRIMARY KEY,
    test_case_id INTEGER NOT NULL REFERENCES test_cases(id) ON DELETE CASCADE,
    step_order INTEGER NOT NULL,
    action TEXT NOT NULL,
    expected_result TEXT NOT NULL DEFAULT '',
    UNIQUE (test_case_id, step_order)
);

CREATE TABLE IF NOT EXISTS test_results (
    id SERIAL PRIMARY KEY,
    test_case_id INTEGER NOT NULL REFERENCES test_cases(id) ON DELETE CASCADE,
    status TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    executed_by TEXT NOT NULL DEFAULT '',
    executed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_test_results_case_latest
    ON test_results (test_case_id, executed_at DESC, id DESC);
"""


def init_db() -> bool:
    """Create core tables if DATABASE_URL is configured; never crash if unset."""
    dsn = get_database_url()
    if not dsn:
        log.info("db: DATABASE_URL is not set; skipping table initialization")
        return False
    try:
        with psycopg.connect(dsn, connect_timeout=3) as conn:
            conn.execute(SCHEMA_SQL)
        log.info("db: schema initialized")
        return True
    except Exception as exc:
        log.warning("db: schema initialization failed (%s)", type(exc).__name__)
        return False


def check_db_status() -> dict[str, Any]:
    """Check whether DATABASE_URL is configured and reachable without leaking DSN."""
    dsn = get_database_url()
    if not dsn:
        return {"configured": False, "reachable": False, "detail": "Yapılandırılmadı"}
    try:
        with psycopg.connect(dsn, connect_timeout=3) as conn:
            conn.execute("SELECT 1")
        return {"configured": True, "reachable": True, "detail": "Erişilebilir"}
    except Exception as exc:
        log.warning("db: health check failed (%s)", type(exc).__name__)
        return {
            "configured": True,
            "reachable": False,
            "detail": f"Erişilemiyor ({type(exc).__name__})",
        }


def get_dashboard_counts() -> dict[str, int] | None:
    """Return project and requirement counts, or None if DB is unavailable."""
    dsn = get_database_url()
    if not dsn:
        return None
    try:
        with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
            proj_row = conn.execute("SELECT COUNT(*) AS cnt FROM projects").fetchone()
            req_row = conn.execute("SELECT COUNT(*) AS cnt FROM requirements").fetchone()
        return {
            "projects": int(proj_row["cnt"]) if proj_row else 0,
            "requirements": int(req_row["cnt"]) if req_row else 0,
        }
    except Exception as exc:
        log.warning("db: count query failed (%s)", type(exc).__name__)
        return None


def get_dashboard_summary_counts() -> dict[str, int] | None:
    """Return summary counts for every traceability level, or None without a DB."""
    dsn = get_database_url()
    if not dsn:
        return None
    try:
        with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
            row = conn.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM projects) AS projects,
                    (SELECT COUNT(*) FROM epics) AS epics,
                    (SELECT COUNT(*) FROM sprints) AS sprints,
                    (SELECT COUNT(*) FROM requirements) AS requirements,
                    (SELECT COUNT(*) FROM test_cases) AS test_cases,
                    (SELECT COUNT(*) FROM test_results) AS test_results
                """
            ).fetchone()
        if row is None:
            return None
        return {key: int(row[key]) for key in row}
    except Exception as exc:
        log.warning("db: summary count query failed (%s)", type(exc).__name__)
        return None


def list_projects() -> list[dict[str, Any]]:
    """Return all projects ordered by newest first."""
    dsn = get_database_url()
    if not dsn:
        return []
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        return list(
            conn.execute(
                "SELECT id, code, name, description, created_at FROM projects ORDER BY id DESC"
            ).fetchall()
        )


def create_project(code: str, name: str, description: str = "") -> dict[str, Any]:
    """Insert a new project and return the created row."""
    dsn = get_database_url()
    if not dsn:
        raise RuntimeError("DATABASE_URL is not configured")
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        row = conn.execute(
            """
            INSERT INTO projects (code, name, description)
            VALUES (%s, %s, %s)
            RETURNING id, code, name, description, created_at
            """,
            (code.strip().upper(), name.strip(), description.strip()),
        ).fetchone()
    assert row is not None
    return dict(row)


def list_requirements() -> list[dict[str, Any]]:
    """Return all requirements joined with their owning project."""
    dsn = get_database_url()
    if not dsn:
        return []
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        return list(
            conn.execute(
                """
                SELECT r.id, r.project_id, p.code AS project_code, p.name AS project_name,
                       r.code, r.title, r.description, r.priority, r.status, r.created_at,
                       r.epic_id, e.title AS epic_title,
                       r.sprint_id, s.name AS sprint_name
                FROM requirements r
                JOIN projects p ON p.id = r.project_id
                LEFT JOIN epics e ON e.id = r.epic_id
                LEFT JOIN sprints s ON s.id = r.sprint_id
                ORDER BY r.id DESC
                """
            ).fetchall()
        )


def create_requirement(
    project_id: int,
    code: str,
    title: str,
    description: str = "",
    priority: str = "Orta",
    status: str = "Taslak",
    epic_id: int | None = None,
    sprint_id: int | None = None,
) -> dict[str, Any]:
    """Insert a new requirement linked to a project and return the created row.

    Optional epic/sprint must belong to the same project, otherwise ValueError.
    """
    dsn = get_database_url()
    if not dsn:
        raise RuntimeError("DATABASE_URL is not configured")
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        if epic_id is not None:
            owner = conn.execute(
                "SELECT 1 FROM epics WHERE id = %s AND project_id = %s",
                (epic_id, project_id),
            ).fetchone()
            if owner is None:
                raise ValueError("epic does not belong to project")
        if sprint_id is not None:
            owner = conn.execute(
                "SELECT 1 FROM sprints WHERE id = %s AND project_id = %s",
                (sprint_id, project_id),
            ).fetchone()
            if owner is None:
                raise ValueError("sprint does not belong to project")
        row = conn.execute(
            """
            INSERT INTO requirements
                (project_id, code, title, description, priority, status, epic_id, sprint_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING id, project_id, code, title, description, priority, status,
                      epic_id, sprint_id, created_at
            """,
            (
                project_id,
                code.strip().upper(),
                title.strip(),
                description.strip(),
                priority.strip(),
                status.strip(),
                epic_id,
                sprint_id,
            ),
        ).fetchone()
    assert row is not None
    return dict(row)


def list_epics() -> list[dict[str, Any]]:
    """Return all epics joined with their owning project, newest first."""
    dsn = get_database_url()
    if not dsn:
        return []
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        return list(
            conn.execute(
                """
                SELECT e.id, e.project_id, p.code AS project_code, p.name AS project_name,
                       e.title, e.description, e.status, e.created_at
                FROM epics e
                JOIN projects p ON p.id = e.project_id
                ORDER BY e.id DESC
                """
            ).fetchall()
        )


def create_epic(
    project_id: int,
    title: str,
    description: str = "",
    status: str = "Açık",
) -> dict[str, Any]:
    """Insert a new epic linked to a project and return the created row."""
    dsn = get_database_url()
    if not dsn:
        raise RuntimeError("DATABASE_URL is not configured")
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        row = conn.execute(
            """
            INSERT INTO epics (project_id, title, description, status)
            VALUES (%s, %s, %s, %s)
            RETURNING id, project_id, title, description, status, created_at
            """,
            (project_id, title.strip(), description.strip(), status.strip()),
        ).fetchone()
    assert row is not None
    return dict(row)


def list_sprints() -> list[dict[str, Any]]:
    """Return all sprints joined with their owning project, newest first."""
    dsn = get_database_url()
    if not dsn:
        return []
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        return list(
            conn.execute(
                """
                SELECT s.id, s.project_id, p.code AS project_code, p.name AS project_name,
                       s.name, s.goal, s.start_date, s.end_date, s.status, s.created_at
                FROM sprints s
                JOIN projects p ON p.id = s.project_id
                ORDER BY s.id DESC
                """
            ).fetchall()
        )


def create_sprint(
    project_id: int,
    name: str,
    goal: str = "",
    start_date: date | None = None,
    end_date: date | None = None,
    status: str = "Planlandı",
) -> dict[str, Any]:
    """Insert a new sprint linked to a project and return the created row."""
    dsn = get_database_url()
    if not dsn:
        raise RuntimeError("DATABASE_URL is not configured")
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        row = conn.execute(
            """
            INSERT INTO sprints (project_id, name, goal, start_date, end_date, status)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id, project_id, name, goal, start_date, end_date, status, created_at
            """,
            (project_id, name.strip(), goal.strip(), start_date, end_date, status.strip()),
        ).fetchone()
    assert row is not None
    return dict(row)


def list_test_cases() -> list[dict[str, Any]]:
    """Return all test cases joined with their requirement and project, newest first."""
    dsn = get_database_url()
    if not dsn:
        return []
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        return list(
            conn.execute(
                """
                SELECT tc.id, tc.requirement_id, r.code AS requirement_code,
                       r.title AS requirement_title, p.code AS project_code,
                       tc.title, tc.description, tc.priority, tc.created_at
                FROM test_cases tc
                JOIN requirements r ON r.id = tc.requirement_id
                JOIN projects p ON p.id = r.project_id
                ORDER BY tc.id DESC
                """
            ).fetchall()
        )


def create_test_case(
    requirement_id: int,
    title: str,
    description: str = "",
    priority: str = "Orta",
) -> dict[str, Any]:
    """Insert a new test case linked to a requirement and return the created row.

    Raises ValueError if the requirement does not exist.
    """
    dsn = get_database_url()
    if not dsn:
        raise RuntimeError("DATABASE_URL is not configured")
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        parent = conn.execute(
            "SELECT 1 FROM requirements WHERE id = %s",
            (requirement_id,),
        ).fetchone()
        if parent is None:
            raise ValueError("requirement does not exist")
        row = conn.execute(
            """
            INSERT INTO test_cases (requirement_id, title, description, priority)
            VALUES (%s, %s, %s, %s)
            RETURNING id, requirement_id, title, description, priority, created_at
            """,
            (requirement_id, title.strip(), description.strip(), priority.strip()),
        ).fetchone()
    assert row is not None
    return dict(row)


def list_test_steps() -> list[dict[str, Any]]:
    """Return all test steps grouped by test case and sorted by step order."""
    dsn = get_database_url()
    if not dsn:
        return []
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        return list(
            conn.execute(
                """
                SELECT id, test_case_id, step_order, action, expected_result
                FROM test_steps
                ORDER BY test_case_id, step_order
                """
            ).fetchall()
        )


def create_test_step(
    test_case_id: int,
    step_order: int,
    action: str,
    expected_result: str = "",
) -> dict[str, Any]:
    """Insert a new step under a test case and return the created row.

    Raises ValueError if the test case does not exist.
    """
    dsn = get_database_url()
    if not dsn:
        raise RuntimeError("DATABASE_URL is not configured")
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        parent = conn.execute(
            "SELECT 1 FROM test_cases WHERE id = %s",
            (test_case_id,),
        ).fetchone()
        if parent is None:
            raise ValueError("test case does not exist")
        row = conn.execute(
            """
            INSERT INTO test_steps (test_case_id, step_order, action, expected_result)
            VALUES (%s, %s, %s, %s)
            RETURNING id, test_case_id, step_order, action, expected_result
            """,
            (test_case_id, step_order, action.strip(), expected_result.strip()),
        ).fetchone()
    assert row is not None
    return dict(row)


def list_test_results() -> list[dict[str, Any]]:
    """Return test result history with its test case, requirement, and project."""
    dsn = get_database_url()
    if not dsn:
        return []
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        return list(
            conn.execute(
                """
                SELECT tr.id, tr.test_case_id, tr.status, tr.notes,
                       tr.executed_by, tr.executed_at,
                       tc.title AS test_case_title, tc.requirement_id,
                       r.code AS requirement_code, r.title AS requirement_title,
                       p.code AS project_code, p.name AS project_name
                FROM test_results tr
                JOIN test_cases tc ON tc.id = tr.test_case_id
                JOIN requirements r ON r.id = tc.requirement_id
                JOIN projects p ON p.id = r.project_id
                ORDER BY tr.executed_at DESC, tr.id DESC
                """
            ).fetchall()
        )


def create_test_result(
    test_case_id: int,
    status: str,
    notes: str = "",
    executed_by: str = "",
) -> dict[str, Any]:
    """Insert a result for an existing test case without changing the table schema."""
    dsn = get_database_url()
    if not dsn:
        raise RuntimeError("DATABASE_URL is not configured")
    if status not in TEST_RESULT_STATUSES:
        raise ValueError("invalid test result status")
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        parent = conn.execute(
            "SELECT 1 FROM test_cases WHERE id = %s",
            (test_case_id,),
        ).fetchone()
        if parent is None:
            raise ValueError("test case does not exist")
        row = conn.execute(
            """
            INSERT INTO test_results
                (test_case_id, status, notes, executed_by)
            VALUES (%s, %s, %s, %s)
            RETURNING id, test_case_id, status, notes, executed_by, executed_at
            """,
            (test_case_id, status, notes.strip(), executed_by.strip()),
        ).fetchone()
    assert row is not None
    return dict(row)


def list_traceability_rows() -> list[dict[str, Any]]:
    """Return the project-to-test chain with the latest result for each test case."""
    dsn = get_database_url()
    if not dsn:
        return []
    with psycopg.connect(dsn, connect_timeout=3, row_factory=dict_row) as conn:
        return list(
            conn.execute(
                """
                SELECT p.id AS project_id, p.code AS project_code, p.name AS project_name,
                       e.id AS epic_id, e.title AS epic_title,
                       s.id AS sprint_id, s.name AS sprint_name,
                       r.id AS requirement_id, r.code AS requirement_code,
                       r.title AS requirement_title,
                       tc.id AS test_case_id, tc.title AS test_case_title,
                       latest.id AS test_result_id,
                       latest.status AS latest_test_status,
                       latest.notes AS latest_test_notes,
                       latest.executed_by AS latest_executed_by,
                       latest.executed_at AS latest_executed_at
                FROM projects p
                LEFT JOIN requirements r ON r.project_id = p.id
                LEFT JOIN epics e ON e.id = r.epic_id
                LEFT JOIN sprints s ON s.id = r.sprint_id
                LEFT JOIN test_cases tc ON tc.requirement_id = r.id
                LEFT JOIN LATERAL (
                    SELECT tr.id, tr.status, tr.notes, tr.executed_by, tr.executed_at
                    FROM test_results tr
                    WHERE tr.test_case_id = tc.id
                    ORDER BY tr.executed_at DESC, tr.id DESC
                    LIMIT 1
                ) AS latest ON TRUE
                ORDER BY p.id, r.id NULLS FIRST, tc.id NULLS FIRST
                """
            ).fetchall()
        )
