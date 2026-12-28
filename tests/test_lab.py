import unittest
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path
from judgment_lab.money import calculate_total, debit
from judgment_lab.store import connect, initialize, create_attempt, debit_account, finalize, publish_one, consume
from judgment_lab.gateway import FakeGateway, submit, reconcile


class MoneyTests(unittest.TestCase):
    def test_total(self):
        self.assertEqual(calculate_total(['0.10','0.20']), Decimal('0.30'))
    def test_empty(self):
        self.assertEqual(calculate_total([]), Decimal('0.00'))
    def test_rounding_policy(self):
        amounts = ['0.335'] * 3
        self.assertEqual(calculate_total(amounts), Decimal('1.01'))
        self.assertEqual(sum(calculate_total([a]) for a in amounts), Decimal('1.02'))
    def test_nonfinite_total(self):
        with self.assertRaises(ValueError):
            calculate_total(['NaN'])
    def test_debit(self):
        self.assertEqual(debit(Decimal('10'), Decimal('4.25')), Decimal('5.75'))
    def test_invalid_debits(self):
        for value in ['0','-1','10.01','NaN','Infinity']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                debit(Decimal('10'), Decimal(value))


class PaymentTests(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        initialize(self.db)
        self.db.execute("INSERT INTO accounts VALUES('a','alice',100)")
        self.gateway = FakeGateway()
    def tearDown(self):
        self.db.close()
    def create(self, actor='alice', amount=25):
        create_attempt(self.db, actor=actor, account='a', attempt_id='p', amount=amount)
    def test_unauthorized(self):
        with self.assertRaises(PermissionError):
            self.create(actor='mallory')
        self.assertEqual(self.db.execute('SELECT count(*) FROM attempts').fetchone()[0],0)
    def test_invalid_amount(self):
        for amount in (0,-1,True,1.5):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                self.create(amount=amount)
    def test_replayed_attempt(self):
        self.create(); self.create()
        with self.assertRaises(ValueError):
            self.create(amount=26)
    def test_success_and_replay(self):
        self.create()
        self.assertEqual(submit(self.db,self.gateway,'p'),'SUCCEEDED')
        self.assertEqual(submit(self.db,self.gateway,'p'),'SUCCEEDED')
        self.assertEqual(self.gateway.charge_count,1)
    def test_timeout(self):
        self.create()
        self.assertEqual(submit(self.db,self.gateway,'p',lose_response=True),'UNKNOWN')
        with self.assertRaises(ValueError):
            submit(self.db,self.gateway,'p')
        self.assertEqual(reconcile(self.db,self.gateway,'p'),'SUCCEEDED')
        self.assertEqual(self.gateway.charge_count,1)
    def test_crash(self):
        self.create()
        with self.assertRaises(RuntimeError):
            submit(self.db,self.gateway,'p',crash_after_charge=True)
        self.assertEqual(reconcile(self.db,self.gateway,'p'),'SUCCEEDED')
    def test_missing_lookup(self):
        self.create()
        self.db.execute("UPDATE attempts SET state='SUBMITTING'")
        self.assertEqual(reconcile(self.db,self.gateway,'p'),'UNKNOWN')
    def test_atomic_outbox(self):
        self.create()
        self.db.execute("UPDATE attempts SET state='SUBMITTING'")
        self.db.execute("CREATE TRIGGER reject_outbox BEFORE INSERT ON outbox BEGIN SELECT RAISE(ABORT,'fault'); END")
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            finalize(self.db,'p','ref')
        self.assertEqual(self.db.execute('SELECT state FROM attempts').fetchone()[0],'SUBMITTING')
    def test_duplicate_delivery(self):
        self.create(); submit(self.db,self.gateway,'p')
        receipts=[]
        def deliver(event, attempt):
            receipts.append(consume(self.db,event))
        with self.assertRaises(RuntimeError):
            publish_one(self.db,deliver,crash_after_publish=True)
        self.assertTrue(publish_one(self.db,deliver))
        self.assertFalse(publish_one(self.db,deliver))
        self.assertEqual(receipts,[True,False])
    def test_provider_concurrency(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            refs=list(pool.map(lambda _: self.gateway.charge(key='p',amount=25,currency='USD'),range(20)))
        self.assertEqual(len(set(refs)),1)
        self.assertEqual(self.gateway.charge_count,1)
    def test_concurrent_wallet_debit(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'wallet.db'
            db=connect(path); initialize(db)
            db.execute("INSERT INTO accounts VALUES('a','alice',100)"); db.close()
            def spend(_):
                db=connect(path)
                try:
                    debit_account(db,'alice','a',75)
                    return True
                except ValueError:
                    return False
                finally:
                    db.close()
            with ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(sorted(pool.map(spend,range(2))),[False,True])
            db=connect(path)
            self.assertEqual(db.execute('SELECT balance FROM accounts').fetchone()[0],25)
            db.close()


if __name__ == '__main__':
    unittest.main()
