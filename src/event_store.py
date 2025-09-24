import logging
import sqlite3
from datetime import datetime, timezone
import os
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class EventStorage:
    def __init__(self, conf: dict):
        DATA_DIR = conf["DATA_DIR"]
        if not os.path.exists(DATA_DIR):
            os.makedirs(DATA_DIR)
        self.db_file = DATA_DIR + "event_cache.db"
        self._init_db()

    def __str__(self):
        return f"该对象持久化位置：EventStorage(db_file={self.db_file})"

    def _init_db(self):
        self.conn = sqlite3.connect(self.db_file, check_same_thread=False)
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            uid TEXT PRIMARY KEY,
            count INTEGER,
            lasttime TEXT
        )
        """)
        self.conn.commit()

    def get_event(self, uid: str) -> Optional[Dict]:
        cursor = self.conn.execute("SELECT uid, count, lasttime FROM events WHERE uid=?", (uid,))
        row = cursor.fetchone()
        if row:
            cached =  {
                "uid": row[0],
                "count": row[1],
                "lasttime": datetime.strptime(row[2], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            }
            return cached
        return None

    def update_event(self, uid: str, count: int, lasttime: datetime):
        lasttime_str = lasttime.strftime("%Y-%m-%dT%H:%M:%SZ")
        self.conn.execute(
            "INSERT INTO events(uid, count, lasttime) VALUES (?, ?, ?) "
            "ON CONFLICT(uid) DO UPDATE SET count=excluded.count, lasttime=excluded.lasttime",
            (uid, count, lasttime_str)
        )
        self.conn.commit()
        logger.info(f"进行缓存检查，触发缓存更新: {uid}, count={count}, lasttime={lasttime}...")

    def get_all_events(self):
        cursor = self.conn.execute("SELECT uid, count, lasttime FROM events")
        return cursor.fetchall()


if __name__ == "__main__":
    conf = {
        "DATA_DIR": "./data/"
    }
    store = EventStorage(conf)
    data = store.get_all_events()
    for uid, count, lasttime in data:
        print(f"uid: {uid}, count: {count}, lasttime: {lasttime}")






