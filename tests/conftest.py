import csv
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from olist_cleaner import FILES

BUYER='11111111-1111-1111-1111-111111111111'
TOKEN='55555555-5555-5555-5555-555555555555'
PRODUCT='33333333-3333-3333-3333-333333333333'
SELLER='22222222-2222-2222-2222-222222222222'
ORDER='44444444-4444-4444-4444-444444444444'

def rewrite(path, change):
    with path.open(newline='',encoding='utf-8') as stream: rows=list(csv.DictReader(stream))
    change(rows)
    with path.open('w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)

@pytest.fixture
def source_paths(tmp_path):
    rows={
      'customers':[dict(customer_id=TOKEN,customer_unique_id='source-buyer',customer_zip_code_prefix='1001',customer_city='Sao Paulo',customer_state='SP')],
      'sellers':[dict(seller_id=SELLER,seller_zip_code_prefix='2002',seller_city='Rio',seller_state='RJ')],
      'products':[dict(product_id=PRODUCT,product_category_name='books',product_name_lenght='10',product_description_lenght='20',product_photos_qty='1',product_weight_g='100',product_length_cm='10',product_height_cm='5',product_width_cm='3')],
      'orders':[dict(order_id=ORDER,customer_id=TOKEN,order_status='created',order_purchase_timestamp='2026-10-01 10:00:00',order_approved_at='',order_delivered_carrier_date='',order_delivered_customer_date='',order_estimated_delivery_date='2026-10-10 12:00:00')],
      'items':[dict(order_id=ORDER,order_item_id='1',product_id=PRODUCT,seller_id=SELLER,shipping_limit_date='',price='10.10',freight_value='0.20')],
      'payments':[dict(order_id=ORDER,payment_sequential='1',payment_type='credit_card',payment_installments='1',payment_value='10.30')],
    }
    paths={}
    for name,data in rows.items():
        path=tmp_path/FILES[name]
        with path.open('w',newline='',encoding='utf-8') as stream:
            writer=csv.DictWriter(stream,fieldnames=data[0].keys()); writer.writeheader(); writer.writerows(data)
        paths[name]=path
    return paths
