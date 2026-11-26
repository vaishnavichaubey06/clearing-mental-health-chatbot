
from sqlalchemy import inspect, text

from app.db.session import engine


def migrate():
    inspector = inspect(engine)

    if "users" not in inspector.get_table_names():
        raise RuntimeError("Users table does not exist.")

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("users")
    }

    if "role" not in existing_columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN role VARCHAR(20) "
                    "NOT NULL DEFAULT 'user'"
                )
            )
        print("Added role column to users table.")
    else:
        print("Role column already exists.")

    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE users SET role = 'user' "
                "WHERE role IS NULL OR role = ''"
            )
        )

    print("Existing accounts assigned the default user role.")


if __name__ == "__main__":
    migrate()
