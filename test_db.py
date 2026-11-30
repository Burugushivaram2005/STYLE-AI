from config import get_db_connection

try:
    connection = get_db_connection()
    print("SUCCESS: Connected to MySQL!")
    print("Database:", connection.database)
    connection.close()

except Exception as error:
    print("MySQL connection failed:", error)