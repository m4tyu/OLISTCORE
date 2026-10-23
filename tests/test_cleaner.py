from decimal import Decimal
import json
import pytest
from olist_cleaner import prepare_data, money, write_audit, clean_and_load_olist_data
from conftest import rewrite

def test_identity_zip_exact_money_and_timezone(source_paths):
    batch=prepare_data(source_paths)
    assert batch.tables['users'][0]['zip_code_prefix']=='01001'
    assert batch.tables['orders'][0]['user_id']==batch.tables['users'][0]['user_id']
    assert batch.tables['order_items'][0]['price']==Decimal('10.10')
    assert batch.tables['orders'][0]['purchase_timestamp'].hour==13

@pytest.mark.parametrize('value',['NaN','Infinity','-1','100000000','1.001','garbage',''])
def test_money_rejects_invalid(value):
    with pytest.raises(ValueError): money(value)

@pytest.mark.parametrize('source,column,value',[('products','product_id','bad'),('orders','order_id','bad'),('customers','customer_id','bad'),('items','seller_id','bad'),('payments','payment_value','bad'),('orders','order_purchase_timestamp','bad')])
def test_bad_input_cannot_leave_partial_order(source_paths,source,column,value):
    rewrite(source_paths[source],lambda rows: rows[0].update({column:value}))
    batch=prepare_data(source_paths)
    assert batch.tables['orders']==[]
    assert batch.tables['order_items']==[]
    assert batch.tables['order_payments']==[]
    assert any(e['severity']=='rejected' for e in batch.events)

def test_ledger_mismatch_is_quarantined(source_paths):
    rewrite(source_paths['payments'],lambda rows: rows[0].update(payment_value='10.29'))
    batch=prepare_data(source_paths)
    assert not batch.tables['orders']
    assert any(e['reason']=='ledger_mismatch' for e in batch.events)

def test_unknown_dimensions_are_not_fabricated(source_paths):
    rewrite(source_paths['products'],lambda rows: rows[0].update(product_weight_g='0'))
    batch=prepare_data(source_paths)
    assert batch.tables['products'][0]['weight_g'] is None
    assert any(e['reason']=='unknown_weight_g' for e in batch.events)

def test_geography_is_coherent_and_order_independent(source_paths):
    def more(rows):
        rows.append({**rows[0],'customer_id':'65555555-5555-5555-5555-555555555555','customer_city':'Another','customer_state':'RJ','customer_zip_code_prefix':'9000'})
    rewrite(source_paths['customers'],more)
    before=prepare_data(source_paths).tables['users'][0]
    rewrite(source_paths['customers'],lambda rows: rows.reverse())
    after=prepare_data(source_paths).tables['users'][0]
    for field in ['zip_code_prefix','city','state']: assert before[field]==after[field]
    assert (after['zip_code_prefix'],after['city'],after['state'])==('01001','Sao Paulo','SP')

def test_failure_propagates_and_audit_survives(source_paths,tmp_path,monkeypatch):
    def fail(*args): raise RuntimeError('injected')
    monkeypatch.setattr('olist_cleaner.load_data',fail)
    with pytest.raises(RuntimeError):
        clean_and_load_olist_data(*[source_paths[k] for k in ['customers','orders','items','payments','products','sellers']], 'postgresql+psycopg://invalid',quarantine_dir=tmp_path/'audit')
    summary=next((tmp_path/'audit').glob('*/summary.json'))
    assert json.loads(summary.read_text())['status']=='database_failed'

def test_duplicate_child_poison_entire_order(source_paths):
    rewrite(source_paths['items'],lambda rows: rows.append(dict(rows[0])))
    batch=prepare_data(source_paths)
    assert not batch.tables['orders']


def test_ambiguous_customer_token_is_not_arbitrarily_mapped(source_paths):
    rewrite(source_paths['customers'],lambda rows: rows.append({**rows[0],'customer_unique_id':'another-buyer'}))
    batch=prepare_data(source_paths)
    assert not batch.tables['orders']
    assert not batch.tables['users']
