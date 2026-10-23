"""Validated Olist ingestion. Run --help for dry-run and load options.
Money never passes through float. Invalid orders and all their children are quarantined.
Target writes are insert-only, transactional and idempotent by source primary keys.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
import json
import logging
import os
from pathlib import Path
import re
from uuid import UUID, uuid4

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import MetaData, Table, create_engine, select
from sqlalchemy.dialects.postgresql import insert

LOG = logging.getLogger(__name__)
STATUSES = {'created','approved','invoiced','processing','shipped','delivered','canceled','unavailable'}
PAYMENT_TYPES = {'credit_card','boleto','voucher','debit_card','not_defined'}
FILES = {'customers':'olist_customers_dataset.csv', 'orders':'olist_orders_dataset.csv',
         'items':'olist_order_items_dataset.csv', 'payments':'olist_order_payments_dataset.csv',
         'products':'olist_products_dataset.csv', 'sellers':'olist_sellers_dataset.csv'}
REQUIRED = {
 'customers': 'customer_id customer_unique_id customer_zip_code_prefix customer_city customer_state',
 'orders': 'order_id customer_id order_status order_purchase_timestamp order_approved_at order_delivered_carrier_date order_delivered_customer_date order_estimated_delivery_date',
 'items': 'order_id order_item_id product_id seller_id shipping_limit_date price freight_value',
 'payments': 'order_id payment_sequential payment_type payment_installments payment_value',
 'products': 'product_id product_category_name product_name_lenght product_description_lenght product_photos_qty product_weight_g product_length_cm product_height_cm product_width_cm',
 'sellers': 'seller_id seller_zip_code_prefix seller_city seller_state',
}

@dataclass
class PreparedData:
    run_id: str = field(default_factory=lambda: str(uuid4()))
    tables: dict = field(default_factory=lambda: {name: [] for name in
        ['users','sellers','products','orders','order_items','order_payments']})
    events: list = field(default_factory=list)
    source_counts: dict = field(default_factory=dict)

    def event(self, source, row, reason, severity='rejected'):
        self.events.append({'run_id': self.run_id, 'source': source,
            'source_row': row.get('_source_row'), 'reason': reason, 'severity': severity,
            'record': {k:v for k,v in row.items() if k != '_source_row'}})

    def summary(self):
        return {'run_id': self.run_id, 'source_counts': self.source_counts,
            'accepted_counts': {k:len(v) for k,v in self.tables.items()},
            'event_counts': dict(Counter(e['severity'] for e in self.events)),
            'reason_counts': dict(Counter(e['reason'] for e in self.events))}

def to_uuid(value):
    try:
        return UUID(str(value).strip()) if value is not None and not pd.isna(value) else None
    except (ValueError, AttributeError, TypeError):
        return None

def required_uuid(value):
    result = to_uuid(value)
    if result is None: raise ValueError('invalid_uuid')
    return result

def money(value):
    try: result = Decimal(str(value))
    except InvalidOperation: raise ValueError('invalid_money') from None
    if not result.is_finite() or result < 0 or result > Decimal('99999999.99'):
        raise ValueError('invalid_money')
    if result != result.quantize(Decimal('0.01')): raise ValueError('money_precision')
    return result.quantize(Decimal('0.01'))

def integer(value, minimum=1, maximum=32767):
    if not re.fullmatch(r'[0-9]+', str(value)): raise ValueError('invalid_integer')
    result = int(value)
    if not minimum <= result <= maximum: raise ValueError('integer_bounds')
    return result

def geography(row, prefix):
    zip_code = str(row[prefix+'_zip_code_prefix']).strip().zfill(5)
    city = str(row[prefix+'_city']).strip()
    state = str(row[prefix+'_state']).strip().upper()
    if not re.fullmatch(r'[0-9]{5}',zip_code) or not str(row[prefix+'_zip_code_prefix']).strip():
        raise ValueError('invalid_zip')
    if not city or len(city)>64 or not re.fullmatch(r'[A-Z]{2}',state):
        raise ValueError('invalid_geography')
    return {'zip_code_prefix':zip_code,'city':city,'state':state}

def prepare_data(paths, source_timezone='America/Sao_Paulo'):
    batch = PreparedData()
    frames = {}
    for name, path in paths.items():
        frame = pd.read_csv(path, dtype=str, keep_default_na=False, encoding='utf-8-sig')
        missing = set(REQUIRED[name].split()) - set(frame.columns)
        if missing: raise ValueError(f'{name}: missing columns {sorted(missing)}')
        frame = frame.apply(lambda series: series.str.strip())
        frame['_source_row'] = range(2,len(frame)+2)
        batch.source_counts[name] = len(frame)
        frames[name] = frame
    # Parse each complete timestamp column once; source naive times use an explicit timezone.
    dates = {'orders':['order_purchase_timestamp','order_approved_at','order_delivered_carrier_date',
                      'order_delivered_customer_date','order_estimated_delivery_date'],
             'items':['shipping_limit_date']}
    invalid_dates = {}
    for name, columns in dates.items():
        invalid_dates[name] = set()
        for column in columns:
            raw = frames[name][column]
            parsed = pd.to_datetime(raw, errors='coerce', format='mixed')
            try:
                if parsed.dt.tz is None:
                    parsed = parsed.dt.tz_localize(source_timezone, ambiguous='NaT', nonexistent='NaT')
                parsed = parsed.dt.tz_convert('UTC')
            except AttributeError as exc:
                raise ValueError(f'{name}.{column}: mixed naive/aware timezones are not supported') from exc
            for index in frames[name].index[(raw != '') & parsed.isna()]:
                invalid_dates[name].add(index)
            frames[name][column] = parsed.astype(object).where(parsed.notna(),None)
    rows = {name: frame.to_dict('records') for name,frame in frames.items()}
    customers, tokens = {}, {}
    token_counts=Counter(to_uuid(row['customer_id']) for row in rows['customers'])
    for row in rows['customers']:
        try:
            token = required_uuid(row['customer_id'])
            if token_counts[token] > 1: raise ValueError('duplicate_customer_token')
            source_id = row['customer_unique_id']
            if not source_id or len(source_id)>64: raise ValueError('invalid_source_identity')
            address = geography(row,'customer')
            if token in tokens: raise ValueError('duplicate_customer_token')
            tokens[token] = source_id
            customers.setdefault(source_id,[]).append(address)
        except ValueError as exc: batch.event('customers',row,str(exc))
    user_ids = {}
    for source_id, addresses in sorted(customers.items()):
        user_id = uuid4()
        user_ids[source_id] = user_id
        address = min(addresses,key=lambda r:(r['zip_code_prefix'],r['city'],r['state']))
        batch.tables['users'].append(dict(user_id=user_id,user_unique_id=source_id,**address))
    for name, id_column in [('sellers','seller_id'),('products','product_id')]:
        seen = set()
        for row in rows[name]:
            try:
                identifier = required_uuid(row[id_column])
                if identifier in seen: raise ValueError('duplicate_primary_key')
                result = {id_column:identifier}
                if name == 'sellers': result.update(geography(row,'seller'))
                else:
                    category = row['product_category_name'] or None
                    if category and len(category)>64: raise ValueError('category_too_long')
                    result['category_name'] = category
                    for source,target in [('product_name_lenght','name_length'),('product_description_lenght','description_length'),('product_photos_qty','photos_qty'),('product_weight_g','weight_g'),('product_length_cm','length_cm'),('product_height_cm','height_cm'),('product_width_cm','width_cm')]:
                        try: result[target] = integer(row[source],0 if target in ('name_length','description_length','photos_qty') else 1,2147483647)
                        except ValueError:
                            result[target] = None
                            batch.event(name,row,'unknown_'+target,'normalized')
                seen.add(identifier)
                batch.tables[name].append(result)
            except ValueError as exc: batch.event(name,row,str(exc))
    valid = {name:{r[column] for r in batch.tables[name]} for name,column in [('products','product_id'),('sellers','seller_id')]}
    raw_orders, poisoned, seen_orders = {}, set(), set()
    for index,row in enumerate(rows['orders']):
        try:
            oid = required_uuid(row['order_id'])
            if oid in seen_orders:
                poisoned.add(oid)
                raise ValueError('duplicate_order')
            seen_orders.add(oid)
            token = required_uuid(row['customer_id'])
            if token not in tokens: raise ValueError('unmapped_customer')
            if row['order_status'] not in STATUSES: raise ValueError('invalid_status')
            if index in invalid_dates['orders'] or row['order_purchase_timestamp'] is None:
                raise ValueError('invalid_order_date')
            record = dict(order_id=oid,user_id=user_ids[tokens[token]],customer_token=token,status=row['order_status'])
            for source,target in [('order_purchase_timestamp','purchase_timestamp'),('order_approved_at','approved_at'),('order_delivered_carrier_date','delivered_carrier_date'),('order_delivered_customer_date','delivered_customer_date'),('order_estimated_delivery_date','estimated_delivery_date')]:
                record[target] = row[source]
            batch.tables['orders'].append(record)
            raw_orders[oid] = row
        except ValueError as exc: batch.event('orders',row,str(exc))
    order_ids = {r['order_id'] for r in batch.tables['orders']}
    original_children = {'items':{},'payments':{}}
    for name,target in [('items','order_items'),('payments','order_payments')]:
        seen = set()
        for index,row in enumerate(rows[name]):
            oid = to_uuid(row['order_id'])
            try:
                oid = required_uuid(row['order_id'])
                if oid not in order_ids: raise ValueError('orphan_order')
                seq_col = 'order_item_id' if name=='items' else 'payment_sequential'
                sequence = integer(row[seq_col])
                key = (oid,sequence)
                if key in seen: raise ValueError('duplicate_child_key')
                result = {'order_id':oid,seq_col:sequence}
                if name=='items':
                    product, seller = required_uuid(row['product_id']), required_uuid(row['seller_id'])
                    if product not in valid['products'] or seller not in valid['sellers']: raise ValueError('orphan_product_or_seller')
                    if index in invalid_dates['items']: raise ValueError('invalid_shipping_date')
                    result.update(product_id=product,seller_id=seller,shipping_limit_date=row['shipping_limit_date'],
                                  price=money(row['price']),freight_value=money(row['freight_value']))
                else:
                    if row['payment_type'] not in PAYMENT_TYPES: raise ValueError('invalid_payment_type')
                    installments = integer(row['payment_installments'],0)
                    if installments==0:
                        installments=1
                        batch.event(name,row,'zero_installments_to_one','normalized')
                    result.update(payment_type=row['payment_type'],payment_installments=installments,payment_value=money(row['payment_value']))
                seen.add(key)
                batch.tables[target].append(result)
                original_children[name][key] = row
            except ValueError as exc:
                if oid in order_ids: poisoned.add(oid)
                batch.event(name,row,str(exc))
    item_totals, payment_totals = defaultdict(lambda:Decimal(0)),defaultdict(lambda:Decimal(0))
    for row in batch.tables['order_items']: item_totals[row['order_id']] += row['price']+row['freight_value']
    for row in batch.tables['order_payments']: payment_totals[row['order_id']] += row['payment_value']
    bad_orders = {}
    for oid in order_ids:
        if oid in poisoned: reason='rejected_child_or_duplicate_order'
        elif oid not in item_totals or oid not in payment_totals: reason='missing_financial_side'
        elif item_totals[oid] != payment_totals[oid]: reason='ledger_mismatch'
        else: continue
        bad_orders[oid]=reason
        batch.event('orders',raw_orders[oid],reason)
    for name,target,seq in [('items','order_items','order_item_id'),('payments','order_payments','payment_sequential')]:
        for row in batch.tables[target]:
            if row['order_id'] in bad_orders:
                batch.event(name,original_children[name][(row['order_id'],row[seq])],'parent_order_quarantined')
        batch.tables[target] = [r for r in batch.tables[target] if r['order_id'] not in bad_orders]
    batch.tables['orders'] = [r for r in batch.tables['orders'] if r['order_id'] not in bad_orders]
    return batch

def write_audit(batch, directory, status, **extra):
    directory = Path(directory)/batch.run_id
    directory.mkdir(parents=True,exist_ok=True)
    event_path = directory/'quarantine.jsonl'
    if not event_path.exists():
        with event_path.open('w',encoding='utf-8') as stream:
            for event in batch.events: stream.write(json.dumps(event,default=str,ensure_ascii=False)+'\n')
    summary = {**batch.summary(), 'status':status, **extra}
    temp = directory/'summary.tmp'
    temp.write_text(json.dumps(summary,indent=2),encoding='utf-8')
    temp.replace(directory/'summary.json')
    return summary

def load_data(batch, db_connection_string, batch_size=1000):
    engine = create_engine(db_connection_string)
    try:
        if engine.dialect.name != 'postgresql': raise ValueError('Loading requires PostgreSQL; use --dry-run for validation')
        inserted = {}
        with engine.begin() as conn:
            # Serialize imports, while ordinary checkout remains independent.
            conn.exec_driver_sql('SELECT pg_advisory_xact_lock(67462027)')
            metadata = MetaData()
            tables = {name:Table(name,metadata,autoload_with=conn) for name in batch.tables}
            for name, records in batch.tables.items():
                if name=='orders':
                    mapping = dict(conn.execute(select(tables['users'].c.user_unique_id,tables['users'].c.user_id)).all())
                    new_to_existing = {r['user_id']:mapping[r['user_unique_id']] for r in batch.tables['users']}
                    records = [{**r,'user_id':new_to_existing[r['user_id']]} for r in records]
                if name in ('order_items','order_payments'):
                    # Existing orders are immutable snapshots, never partially supplemented on rerun.
                    records = [r for r in records if r['order_id'] in new_orders]
                inserted[name]=0
                if name=='orders': new_orders=set()
                pk = list(tables[name].primary_key.columns)
                for offset in range(0,len(records),batch_size):
                    statement = insert(tables[name]).values(records[offset:offset+batch_size]).on_conflict_do_nothing()
                    result = conn.execute(statement.returning(*pk)).all()
                    inserted[name] += len(result)
                    if name=='orders': new_orders.update(row[0] for row in result)
            return inserted
    finally: engine.dispose()

def clean_and_load_olist_data(customers_path,orders_path,items_path,payments_path,products_path,sellers_path,
                             db_connection_string=None, *, dry_run=False, quarantine_dir='data/quarantine',
                             source_timezone='America/Sao_Paulo'):
    batch = prepare_data(dict(zip(['customers','orders','items','payments','products','sellers'],
        [customers_path,orders_path,items_path,payments_path,products_path,sellers_path])),source_timezone)
    summary=write_audit(batch,quarantine_dir,'validated' if dry_run else 'prepared')
    if dry_run: return summary
    if not db_connection_string: raise ValueError('Database URL required for loading')
    try:
        inserted=load_data(batch,db_connection_string)
    except Exception:
        write_audit(batch,quarantine_dir,'database_failed')
        raise
    return write_audit(batch,quarantine_dir,'loaded',inserted_counts=inserted)

def main():
    load_dotenv()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-dir',type=Path,default=Path('data/raw'))
    parser.add_argument('--quarantine-dir',type=Path,default=Path('data/quarantine'))
    parser.add_argument('--source-timezone',default='America/Sao_Paulo')
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    uri=os.environ.get('INGEST_DATABASE_URL')
    if not args.dry_run and not uri: parser.error('Set INGEST_DATABASE_URL (postgresql+psycopg://...) or use --dry-run')
    summary=clean_and_load_olist_data(*[args.raw_dir/FILES[name] for name in ['customers','orders','items','payments','products','sellers']],
        uri,dry_run=args.dry_run,quarantine_dir=args.quarantine_dir,source_timezone=args.source_timezone)
    print(json.dumps(summary,indent=2))

if __name__=='__main__': main()
