import json
from uuid import uuid4
from scripts.quality_reports import list_reports

def create_report(root,status='loaded',journal=True):
    run_id=str(uuid4());folder=root/run_id;folder.mkdir(parents=True)
    summary={'run_id':run_id,'status':status,'source_counts':{'orders':10,'password':99},'accepted_counts':{'orders':8,'users':6},
      'event_counts':{'rejected':3,'normalized':1},'reason_counts':{'invalid_uuid':2,'parent_order_quarantined':1,'zip_normalized':1},'password':'DO_NOT_RETURN'}
    if status=='loaded':summary['inserted_counts']={'orders':8}
    (folder/'summary.json').write_text(json.dumps(summary))
    if journal:
        events=[{'run_id':run_id,'severity':severity,'reason':reason,'record':{'customer_id':'PRIVATE_MARKER','password':'DO_NOT_RETURN'}} for severity,reason in [('rejected','invalid_uuid'),('rejected','invalid_uuid'),('rejected','parent_order_quarantined'),('normalized','zip_normalized')]]
        (folder/'quarantine.jsonl').write_text('\n'.join(json.dumps(event) for event in events)+'\n')
    return folder

def test_actual_counts_are_allowlisted_and_events_not_misreported_as_unique_orders(tmp_path):
    create_report(tmp_path)
    payload=list_reports(tmp_path);run=payload['runs'][0]
    assert run['excluded_orders']==2 and run['event_counts']['rejected']==3
    assert run['inserted_counts']['orders']==8 and run['acceptance_rate']==.8
    assert sum(r['count'] for r in run['reasons'] if r['severity']=='rejected')==3
    serialized=json.dumps(payload)
    for secret in ['PRIVATE_MARKER','DO_NOT_RETURN','record','password']:
        assert secret not in serialized

def test_validated_run_does_not_claim_inserted_rows(tmp_path):
    create_report(tmp_path,status='validated')
    run=list_reports(tmp_path)['runs'][0]
    assert run['status']=='validated' and run['inserted_counts']=={}

def test_missing_journal_marks_reasons_as_unspecified(tmp_path):
    create_report(tmp_path,journal=False)
    run=list_reports(tmp_path)['runs'][0]
    assert run['warnings'] and all(r['severity']=='unspecified' for r in run['reasons'])

def test_bad_report_is_skipped_without_blocking_valid_runs(tmp_path):
    create_report(tmp_path)
    bad=tmp_path/str(uuid4());bad.mkdir();(bad/'summary.json').write_text('{invalid')
    result=list_reports(tmp_path)
    assert len(result['runs'])==1 and result['skipped_reports']==1

def test_invalid_order_counts_are_rejected(tmp_path):
    folder=create_report(tmp_path)
    summary=json.loads((folder/'summary.json').read_text());summary['accepted_counts']['orders']=11
    (folder/'summary.json').write_text(json.dumps(summary))
    assert list_reports(tmp_path)['skipped_reports']==1

def test_empty_root_has_no_fabricated_sample_fallback(tmp_path):
    assert list_reports(tmp_path/'missing')['runs']==[]

def test_journal_mismatch_is_reported(tmp_path):
    folder=create_report(tmp_path)
    with (folder/'quarantine.jsonl').open('a') as stream:
        stream.write(json.dumps({'run_id':folder.name,'severity':'rejected','reason':'another','record':{}})+'\n')
    assert list_reports(tmp_path)['runs'][0]['warnings']
