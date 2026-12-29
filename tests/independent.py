"""Shuffled notebooks: check export and duplicate handling against an independent oracle."""
import random,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from model import project,markdown
from intake import intake
def main():
    rng=random.Random(1229)
    for iteration in range(100):
        p=project("Round "+str(iteration));sources=["Ref "+str(x) for x in range(5)];themes=["Point "+str(x) for x in range(4)]
        rows=[(rng.choice(sources),'page '+str(i),'unique evidence '+str(i)+';',rng.choice(themes+[''])) for i in range(43)]
        text='source\tlocator\tevidence\ttheme\n'+'\n'.join('\t'.join(r) for r in rows+rows[:11])
        data,counts=intake(p,text);assert counts['duplicates']==11 and counts['cards']==43
        rng.shuffle(data['sources']);rng.shuffle(data['themes']);rng.shuffle(data['cards'])
        out=markdown(data);ss={s['title']:i+1 for i,s in enumerate(data['sources'])}
        for source,loc,evidence,theme in rows:
            line=next(l for l in out.splitlines() if evidence in l);assert f'[S{ss[source]} · {loc}]' in line
            section=out.split('## '+(theme or 'Unfiled evidence')+'\n')[1].split('\n## ')[0];assert evidence in section
        dup,counts=intake(data,text);assert counts['duplicates']==54 and counts['cards']==0 and data==dup
    print('PASS: 100 shuffled notebooks; 4,300 distinct evidence cards retain the intended source, locator and theme; 5,400 repeat rows produce no changes.')
if __name__=='__main__':main()
