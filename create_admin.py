
from getpass import getpass
from werkzeug.security import generate_password_hash
from config import get_db_connection

print("STYLE AI - Create Admin Account")

username = input("Enter admin username: ")
email = input("Enter admin email: ")
password = getpass("Enter admin password: ")

if not username.strip() or not email.strip() or not password:
    print("All fields are required.")
else:
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        hashed_password = generate_password_hash(password)

        cursor.execute(
            """
            INSERT INTO admins (username, email, password)
            VALUES (%s, %s, %s)
            """,
            (username, email, hashed_password)
        )

        connection.commit()
        print("Admin account created successfully!")

    except Exception as error:
        connection.rollback()
        print("Could not create admin account:", error)

    finally:
        cursor.close()
        connection.close()
