from db import get_db_connection

try:
    connection = get_db_connection()

    if connection.is_connected():
        print("MySQL Connected Successfully!")

        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")
        print("Database:", cursor.fetchone()[0])

        cursor.close()
        connection.close()

except Exception as e:
    print("Database Connection Error:", e)

