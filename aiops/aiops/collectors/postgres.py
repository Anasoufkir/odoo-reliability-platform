"""PostgreSQL snapshot: active backends, waits and blocking PIDs (AI-02).

Runs as a read-only role with pg_read_all_stats (no write privilege,
no query on business tables).
"""

from __future__ import annotations

from aiops.models import PgBackend

ACTIVITY_SQL = """
SELECT pid,
       coalesce(application_name, '') AS application_name,
       coalesce(state, '') AS state,
       wait_event_type,
       wait_event,
       extract(epoch FROM now() - xact_start) AS xact_age_s,
       left(regexp_replace(coalesce(query, ''), '\\s+', ' ', 'g'), 300) AS query,
       pg_blocking_pids(pid) AS blocked_by
FROM pg_stat_activity
WHERE datname = current_database()
  AND pid <> pg_backend_pid()
  AND (state <> 'idle' OR wait_event_type = 'Lock')
ORDER BY xact_start NULLS LAST
LIMIT 50
"""


def snapshot(dsn: str) -> list[PgBackend]:
    import psycopg  # imported lazily: tests and offline runs do not need it

    with psycopg.connect(dsn, connect_timeout=5, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("SET statement_timeout = '5s'")
        cur.execute(ACTIVITY_SQL)
        rows = cur.fetchall()
    return [
        PgBackend(
            pid=row[0],
            application_name=row[1],
            state=row[2],
            wait_event_type=row[3],
            wait_event=row[4],
            xact_age_s=float(row[5]) if row[5] is not None else None,
            query=row[6],
            blocked_by=list(row[7] or []),
        )
        for row in rows
    ]
