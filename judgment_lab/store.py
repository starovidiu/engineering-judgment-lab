"""SQLite demo: explicit boundaries, atomic writes and at-least-once delivery."""
import sqlite3
from collections.abc import Callable

SCHEMA = '''
CREATE TABLE accounts(id TEXT PRIMARY KEY, owner TEXT NOT NULL,
 balance INTEGER NOT NULL CHECK(balance >= 0));
CREATE TABLE attempts(id TEXT PRIMARY KEY, account TEXT NOT NULL REFERENCES accounts(id),
 amount INTEGER NOT NULL CHECK(amount > 0), currency TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('CREATED','SUBMITTING','UNKNOWN','SUCCEEDED','FAILED')),
 provider_ref TEXT);
CREATE TABLE outbox(id TEXT PRIMARY KEY, attempt TEXT NOT NULL REFERENCES attempts(id),
 published INTEGER NOT NULL DEFAULT 0);
CREATE TABLE receipts(event_id TEXT PRIMARY KEY);
'''


def connect(path=':memory:'):
    db = sqlite3.connect(path, timeout=5, isolation_level=None)
    db.execute('PRAGMA foreign_keys=ON')
    return db


def initialize(db):
    db.executescript(SCHEMA)


def create_attempt(db, *, actor, account, attempt_id, amount, currency='USD'):
    """Actor is a trusted identity supplied by the authentication layer, not a request field."""
    if type(amount) is not int or amount <= 0:
        raise ValueError('Positive integer minor units required')
    db.execute('BEGIN IMMEDIATE')
    try:
        if not db.execute('SELECT 1 FROM accounts WHERE id=? AND owner=?', (account, actor)).fetchone():
            raise PermissionError('Account not authorized')
        existing = db.execute('SELECT account,amount,currency FROM attempts WHERE id=?', (attempt_id,)).fetchone()
        if existing is not None:
            if existing != (account, amount, currency):
                raise ValueError('Attempt parameters changed')
        else:
            db.execute("INSERT INTO attempts VALUES(?,?,?,?,'CREATED',NULL)", (attempt_id, account, amount, currency))
        db.commit()
    except BaseException:
        db.rollback()
        raise


def debit_account(db, actor, account, amount):
    """Independent local-wallet example; not part of the external card charge flow."""
    if type(amount) is not int or amount <= 0:
        raise ValueError('Positive integer required')
    result = db.execute('UPDATE accounts SET balance=balance-? WHERE id=? AND owner=? AND balance>=?', (amount, account, actor, amount))
    if result.rowcount != 1:
        raise ValueError('Unauthorized account or insufficient funds')


def finalize(db, attempt_id, provider_ref):
    db.execute('BEGIN IMMEDIATE')
    try:
        row = db.execute('SELECT state,provider_ref FROM attempts WHERE id=?', (attempt_id,)).fetchone()
        if row == ('SUCCEEDED', provider_ref):
            db.commit()
            return
        if not row or row[0] not in ('SUBMITTING', 'UNKNOWN'):
            raise ValueError('Invalid success transition')
        db.execute("UPDATE attempts SET state='SUCCEEDED',provider_ref=? WHERE id=?", (provider_ref, attempt_id))
        db.execute('INSERT INTO outbox(id,attempt) VALUES(?,?)', ('payment.succeeded:'+attempt_id, attempt_id))
        db.commit()
    except BaseException:
        db.rollback()
        raise


def publish_one(db, publish: Callable, *, crash_after_publish=False):
    """Single-worker relay; duplicate delivery is possible even with one worker."""
    row = db.execute('SELECT id,attempt FROM outbox WHERE published=0 ORDER BY id LIMIT 1').fetchone()
    if row is None:
        return False
    publish(*row)
    if crash_after_publish:
        raise RuntimeError('Simulated crash after publish')
    db.execute('UPDATE outbox SET published=1 WHERE id=?', (row[0],))
    return True


def consume(db, event_id):
    """Receipt-only demonstration. Real local effects belong in the same transaction."""
    return db.execute('INSERT OR IGNORE INTO receipts VALUES(?)', (event_id,)).rowcount == 1
