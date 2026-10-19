from uuid import UUID
from fastapi import APIRouter, HTTPException, status
from psycopg import Error as PostgresError
from psycopg.types.json import Jsonb

from app.db import get_db_connection
from app.schemas.order import (
    OrderCancelResponse,
    OrderCreateRequest,
    OrderCreateResponse,
)

router = APIRouter(prefix="/api/v1/orders", tags=["Orders"])


@router.post(
    "/checkout",
    response_model=OrderCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Execute atomic order checkout",
)
async def checkout_order(payload: OrderCreateRequest):
    # Pass Python lists directly into Jsonb wrapper to prevent double JSON serialization
    items_list = [item.model_dump(mode="json") for item in payload.items]
    payments_list = [payment.model_dump(mode="json") for payment in payload.payments]

    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            try:
                await cur.execute(
                    """
                    CALL sp_place_order(
                        %s::UUID,
                        %s::TIMESTAMPTZ,
                        %s::JSONB,
                        %s::JSONB,
                        NULL, NULL, NULL
                    );
                    """,
                    (
                        str(payload.user_id),
                        payload.estimated_delivery_date,
                        Jsonb(items_list),
                        Jsonb(payments_list),
                    ),
                )

                result = await cur.fetchone()
                if not result:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail="Failed to retrieve transaction output from database procedure.",
                    )

                p_order_id, p_total_amount, p_status = result

                return OrderCreateResponse(
                    order_id=p_order_id, total_amount=p_total_amount, status=p_status
                )

            except PostgresError as db_err:
                error_msg = str(db_err).strip()

                if db_err.sqlstate in ("23503", "22023", "23514"):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Validation Error: {error_msg}",
                    )
                elif db_err.sqlstate == "P0001":
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=f"Ledger Imbalance: {error_msg}",
                    )
                else:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"Database Execution Error: {error_msg}",
                    )


@router.post(
    "/{order_id}/cancel",
    response_model=OrderCancelResponse,
    status_code=status.HTTP_200_OK,
    summary="Cancel active order",
)
async def cancel_order(order_id: UUID):
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            try:
                await cur.execute("CALL sp_cancel_order(%s::UUID);", (str(order_id),))

                return OrderCancelResponse(
                    order_id=order_id,
                    status="canceled",
                    message=f"Order {order_id} successfully canceled.",
                )

            except PostgresError as db_err:
                error_msg = str(db_err).strip()

                if db_err.sqlstate == "22023":
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Cancellation Guard Error: {error_msg}",
                    )
                else:
                    raise HTTPException(
                        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                        detail=f"Database Execution Error: {error_msg}",
                    )