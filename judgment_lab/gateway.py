"""Deterministic fake provider; no network, credentials or real money."""
from threading import Lock
from .store import finalize


class FakeGateway:
    def __init__(self):
        self._lock = Lock()
        self._charges = {}

    @property
    def charge_count(self):
        with self._lock:
            return len(self._charges)

    def charge(self, *, key, amount, currency, lose_response=False):
        with self._lock:
            payload = (amount, currency)
            if key in self._charges:
                previous, ref = self._charges[key]
                if previous != payload:
                    raise ValueError('Idempotency parameter mismatch')
            else:
                ref = f'fake-{len(self._charges)+1}'
                self._charges[key] = (payload, ref)
            if lose_response:
                raise TimeoutError('Response lost after charge')
            return ref

    def lookup(self, key):
        with self._lock:
            record = self._charges.get(key)
            return record[1] if record else None


def submit(db, gateway, attempt_id, *, lose_response=False, crash_after_charge=False):
    row = db.execute('SELECT amount,currency,state FROM attempts WHERE id=?', (attempt_id,)).fetchone()
    if not row:
        raise ValueError('Unknown attempt')
    amount, currency, state = row
    if state == 'SUCCEEDED':
        return 'SUCCEEDED'
    if state != 'CREATED':
        raise ValueError('Reconcile uncertain attempts before further submission')
    changed = db.execute("UPDATE attempts SET state='SUBMITTING' WHERE id=? AND state='CREATED'", (attempt_id,)).rowcount
    if changed != 1:
        raise ValueError('Attempt already claimed')
    try:
        ref = gateway.charge(key=attempt_id, amount=amount, currency=currency, lose_response=lose_response)
    except TimeoutError:
        db.execute("UPDATE attempts SET state='UNKNOWN' WHERE id=? AND state='SUBMITTING'", (attempt_id,))
        return 'UNKNOWN'
    if crash_after_charge:
        raise RuntimeError('Simulated crash after external charge')
    finalize(db, attempt_id, ref)
    return 'SUCCEEDED'


def reconcile(db, gateway, attempt_id):
    row = db.execute('SELECT state FROM attempts WHERE id=?', (attempt_id,)).fetchone()
    if not row:
        raise ValueError('Unknown attempt')
    if row[0] == 'SUCCEEDED':
        return 'SUCCEEDED'
    if row[0] not in ('SUBMITTING', 'UNKNOWN'):
        raise ValueError('Attempt is not uncertain')
    ref = gateway.lookup(attempt_id)
    if ref is None:
        return 'UNKNOWN'  # Absence is not proof of failure.
    finalize(db, attempt_id, ref)
    return 'SUCCEEDED'
