from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

Money = Annotated[Decimal, Field(ge=Decimal('0'), max_digits=10, decimal_places=2)]
Sequence = Annotated[int, Field(ge=1, le=32767)]
PaymentType = Literal['credit_card', 'boleto', 'voucher', 'debit_card', 'not_defined']

class Payload(BaseModel):
    model_config = ConfigDict(extra='forbid')

class OrderItemSchema(Payload):
    order_item_id: Sequence
    product_id: UUID
    seller_id: UUID
    shipping_limit_date: AwareDatetime | None = None
    price: Money
    freight_value: Money

class OrderPaymentSchema(Payload):
    payment_sequential: Sequence
    payment_type: PaymentType
    payment_installments: Sequence
    payment_value: Money

class OrderCreateRequest(Payload):
    user_id: UUID
    customer_token: UUID
    estimated_delivery_date: AwareDatetime
    items: list[OrderItemSchema] = Field(min_length=1, max_length=1000)
    payments: list[OrderPaymentSchema] = Field(min_length=1, max_length=100)

    @model_validator(mode='after')
    def unique_sequences(self):
        for entries, key in [(self.items, 'order_item_id'), (self.payments, 'payment_sequential')]:
            values = [getattr(entry, key) for entry in entries]
            if len(values) != len(set(values)):
                raise ValueError(f'Duplicate {key}')
        return self

class OrderCancelRequest(Payload):
    reason: str = Field(min_length=1, max_length=500)

    @model_validator(mode='after')
    def nonblank_reason(self):
        self.reason = self.reason.strip()
        if not self.reason:
            raise ValueError('Cancellation reason must not be blank')
        return self

class OrderCreateResponse(BaseModel):
    order_id: UUID
    total_amount: Decimal
    status: str

class OrderCancelResponse(BaseModel):
    order_id: UUID
    status: str = 'canceled'
    message: str
