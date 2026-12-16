import os, json, sqlite3
from learning import root

url = os.getenv("DATABASE_URL")
if url:
    import psycopg

    db = psycopg.connect(url)
else:
    db = sqlite3.connect(root / "ops.db", check_same_thread=False)
db.execute(
    "CREATE TABLE IF NOT EXISTS snapshots (id integer primary key, payload text not null)"
)


def read():
    row = db.execute("SELECT payload FROM snapshots WHERE id=1").fetchone()
    return (
        json.loads(row[0])
        if row
        else dict(records=[], audit=[], documents={}, history=[])
    )


def save(state):
    p = "%s" if url else "?"
    db.execute(
        f"INSERT INTO snapshots VALUES(1,{p}) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",
        (json.dumps(state),),
    )
    db.commit()
