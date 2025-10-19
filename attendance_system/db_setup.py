import pymysql
from django.conf import settings

def ensure_database():
    db_name = settings.DATABASES['default']['NAME']
    user = settings.DATABASES['default']['USER']
    password = settings.DATABASES['default']['PASSWORD']
    host = settings.DATABASES['default']['HOST']
    port = int(settings.DATABASES['default']['PORT'] or 3306)

    # Connect to MySQL without selecting a database
    conn = pymysql.connect(
        host=host,
        user=user,
        password=password,
        port=port
    )
    conn.autocommit(True)
    cursor = conn.cursor()
    
    # Create DB if it doesn't exist
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
    cursor.close()
    conn.close()
