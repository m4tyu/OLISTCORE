"""Authorized aggregate-only analytics. Transactions cannot write to PostgreSQL."""
from calendar import monthrange
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from app.auth import current_analyst
from app.config import settings
from app.db import get_db_connection

router = APIRouter(prefix='/api/v1/analytics', tags=['Analyst analytics'])
ROOT = Path(__file__).resolve().parents[2]
SELLERS_SQL = (ROOT/'queries/dashboard_sellers.sql').read_text(encoding='utf-8')
COHORTS_SQL = (ROOT/'queries/dashboard_cohorts.sql').read_text(encoding='utf-8')
OVERVIEW_SQL = (ROOT/'queries/dashboard_overview.sql').read_text(encoding='utf-8')
OVERVIEW_KPI_SQL = (ROOT/'queries/dashboard_overview_kpis.sql').read_text(encoding='utf-8')
SAFE_INTEGER = 2**53-1
STATUSES = ('delivered','shipped','processing','approved','created','invoiced','canceled','unavailable')


def bounds(start: date, end: date):
    if start > end or (end.year-start.year)*12+end.month-start.month >= 120:
        raise HTTPException(422, 'Choose an ordered range of at most 120 calendar months')
    if end == date.max:
        raise HTTPException(422, 'Date range is outside supported bounds')
    return {'start': datetime.combine(start, time.min, timezone.utc),
            'stop': datetime.combine(end+timedelta(days=1), time.min, timezone.utc)}


def cents(value):
    scaled = Decimal(value)*100
    if scaled != scaled.to_integral_value() or not 0 <= scaled <= SAFE_INTEGER:
        raise HTTPException(422, 'Aggregate exceeds exact browser monetary precision')
    return int(scaled)


async def begin(cur):
    await cur.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
    await cur.execute("SET LOCAL statement_timeout = '5s'")
    await cur.execute("SET LOCAL TIME ZONE 'UTC'")
    # Transaction-local; restored when the pooled connection is returned.
    await cur.execute("SELECT set_config('work_mem',%s,true)", (f'{settings.ANALYTICS_WORK_MEM_MB}MB',))


async def metadata(cur):
    await cur.execute('SELECT min(purchase_timestamp)::date,max(purchase_timestamp)::date,transaction_timestamp() FROM orders')
    first, last, queried = await cur.fetchone()
    return {'source': 'postgresql', 'coverage_start': first.isoformat() if first else None,
            'coverage_end': last.isoformat() if last else None, 'queried_at': queried.isoformat(),
            'history_note': 'First purchase means first observed eligible purchase in available database history. Current statuses are used.'}


def seller_rows(records):
    return [{'id': str(sid), 'name': 'Seller '+str(sid), 'city': city or 'Unknown',
             'state': (state or '').strip(), 'orderCount': count, 'gmvCents': cents(gmv),
             'freightCents': cents(freight)} for sid, city, state, count, gmv, freight in records]


def overview_rows(records):
    result = {'totalOrders': 0, 'gmvCents': 0, 'freightCents': 0,
              'statusCounts': dict.fromkeys(STATUSES, 0), 'months': [], 'categories': [], 'regions': []}
    for section, key, count, gmv, freight in records:
        if section == 'total':
            result.update(totalOrders=count, gmvCents=cents(gmv), freightCents=cents(freight))
        elif section == 'status': result['statusCounts'][key] = count
        elif section == 'month': result['months'].append({'month': key, 'orderCount': count, 'gmvCents': cents(gmv)})
        elif section == 'category': result['categories'].append({'name': key, 'gmvCents': cents(gmv)})
        elif section == 'region': result['regions'].append({'state': key, 'gmvCents': cents(gmv)})
    eligible = sum(count for status, count in result['statusCounts'].items() if status not in {'canceled','unavailable'})
    result.update(eligibleOrders=eligible, aovCents=result['gmvCents']/eligible if eligible else None,
                  cancellationRate=result['statusCounts']['canceled']/result['totalOrders'] if result['totalOrders'] else None)
    result['months'].sort(key=lambda row: row['month'])
    for field, label in [('categories','name'),('regions','state')]:
        result[field].sort(key=lambda row: (-row['gmvCents'], row[label]))
    return result


