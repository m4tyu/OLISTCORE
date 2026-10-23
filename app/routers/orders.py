from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from psycopg.types.json import Jsonb
from app.auth import current_buyer
from app.db import get_db_connection
from app.schemas.order import OrderCancelRequest, OrderCancelResponse, OrderCreateRequest, OrderCreateResponse

router = APIRouter(prefix='/api/v1/orders', tags=['Orders'])

@router.post('/checkout', response_model=OrderCreateResponse, status_code=201)
async def checkout_order(payload: OrderCreateRequest, buyer: UUID = Depends(current_buyer)):
    if payload.user_id != buyer:
        raise HTTPException(403, 'Buyer identity does not match authenticated subject')
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute("""CALL sp_place_order(%s::UUID, %s::UUID, %s::TIMESTAMPTZ,
                %s::JSONB, %s::JSONB, NULL, NULL, NULL);""", (
                str(buyer), str(payload.customer_token), payload.estimated_delivery_date,
                Jsonb([item.model_dump(mode='json') for item in payload.items]),
                Jsonb([payment.model_dump(mode='json') for payment in payload.payments])))
            result = await cur.fetchone()
            if result is None:
                raise HTTPException(500, 'Checkout returned no result')
            return OrderCreateResponse(order_id=result[0], total_amount=result[1], status=result[2])

@router.post('/{order_id}/cancel', response_model=OrderCancelResponse)
async def cancel_order(order_id: UUID, payload: OrderCancelRequest, buyer: UUID = Depends(current_buyer)):
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            await cur.execute('SELECT user_id FROM orders WHERE order_id = %s', (order_id,))
            owner = await cur.fetchone()
            if owner is None or owner[0] != buyer:
                raise HTTPException(404, 'Order not found')
            await cur.execute('CALL sp_cancel_order(%s::UUID, %s::TEXT, %s::UUID)',
                (order_id, payload.reason, buyer))
    return OrderCancelResponse(order_id=order_id, message='Order successfully canceled')
