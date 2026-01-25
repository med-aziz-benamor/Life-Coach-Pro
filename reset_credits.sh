#!/bin/bash
# Quick script to reset FUTC database for testing

cd "$(dirname "$0")"

echo "🧹 Clearing FUTC database..."

./venv/bin/python -c "
from backend.api.app import app
from backend.database import db
from backend.futc.models import LedgerBlock, TrustScore, CreditTransaction, AnonymousUser

with app.app_context():
    for model in [LedgerBlock, TrustScore, CreditTransaction, AnonymousUser]:
        count = db.session.query(model).delete()
        print(f'  Deleted {count} {model.__tablename__} records')
    db.session.commit()

print('✅ Database cleared!')
print('📝 In your browser, run: localStorage.clear(); location.reload()')
"

echo ""
echo "✅ Done! Now refresh your browser to get a new user with 50 credits."
