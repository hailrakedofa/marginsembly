"""Preview and apply pasted spreadsheet TSV. Reject ambiguous names; do not guess."""
import csv,io,copy
from model import validate,string,uid
def intake(p,text):
    if not isinstance(text,str) or not text.strip() or len(text)>200_000:raise ValueError("Paste a tab-separated table up to 200,000 characters.")
    rdr=csv.reader(io.StringIO(text.lstrip('\ufeff'),newline=''),delimiter='\t',strict=True)
    try:
        head=[s.strip().lower() for s in next(rdr)]
        required={'source','locator','evidence'};available=required|{'author','theme','kind','role'}
        if not required<=set(head) or len(head)!=len(set(head)) or set(head)-available:raise ValueError("Headers must include source, locator, evidence; optional: author, theme, kind, role. Separate columns with tabs.")
        data=copy.deepcopy(p);added_s=[];added_t=[];added_c=[];duplicates=0;rows=0
        def match(collection,fields):
            result=[s for s in data[collection] if all(s[k]==v for k,v in fields.items())]
            if len(result)>1:raise ValueError("More than one "+collection+" record matches; rename the duplicate before importing.")
            return result[0] if result else None
        keys=lambda c:tuple(c[k] for k in ('source','theme','locator','body','kind','role'))
        seen={keys(c) for c in data['cards']}
        for row in rdr:
            if not row or all(not str(x).strip() for x in row):continue
            rows+=1
            if rows>250:raise ValueError("A batch is limited to 250 data rows.")
            if len(row)!=len(head):raise ValueError(f"Line {rdr.line_num}: wrong number of columns.")
            v=dict(zip(head,(s.strip() for s in row))); title=string(v['source'],220,True);author=string(v.get('author',''),220);t=string(v.get('theme',''),220)
            s=match('sources',{'title':title,'by':author})
            if not s:s={'id':uid(),'title':title,'by':author,'url':''};data['sources'].append(s);added_s.append(title)
            th=match('themes',{'title':t}) if t else None
            if t and not th:th={'id':uid(),'title':t,'draft':''};data['themes'].append(th);added_t.append(t)
            c={'id':uid(),'source':s['id'],'theme':th['id'] if th else '','locator':string(v['locator'],300,True),'body':string(v['evidence'],7000,True),'kind':(v.get('kind') or 'Paraphrase').capitalize(),'role':(v.get('role') or 'Context').capitalize()}
            k=keys(c)
            if k in seen:duplicates+=1;continue
            seen.add(k);data['cards'].append(c);added_c.append(c)
        if not rows:raise ValueError("The table contains no data rows.")
    except (csv.Error,StopIteration) as e:raise ValueError("Invalid tab-separated text.") from e
    out=validate(data)
    return out,{'rows':rows,'sources':len(added_s),'themes':len(added_t),'cards':len(added_c),'duplicates':duplicates,'first':[(c['body'][:100],c['locator']) for c in added_c[:3]]}
