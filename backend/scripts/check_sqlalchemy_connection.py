import sys

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.infrastructure.database.database import engine


def main() -> None:

    try:

        with engine.connect() as connection:

            result = connection.execute(
                text(
                    """
                    SELECT
                        @@SERVERNAME AS ServerName,
                        DB_NAME() AS DatabaseName,
                        CAST(
                            SERVERPROPERTY('ProductVersion')
                            AS VARCHAR(128)
                        ) AS ProductVersion;
                    """
                )
            ).mappings().one()

            print("\nSQLALCHEMY CONNECTION SUCCESSFUL!")
            print("--------------------------------")
            print(f"Server: {result['ServerName']}")
            print(f"Database: {result['DatabaseName']}")
            print(f"Version: {result['ProductVersion']}")

    except SQLAlchemyError:
        print("SQLAlchemy database connection failed.")
        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except SQLAlchemyError:
        sys.exit(1)