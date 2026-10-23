from pathlib import Path
from uuid import UUID
from fastapi import APIRouter,Depends,HTTPException,Path as PathParameter
from app.auth import current_buyer
from app.db import get_db_connection

router=APIRouter(prefix='/api/v1/buyers',tags=['Buyers'])
QUERY=(Path(__file__).resolve().parents[2]/'queries/customer_profile.sql').read_text().rstrip().rstrip(';')+' AND u.user_id=%s;'

@router.get('/{source_id}/profile')
async def profile(source_id: str=PathParameter(min_length=1,max_length=64),buyer: UUID=Depends(current_buyer)):
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute(QUERY,(source_id,buyer))
            row=await cur.fetchone()
    if row is None: raise HTTPException(404,'Buyer not found')
    return dict(user_id=str(row[0]),user_unique_id=row[1],zip_code_prefix=row[2],city=row[3],state=row[4],lifetime_spend=str(row[5]),orders=row[6])
