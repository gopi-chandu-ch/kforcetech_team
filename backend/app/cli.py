import argparse
from getpass import getpass

from pydantic import ValidationError

from app.database.session import SessionLocal
from app.schemas.auth import RecruiterCreate
from app.services.auth_service import create_admin


def create_admin_account() -> None:
    full_name = input("Admin full name: ").strip()
    username = input("Admin username: ").strip()
    email = input("Admin email: ").strip()
    phone = input("Phone (optional): ").strip() or None
    password = getpass("Initial password: ")
    confirmation = getpass("Confirm password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    try:
        account = RecruiterCreate(
            full_name=full_name,
            username=username,
            email=email,
            phone=phone,
            password=password,
        )
    except ValidationError as error:
        raise SystemExit(str(error)) from None

    with SessionLocal() as db:
        try:
            admin = create_admin(
                db,
                full_name=account.full_name,
                username=account.username,
                email=str(account.email),
                password=account.password,
                phone=account.phone,
            )
            db.commit()
        except ValueError as error:
            db.rollback()
            raise SystemExit(str(error)) from None
        except Exception:
            db.rollback()
            raise

    print(f"Provisioned ADMIN account {admin.username} ({admin.email}).")


def main() -> None:
    parser = argparse.ArgumentParser(description="KforceTech ATS account provisioning")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("create-admin", help="Provision an ADMIN account interactively")
    args = parser.parse_args()
    if args.command == "create-admin":
        create_admin_account()


if __name__ == "__main__":
    main()
