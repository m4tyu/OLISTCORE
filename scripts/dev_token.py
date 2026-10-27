"""Issue a short-lived LOCAL DEMO token. Production tokens come from a trusted identity service."""
import argparse,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
from uuid import UUID
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import jwt
from app.config import settings
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('buyer_id',type=UUID,help='Local demo principal UUID')
    parser.add_argument('--role',choices=['buyer','analyst'],default='buyer')
    args=parser.parse_args()
    if not settings.JWT_SECRET: parser.error('Set JWT_SECRET first')
    print(jwt.encode({'sub':str(args.buyer_id),'role':args.role,'exp':datetime.now(timezone.utc)+timedelta(minutes=15),
        'iss':settings.JWT_ISSUER,'aud':settings.JWT_AUDIENCE},settings.JWT_SECRET.get_secret_value(),algorithm='HS256'))
