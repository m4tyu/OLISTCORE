"""Generate the diagram from a migrated PostgreSQL database, never a hand-copied schema."""
import argparse,os
from pathlib import Path
from sqlalchemy import create_engine,inspect

def export(url,path):
    engine=create_engine(url)
    try:
        schema=inspect(engine)
        lines=["Project olistcore {", "  database_type: 'PostgreSQL'", '}','']
        names=sorted(schema.get_table_names())
        for name in names:
            columns=schema.get_columns(name); pk=schema.get_pk_constraint(name)['constrained_columns']
            unique={tuple(c['column_names']) for c in schema.get_unique_constraints(name)}
            lines.append('Table '+name+' {')
            for column in columns:
                kind=str(column['type']).lower().replace(' ','')
                if 'timestamp' in kind: kind='timestamptz' if getattr(column['type'],'timezone',False) else 'timestamp'
                attributes=[]
                if len(pk)==1 and column['name'] in pk: attributes.append('pk')
                if not column['nullable']: attributes.append('not null')
                if (column['name'],) in unique: attributes.append('unique')
                lines.append('  '+column['name']+' '+kind+(' ['+', '.join(attributes)+']' if attributes else ''))
            indexes=schema.get_indexes(name)
            if len(pk)>1 or indexes:
                lines.append('  indexes {')
                if len(pk)>1: lines.append('    ('+', '.join(pk)+') [pk]')
                for index in indexes:
                    if index.get('duplicates_constraint'): continue
                    cols=index['column_names']
                    if any(c is None for c in cols): continue
                    lines.append('    ('+', '.join(cols)+") [name: '"+index['name']+"']")
                lines.append('  }')
            checks=schema.get_check_constraints(name)
            if checks:
                note='; '.join(c['sqltext'].replace("'","\\'") for c in checks)
                lines.append("  Note: '"+note+"'")
            lines.extend(['}',''])
        for name in names:
            for fk in schema.get_foreign_keys(name):
                action=fk.get('options',{}).get('ondelete','NO ACTION').lower()
                left=name+'.'+fk['constrained_columns'][0] if len(fk['constrained_columns'])==1 else name+'.('+', '.join(fk['constrained_columns'])+')'
                right=fk['referred_table']+'.'+fk['referred_columns'][0] if len(fk['referred_columns'])==1 else fk['referred_table']+'.('+', '.join(fk['referred_columns'])+')'
                lines.append('Ref: '+left+' > '+right+' [delete: '+action+']')
        Path(path).write_text('\n'.join(lines)+'\n',encoding='utf-8')
    finally: engine.dispose()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',default='docs/schema.dbml');a=p.parse_args()
    if not os.getenv('INGEST_DATABASE_URL'): p.error('Set INGEST_DATABASE_URL')
    export(os.environ['INGEST_DATABASE_URL'],a.output)
