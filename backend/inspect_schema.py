
from sqlalchemy import text
from app.db.session import engine

query = text("""
    SELECT sql
    FROM sqlite_master
    WHERE type IN ('table', 'index')
    AND name IN (
        'emotion_logs',
        'uq_emotion_source_model',
        'users'
    )
    ORDER BY type, name
""")

with engine.connect() as connection:
    results = connection.execute(query).fetchall()

    for result in results:
        print("\n" + str(result[0]))
