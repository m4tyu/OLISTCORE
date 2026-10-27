"""Read local ingestion reports and expose aggregates only; never return raw records."""
from collections import Counter
from datetime import datetime,timezone
from functools import lru_cache
import json
from pathlib import Path
from uuid import UUID

ENTITIES={'customers','users','orders','items','order_items','payments','order_payments','products','sellers'}
STATUSES={'validated','loaded','prepared','database_failed'}
MAX_SUMMARY_BYTES=2_000_000
MAX_JOURNAL_BYTES=100_000_000

def counts(value,allowed=None):
    if not isinstance(value,dict): raise ValueError('Invalid counts')
    result={}
    for key,number in value.items():
        if allowed is not None and key not in allowed: continue
        if not isinstance(key,str) or len(key)>120: raise ValueError('Invalid count key')
        if not isinstance(number,int) or isinstance(number,bool) or not 0<=number<=10**12: raise ValueError('Invalid count')
        result[key]=number
    return result

@lru_cache(maxsize=48)
def _read_run(summary_name,summary_mtime,journal_name,journal_mtime,journal_size):
    summary_path=Path(summary_name)
    if summary_path.stat().st_size>MAX_SUMMARY_BYTES: raise ValueError('Summary too large')
    source=json.loads(summary_path.read_text(encoding='utf-8'))
    if not isinstance(source,dict): raise ValueError('Invalid summary')
    run_id=str(UUID(source['run_id']))
    if run_id!=summary_path.parent.name: raise ValueError('Run identity mismatch')
    source_counts=counts(source['source_counts'],ENTITIES)
    accepted=counts(source['accepted_counts'],ENTITIES)
    if 'orders' not in source_counts or 'orders' not in accepted or accepted['orders']>source_counts['orders']:
        raise ValueError('Invalid order totals')
    events=counts(source.get('event_counts',{}),{'normalized','rejected'})
    reasons=[];warnings=[]
    if journal_name and journal_size<=MAX_JOURNAL_BYTES:
        grouped=Counter();observed=Counter()
        with Path(journal_name).open(encoding='utf-8') as stream:
            for line in stream:
                if len(line)>2_000_000: raise ValueError('Journal row too large')
                event=json.loads(line)
                if not isinstance(event,dict): raise ValueError('Invalid journal event')
                if event.get('run_id')!=run_id: raise ValueError('Journal identity mismatch')
                severity=event.get('severity')
                reason=event.get('reason')
                if severity not in {'rejected','normalized'} or not isinstance(reason,str) or len(reason)>120:
                    raise ValueError('Invalid journal event')
                grouped[(severity,reason)]+=1;observed[severity]+=1
        reasons=[{'severity':severity,'reason':reason,'count':count} for (severity,reason),count in sorted(grouped.items(),key=lambda entry:(entry[0][0],-entry[1],entry[0][1]))]
        if any(observed[severity]!=events.get(severity,0) for severity in ('rejected','normalized')):
            warnings.append('Journal counts differ from the saved summary; inspect the local run files.')
    else:
        reasons=[{'severity':'unspecified','reason':reason,'count':count} for reason,count in counts(source.get('reason_counts',{})).items()]
        warnings.append('A usable journal is unavailable; reason counts have mixed or unspecified severity.')
    status=source.get('status') if source.get('status') in STATUSES else 'unknown'
    return {'run_id':run_id,'status':status,
        'report_modified_at':datetime.fromtimestamp(summary_mtime/1_000_000_000,tz=timezone.utc).isoformat(),
        'source_counts':source_counts,'accepted_counts':accepted,'inserted_counts':counts(source.get('inserted_counts',{}),ENTITIES),
        'event_counts':events,'excluded_orders':source_counts['orders']-accepted['orders'],
        'acceptance_rate':accepted['orders']/source_counts['orders'] if source_counts['orders'] else None,
        'reasons':reasons,'warnings':warnings}

def list_reports(root):
    root=Path(root).resolve()
    result=[];skipped=0
    if not root.is_dir(): return {'source':'actual_local_ingestion_reports','runs':[],'skipped_reports':0}
    for directory in root.iterdir():
        if directory.is_symlink() or not directory.is_dir(): continue
        try:
            if str(UUID(directory.name))!=directory.name: continue
            summary=directory/'summary.json';journal=directory/'quarantine.jsonl'
            if summary.is_symlink() or not summary.is_file() or summary.resolve().parent.parent!=root: continue
            safe_journal=journal.is_file() and not journal.is_symlink() and journal.resolve().parent==directory.resolve()
            summary_stat=summary.stat();journal_stat=journal.stat() if safe_journal else None
            result.append(_read_run(str(summary),summary_stat.st_mtime_ns,str(journal) if safe_journal else '',journal_stat.st_mtime_ns if journal_stat else 0,journal_stat.st_size if journal_stat else 0))
        except (ValueError,KeyError,TypeError,OSError,UnicodeError): skipped+=1
    result.sort(key=lambda run:run['report_modified_at'],reverse=True)
    return {'source':'actual_local_ingestion_reports','runs':result,'skipped_reports':skipped}