@router.get('/overview')
async def overview(response: Response, start: date, end: date, analyst: UUID = Depends(current_analyst)):
    params = bounds(start, end)
    response.headers['Cache-Control'] = 'no-store'
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            await begin(cur)
            meta = await metadata(cur)
            await cur.execute(OVERVIEW_SQL, params)
            result = overview_rows(await cur.fetchall())
            await cur.execute(SELLERS_SQL, params)
            result['sellers'] = seller_rows(await cur.fetchall())
            prior = None
            try:
                prior_end = start-timedelta(days=1)
                prior_start = start-timedelta(days=(end-start).days+1)
            except OverflowError:
                prior_start = prior_end = None
            if (prior_start and meta['coverage_start'] and meta['coverage_end'] and
                prior_start >= date.fromisoformat(meta['coverage_start']) and prior_end <= date.fromisoformat(meta['coverage_end'])):
                await cur.execute(OVERVIEW_KPI_SQL, bounds(prior_start, prior_end))
                total, eligible, canceled, gmv = await cur.fetchone()
                amount = cents(gmv)
                prior = {'start': prior_start.isoformat(), 'end': prior_end.isoformat(),
                         'gmvCents': amount, 'eligibleOrders': eligible, 'aovCents': amount/eligible if eligible else None,
                         'cancellationRate': canceled/total if total else None}
    result.update(meta=meta, start=start.isoformat(), end=end.isoformat(), previous=prior)
    return result


@router.get('/sellers')
async def sellers(response: Response, start: date, end: date, analyst: UUID = Depends(current_analyst)):
    params = bounds(start, end)
    response.headers['Cache-Control'] = 'no-store'
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            await begin(cur)
            meta = await metadata(cur)
            await cur.execute(SELLERS_SQL, params)
            records = await cur.fetchall()
    rows = seller_rows(records)
    total = sum(row['gmvCents'] for row in rows)
    if total > SAFE_INTEGER:
        raise HTTPException(422, 'Aggregate exceeds exact browser monetary precision')
    return {'meta': meta, 'start': start.isoformat(), 'end': end.isoformat(),
            'sellers': rows, 'gmvCents': total}


@router.get('/cohorts')
async def cohorts(response: Response, start: date, end: date,
                  observation_end: date | None = None, horizon: int = Query(12, ge=1, le=24),
                  analyst: UUID = Depends(current_analyst)):
    bounds(start, end)
    response.headers['Cache-Control'] = 'no-store'
    async with get_db_connection() as conn:
        async with conn.cursor() as cur:
            await begin(cur)
            meta = await metadata(cur)
            # Freeze follow-up at the selected end date by default. Test checkouts in
            # 2026 must not silently turn 2018 cohorts into eight-year observations.
            today = datetime.now(timezone.utc).date()
            latest = min(date.fromisoformat(meta['coverage_end']), today) if meta['coverage_end'] else today
            cutoff = observation_end or min(end, latest)
            if cutoff > latest or cutoff == date.max:
                raise HTTPException(422, 'Observation cutoff exceeds available coverage or today')
            params = {'start_date': start, 'end_date': end, 'horizon': horizon,
                      'stop_observation': datetime.combine(cutoff+timedelta(days=1), time.min, timezone.utc)}
            await cur.execute(COHORTS_SQL, params)
            records = await cur.fetchall()
    groups = {}
    for cohort, size, repeats, active_month, active in records:
        key = cohort.isoformat()[:7]
        group = groups.setdefault(key, {'month': key, 'size': size, 'repeats': repeats, 'counts': [0]*horizon})
        age = (active_month.year-cohort.year)*12+active_month.month-cohort.month
        if 0 <= age < horizon:
            group['counts'][age] = active
    rows = []
    for group in groups.values():
        base = date.fromisoformat(group['month']+'-01')
        cells = []
        for age, count in enumerate(group['counts']):
            index = base.year*12+base.month-1+age
            year, month0 = divmod(index, 12)
            observed = (year, month0+1) <= (cutoff.year, cutoff.month)
            partial = observed and (year, month0+1) == (cutoff.year, cutoff.month) and cutoff.day < monthrange(year, month0+1)[1]
            cells.append({'age': age, 'count': count if observed else None,
                          'rate': count/group['size'] if observed else None, 'partial': partial})
        rows.append({**group, 'cells': cells})
    buyers = sum(row['size'] for row in rows)
    repeats = sum(row['repeats'] for row in rows)
    return {'meta': meta, 'start': start.isoformat(), 'end': end.isoformat(),
            'rows': rows, 'buyers': buyers, 'repeatBuyers': repeats,
            'repeatRate': repeats/buyers if buyers else None, 'observationEnd': cutoff.isoformat(), 'horizon': horizon}
