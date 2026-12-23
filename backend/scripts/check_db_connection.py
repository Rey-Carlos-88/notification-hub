
import os
import sys
from pathlib import Path

import pyodbc
from dotenv import load_dotenv


# Project root: notification-hub/
ROOT_DIR = Path(__file__).resolve().parents[2]

# Load credentials from the root .env file
load_dotenv(ROOT_DIR / ".env")

password = os.getenv("SQLSERVER_SA_PASSWORD")

if not password:
    raise RuntimeError(
        "SQLSERVER_SA_PASSWORD was not found in the root .env file."
    )


DRIVER = "ODBC Driver 18 for SQL Server"


def create_connection(database: str):
    """Create a SQL Server connection using ODBC Driver 18."""

    if DRIVER not in pyodbc.drivers():
        raise RuntimeError(f"{DRIVER} is not installed.")

    escaped_password = password.replace("}", "}}")

    connection_string = (
        f"DRIVER={{{DRIVER}}};"
        "SERVER=127.0.0.1,1433;"
        f"DATABASE={database};"
        "UID=sa;"
        f"PWD={{{escaped_password}}};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
        "Connection Timeout=10;"
    )

    return pyodbc.connect(
        connection_string,
        autocommit=True
    )


def main() -> None:

    try:
        # 1. Connect to the system database
        connection = create_connection("master")

        try:
            cursor = connection.cursor()

            # 2. Create NotificationHub if it does not exist
            cursor.execute(
                """
                IF DB_ID(N'NotificationHub') IS NULL
                BEGIN
                    CREATE DATABASE [NotificationHub];
                END;
                """
            )

        finally:
            connection.close()

        # 3. Connect to our application database
        connection = create_connection("NotificationHub")

        try:
            cursor = connection.cursor()

            cursor.execute(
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

            result = cursor.fetchone()

            print("\nSQL SERVER CONNECTION SUCCESSFUL!")
            print("----------------------------------")
            print(f"Server: {result.ServerName}")
            print(f"Database: {result.DatabaseName}")
            print(f"Version: {result.ProductVersion}")

        finally:
            connection.close()

    except (pyodbc.Error, RuntimeError) as error:
        print(f"\nDATABASE CONNECTION FAILED: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
