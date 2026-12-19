from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from psycopg2 import errors
from psycopg2.extras import RealDictCursor

from ..auth import require_employee_admin
from ..database import get_connection, json_value
from ..models.employee import EmployeeCreate, EmployeeUpdate

router = APIRouter(
    prefix="/api/employees",
    tags=["employees"],
    dependencies=[Depends(require_employee_admin)],
)

EMPLOYEE_COLUMNS = """
    id, auth_user_id, full_name, email, role, is_active, metadata, created_at, updated_at
"""
UPDATE_COLUMNS = {
    "full_name",
    "email",
    "role",
    "is_active",
    "auth_user_id",
    "metadata",
}


def handle_database_error(error: Exception) -> HTTPException:
    if isinstance(error, errors.UniqueViolation):
        return HTTPException(
            status_code=409,
            detail="That email or Supabase Auth user is already assigned to an employee.",
        )
    if isinstance(error, errors.ForeignKeyViolation):
        return HTTPException(
            status_code=400,
            detail="The linked Supabase Auth user does not exist.",
        )
    code = getattr(error, "pgcode", None)
    print(f"Employee database operation failed ({code or type(error).__name__}).")
    return HTTPException(status_code=500, detail="Employee operation failed.")


@router.get("")
def list_employees(
    q: str | None = Query(default=None, max_length=120),
    active: bool | None = None,
) -> dict[str, list[dict[str, Any]]]:
    conditions: list[str] = []
    values: list[Any] = []
    if active is not None:
        values.append(active)
        conditions.append("is_active = %s")
    if q:
        values.append(f"%{q.strip()}%")
        conditions.append(
            "(full_name ILIKE %s OR email ILIKE %s OR role ILIKE %s)"
        )
        values.extend([values[-1], values[-1]])
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    try:
        with get_connection() as connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    f"SELECT {EMPLOYEE_COLUMNS} FROM public.employees "
                    f"{where} ORDER BY lower(full_name), id",
                    values,
                )
                return {"employees": cursor.fetchall()}
    except Exception as error:
        raise handle_database_error(error) from None


@router.get("/{employee_id}")
def get_employee(employee_id: UUID) -> dict[str, Any]:
    try:
        with get_connection() as connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    f"SELECT {EMPLOYEE_COLUMNS} FROM public.employees WHERE id = %s",
                    (str(employee_id),),
                )
                employee = cursor.fetchone()
    except Exception as error:
        raise handle_database_error(error) from None
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return {"employee": employee}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_employee(employee: EmployeeCreate) -> dict[str, Any]:
    try:
        with get_connection() as connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    f"""
                    INSERT INTO public.employees
                      (id, auth_user_id, full_name, email, role, is_active, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING {EMPLOYEE_COLUMNS}
                    """,
                    (
                        str(uuid4()),
                        str(employee.auth_user_id) if employee.auth_user_id else None,
                        employee.full_name,
                        employee.email,
                        employee.role,
                        employee.is_active,
                        json_value(employee.metadata),
                    ),
                )
                return {"employee": cursor.fetchone()}
    except Exception as error:
        raise handle_database_error(error) from None


@router.patch("/{employee_id}")
def update_employee(employee_id: UUID, employee: EmployeeUpdate) -> dict[str, Any]:
    try:
        values = employee.fields_to_update()
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None

    assignments: list[str] = []
    parameters: list[Any] = []
    for field, value in values.items():
        if field not in UPDATE_COLUMNS:
            continue
        parameters.append(
            json_value(value) if field == "metadata" and value is not None
            else str(value) if field == "auth_user_id" and value is not None
            else value
        )
        assignments.append(f"{field} = %s")
    assignments.append("updated_at = now()")
    parameters.append(str(employee_id))

    try:
        with get_connection() as connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    f"""
                    UPDATE public.employees
                    SET {', '.join(assignments)}
                    WHERE id = %s
                    RETURNING {EMPLOYEE_COLUMNS}
                    """,
                    parameters,
                )
                updated = cursor.fetchone()
    except Exception as error:
        raise handle_database_error(error) from None
    if updated is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return {"employee": updated}


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(employee_id: UUID) -> Response:
    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM public.employees WHERE id = %s RETURNING id",
                    (str(employee_id),),
                )
                deleted = cursor.fetchone()
    except Exception as error:
        raise handle_database_error(error) from None
    if deleted is None:
        raise HTTPException(status_code=404, detail="Employee not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
