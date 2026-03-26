import sqlite3
from pathlib import Path
from typing import Iterable

DB_PATH = Path('data.db')


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        '''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tg_id INTEGER UNIQUE NOT NULL,
            full_name TEXT,
            phone TEXT NOT NULL,
            registered_at TEXT DEFAULT (datetime('now'))
        )
        '''
    )
    cur.execute(
        '''
        CREATE TABLE IF NOT EXISTS user_credits (
            tg_id INTEGER PRIMARY KEY,
            credits INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(tg_id) REFERENCES users(tg_id)
        )
        '''
    )
    cur.execute(
        '''
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_tg_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT DEFAULT (datetime('now'))
        )
        '''
    )
    # Ensure existing DBs have status column
    try:
        cur.execute("ALTER TABLE listings ADD COLUMN status TEXT NOT NULL DEFAULT 'pending'")
    except sqlite3.OperationalError:
        pass
    cur.execute(
        '''
        CREATE TABLE IF NOT EXISTS listing_payments (
            listing_id INTEGER PRIMARY KEY,
            payer_tg_id INTEGER NOT NULL,
            proof_file_id TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(listing_id) REFERENCES listings(id)
        )
        '''
    )
    cur.execute(
        '''
        CREATE TABLE IF NOT EXISTS listing_photos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL,
            file_id TEXT NOT NULL,
            file_unique_id TEXT NOT NULL,
            FOREIGN KEY(listing_id) REFERENCES listings(id)
        )
        '''
    )
    conn.commit()
    conn.close()


def add_user(tg_id: int, full_name: str | None, phone: str) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO users (tg_id, full_name, phone)
        VALUES (?, ?, ?)
        ON CONFLICT(tg_id) DO UPDATE SET
            full_name=excluded.full_name,
            phone=excluded.phone
        '''
        , (tg_id, full_name, phone))
    cur.execute(
        '''
        INSERT INTO user_credits (tg_id, credits)
        VALUES (?, 0)
        ON CONFLICT(tg_id) DO NOTHING
        ''',
        (tg_id,),
    )
    conn.commit()
    conn.close()


def get_user(tg_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('SELECT * FROM users WHERE tg_id = ?', (tg_id,))
    row = cur.fetchone()
    conn.close()
    return row


def add_listing(
    seller_tg_id: int,
    category: str,
    description: str,
    photos: Iterable[tuple[str, str]],
    status: str = 'pending_payment',
) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        'INSERT INTO listings (seller_tg_id, category, description, status) VALUES (?, ?, ?, ?)',
        (seller_tg_id, category, description, status),
    )
    listing_id = cur.lastrowid
    cur.executemany(
        'INSERT INTO listing_photos (listing_id, file_id, file_unique_id) VALUES (?, ?, ?)',
        [(listing_id, file_id, file_unique_id) for file_id, file_unique_id in photos],
    )
    conn.commit()
    conn.close()
    return listing_id


def get_listings(category: str, limit: int = 20):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM listings WHERE category = ? AND status = 'approved' ORDER BY id DESC LIMIT ?",
        (category, limit),
    )
    listings = cur.fetchall()
    result = []
    for listing in listings:
        cur.execute(
            'SELECT file_id, file_unique_id FROM listing_photos WHERE listing_id = ?',
            (listing['id'],),
        )
        photos = cur.fetchall()
        result.append({
            'listing': listing,
            'photos': photos,
        })
    conn.close()
    return result


def get_user_phone(tg_id: int) -> str | None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('SELECT phone FROM users WHERE tg_id = ?', (tg_id,))
    row = cur.fetchone()
    conn.close()
    return row['phone'] if row else None


def get_listing(listing_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('SELECT * FROM listings WHERE id = ?', (listing_id,))
    row = cur.fetchone()
    conn.close()
    return row


def get_listing_photos(listing_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        'SELECT file_id, file_unique_id FROM listing_photos WHERE listing_id = ?',
        (listing_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def set_listing_status(listing_id: int, status: str) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('UPDATE listings SET status = ? WHERE id = ?', (status, listing_id))
    conn.commit()
    conn.close()


def add_listing_payment(listing_id: int, payer_tg_id: int, proof_file_id: str) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO listing_payments (listing_id, payer_tg_id, proof_file_id, status)
        VALUES (?, ?, ?, 'pending')
        ON CONFLICT(listing_id) DO UPDATE SET
            payer_tg_id=excluded.payer_tg_id,
            proof_file_id=excluded.proof_file_id,
            status='pending',
            created_at=datetime('now')
        ''',
        (listing_id, payer_tg_id, proof_file_id),
    )
    conn.commit()
    conn.close()


def get_listing_payment(listing_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('SELECT * FROM listing_payments WHERE listing_id = ?', (listing_id,))
    row = cur.fetchone()
    conn.close()
    return row


def set_listing_payment_status(listing_id: int, status: str) -> None:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('UPDATE listing_payments SET status = ? WHERE listing_id = ?', (status, listing_id))
    conn.commit()
    conn.close()


def get_credits(tg_id: int) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('SELECT credits FROM user_credits WHERE tg_id = ?', (tg_id,))
    row = cur.fetchone()
    conn.close()
    return int(row['credits']) if row else 0


def add_credits(tg_id: int, amount: int) -> int:
    if amount <= 0:
        return get_credits(tg_id)
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO user_credits (tg_id, credits)
        VALUES (?, ?)
        ON CONFLICT(tg_id) DO UPDATE SET
            credits = credits + excluded.credits,
            updated_at = datetime('now')
        ''',
        (tg_id, amount),
    )
    conn.commit()
    conn.close()
    return get_credits(tg_id)


def spend_credit(tg_id: int, amount: int = 1) -> bool:
    if amount <= 0:
        return True
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('SELECT credits FROM user_credits WHERE tg_id = ?', (tg_id,))
    row = cur.fetchone()
    credits = int(row['credits']) if row else 0
    if credits < amount:
        conn.close()
        return False
    cur.execute(
        '''
        UPDATE user_credits
        SET credits = credits - ?, updated_at = datetime('now')
        WHERE tg_id = ?
        ''',
        (amount, tg_id),
    )
    conn.commit()
    conn.close()
    return True
