from typing import Any
from uuid import UUID, uuid4

from psycopg2.extras import RealDictCursor

from ..database import get_connection, json_value

CANDIDATE_COLUMNS = """
    id, first_name, last_name, email, phone, position, stage, source,
    submitted_by_employee_id, metadata, created_at, updated_at
"""
CANDIDATE_UPDATE_COLUMNS = {
    "first_name",
    "last_name",
    "email",
    "phone",
    "position",
    "stage",
    "source",
    "submitted_by_employee_id",
    "metadata",
}


class CandidateService:
    def list(
        self,
        *,
        query: str | None = None,
        stage: str | None = None,
        source: str | None = None,
    ) -> list[dict[str, Any]]:
        conditions: list[str] = []
        values: list[Any] = []

        if query:
            values.append(f"%{query.strip()}%")
            conditions.append(
                "(first_name ILIKE %s OR last_name ILIKE %s OR email ILIKE %s "
                "OR position ILIKE %s)"
            )
            values.extend([values[-1]] * 3)
        if stage:
            values.append(stage)
            conditions.append(f"stage = %s")
        if source:
            values.append(source)
            conditions.append(f"source ILIKE %s")
            values[-1] = f"%{source}%"

        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with get_connection() as connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    f"SELECT {CANDIDATE_COLUMNS} FROM public.candidates "
                    f"{where} ORDER BY created_at DESC, id",
                    values,
                )
                return cursor.fetchall()

    def get(self, candidate_id: UUID) -> dict[str, Any] | None:
        with get_connection() as connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    f"SELECT {CANDIDATE_COLUMNS} FROM public.candidates WHERE id = %s",
                    (str(candidate_id),),
                )
                return cursor.fetchone()

    def create(self, values: dict[str, Any]) -> dict[str, Any]:
        with get_connection() as connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    f"""
                    INSERT INTO public.candidates
                      (id, first_name, last_name, email, phone, position, stage,
                       source, submitted_by_employee_id, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING {CANDIDATE_COLUMNS}
                    """,
                    (
                        str(uuid4()),
                        values["first_name"],
                        values["last_name"],
                        values["email"],
                        values.get("phone"),
                        values["position"],
                        values["stage"],
                        values.get("source"),
                        (
                            str(values["submitted_by_employee_id"])
                            if values.get("submitted_by_employee_id")
                            else None
                        ),
                        json_value(values.get("metadata", {})),
                    ),
                )
                return cursor.fetchone()

    def update(
        self, candidate_id: UUID, values: dict[str, Any]
    ) -> dict[str, Any] | None:
        assignments: list[str] = []
        parameters: list[Any] = []
        for field, value in values.items():
            if field not in CANDIDATE_UPDATE_COLUMNS:
                continue
            if field == "metadata":
                value = json_value(value)
            elif field == "submitted_by_employee_id" and value is not None:
                value = str(value)
            parameters.append(value)
            assignments.append(f"{field} = %s")

        assignments.append("updated_at = now()")
        parameters.append(str(candidate_id))
        with get_connection() as connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    f"""
                    UPDATE public.candidates
                    SET {', '.join(assignments)}
                    WHERE id = %s
                    RETURNING {CANDIDATE_COLUMNS}
                    """,
                    parameters,
                )
                return cursor.fetchone()

    def delete(self, candidate_id: UUID) -> bool:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM public.candidates WHERE id = %s RETURNING id",
                    (str(candidate_id),),
                )
                return cursor.fetchone() is not None
