"""Explicit local maintenance: assign only previously unowned leads to a registered account."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import func,select,update
from app.database.session import SessionLocal,engine
from app.models import Lead,User

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email",required=True,help="Existing account that should own the legacy records")
    parser.add_argument("--apply",action="store_true",help="Commit the assignment; default is read-only")
    args=parser.parse_args()
    try:
        with SessionLocal() as db:
            user=db.scalar(select(User).where(User.email==args.email.strip().casefold()))
            if user is None: raise SystemExit("Register the target account first. No records changed.")
            count=db.scalar(select(func.count()).select_from(Lead).where(Lead.owner_id.is_(None)))
            print(f"Unclaimed leads: {count}. Related visits/follow-ups inherit lead ownership.")
            if args.apply:
                db.execute(update(Lead).where(Lead.owner_id.is_(None)).values(owner_id=user.id))
                db.commit()
                print("Ownership assigned. Existing record IDs and account-owned records preserved.")
            else: print("Read-only preview. Use --apply only after reviewing the target account.")
    finally: engine.dispose()

if __name__=="__main__": main()
