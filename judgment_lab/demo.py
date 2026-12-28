from .store import connect, initialize, create_attempt, publish_one, consume
from .gateway import FakeGateway, submit, reconcile


def main():
    db = connect()
    initialize(db)
    db.execute("INSERT INTO accounts VALUES('a1','alice',10000)")
    gateway = FakeGateway()
    create_attempt(db, actor='alice', account='a1', attempt_id='attempt-1', amount=1250)
    print('After lost response:', submit(db, gateway, 'attempt-1', lose_response=True))
    print('After reconciliation:', reconcile(db, gateway, 'attempt-1'))
    print('Provider charges:', gateway.charge_count)
    def deliver(event_id, attempt):
        print('Event:', event_id, 'new receipt:', consume(db, event_id))
    try:
        publish_one(db, deliver, crash_after_publish=True)
    except RuntimeError as exc:
        print(exc)
    publish_one(db, deliver)
    db.close()


if __name__ == '__main__':
    main()
