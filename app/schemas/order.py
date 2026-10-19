from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, Field

# ----------------------------------------------------------------------------
# 1. INNER PAYLOAD SCHEMAS (Items inside the JSON Arrays)
# ----------------------------------------------------------------------------

class OrderItemSchema(BaseModel):
    order_item_id: int = Field(..., ge=1, description="Line item sequence number (1, 2, 3...)")
    product_id: UUID = Field(..., description="Canonical product UUID")
    seller_id: UUID = Field(..., description="Canonical seller UUID")
    shipping_limit_date: Optional[datetime] = Field(None, description="Optional shipping deadline")
    price: Decimal = Field(..., ge=0.00, decimal_places=2, description="Item price (must be >= 0.00)")
    freight_value: Decimal = Field(..., ge=0.00, decimal_places=2, description="Freight cost (must be >= 0.00)")

class OrderPaymentSchema(BaseModel):
    payment_sequential: int = Field(..., ge=1, description="Payment sequence index (1, 2...)")
    payment_type: str = Field(..., min_length=1, max_length=32, description="Payment method (e.g., credit_card)")
    payment_installments: int = Field(..., ge=1, description="Number of installments (must be >= 1)")
    payment_value: Decimal = Field(..., gt=0.00, decimal_places=2, description="Payment value (must be > 0.00)")


# ----------------------------------------------------------------------------
# 2. REQUEST SCHEMAS (Root Payload Sent by the Client)
# ----------------------------------------------------------------------------

class OrderCreateRequest(BaseModel):
    user_id: UUID = Field(..., description="Canonical buyer UUID")
    estimated_delivery_date: datetime = Field(..., description="Estimated delivery timestamp")
    items: List[OrderItemSchema] = Field(..., min_length=1, description="Array of purchased items")
    payments: List[OrderPaymentSchema] = Field(..., min_length=1, description="Array of payment entries")


# ----------------------------------------------------------------------------
# 3. RESPONSE SCHEMAS (JSON Sent Back to the Client)
# ----------------------------------------------------------------------------

class OrderCreateResponse(BaseModel):
    order_id: UUID = Field(..., description="Generated order UUID returned from sp_place_order")
    total_amount: Decimal = Field(..., description="Calculated total order amount")
    status: str = Field(..., description="Transaction status (e.g., COMMITTED)")

class OrderCancelResponse(BaseModel):
    order_id: UUID = Field(..., description="Canceled order UUID")
    status: str = Field(default="canceled", description="Updated order status")
    message: str = Field(..., description="Human-readable status message")