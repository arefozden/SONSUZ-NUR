from pathlib import Path
import argparse, sqlite3, json, hashlib, re, unicodedata
import pymupdf as fitz
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=Path('.'));p.add_argument('--output',type=Path,default=Path('.'));a=p.parse_args();root=a.output
for x in ['database','reports','public/covers']: (root/x).mkdir(parents=True,exist_ok=True)
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.lower().replace('ı','i')) if c.isalnum() and not unicodedata.combining(c))
files=[a.source/f'Sonsuz Nur {n} - M F Gulen.pdf' for n in (1,2)]
for f in files:
 if not f.exists():raise SystemExit(f'Eksik PDF: {f}')
tmp=root/'database/sonsuz-nur.tmp.sqlite';tmp.unlink(missing_ok=True)
c=sqlite3.connect(tmp);c.executescript('''CREATE TABLE books(id INTEGER PRIMARY KEY,filename TEXT,pages INTEGER,sha256 TEXT); CREATE TABLE pages(book_id INTEGER,pdf_page INTEGER,printed_page INTEGER,raw_text TEXT,clean_text TEXT,PRIMARY KEY(book_id,pdf_page)); CREATE TABLE sections(id TEXT PRIMARY KEY,book_id INTEGER,level INTEGER,title TEXT,start_page INTEGER,end_page INTEGER,parent_id TEXT,kind TEXT,body TEXT);''')
report=[]
for n,f in enumerate(files,1):
 with fitz.open(f) as d:
  c.execute('INSERT INTO books VALUES(?,?,?,?)',(n,f.name,len(d),hashlib.sha256(f.read_bytes()).hexdigest()));texts=[];lines=[];offsets=[];pos=0
  for i,page in enumerate(d,1):
   raw=page.get_text();t=raw.strip();texts.append(t);offsets.append(pos);pos+=len(t)+2;c.execute('INSERT INTO pages VALUES(?,?,?,?,?)',(n,i,None,raw,t))
  full='\n\n'.join(texts);d[0].get_pixmap(matrix=fitz.Matrix(1.2,1.2),alpha=False).save(root/f'public/covers/{n}.png')
  entries=[];stack={};issues=[]
  for j,(level,title,start) in enumerate(d.get_toc()):
   if not 1<=start<=len(d):continue
   sid=f'sonsuz-nur-{n}-{j+1:03}';key=norm(title);kind='front' if j<2 else 'preface' if key in ('takdim','onsoz') else 'index' if key.startswith(('karmaindeks','kaynaklarin')) else 'chapter' if level<=2 else 'article' if level==3 else 'subsection'
   parent=stack.get(level-1);stack={k:v for k,v in stack.items() if k<level};stack[level]=sid
   found=None;ls=texts[start-1].splitlines(keepends=True);off=0
   for k,line in enumerate(ls):
    for count in range(1,5):
     candidate=''.join(ls[k:k+count]).strip()
     if norm(candidate)==key:
      found=(offsets[start-1]+off,' '.join(candidate.split()));break
    if found:break
    off+=len(line)
   if found:at,title=found
   else:at=offsets[start-1];issues.append({'id':sid,'title':title,'page':start,'issue':'heading_not_matched'})
   if entries and at<entries[-1]['at']:
    at=entries[-1]['at'];issues.append({'id':sid,'issue':'nonmonotonic_heading'})
   entries.append(dict(id=sid,level=level,title=title,start=start,parent=parent,kind=kind,at=at))
  for j,e in enumerate(entries):
   nxt=entries[j+1] if j+1<len(entries) else None;end=nxt['at'] if nxt else len(full);body=full[e['at']:end].strip();last=nxt['start'] if nxt else len(d)
   if nxt and end==offsets[nxt['start']-1] and last>e['start']:last-=1
   if not body:issues.append({'id':e['id'],'issue':'empty_direct_body'})
   c.execute('INSERT INTO sections VALUES(?,?,?,?,?,?,?,?,?)',(e['id'],n,e['level'],e['title'],e['start'],last,e['parent'],e['kind'],body))
  report.append({'volume':n,'pages':len(d),'sections':len(entries),'empty_pages':sum(not t for t in texts),'review':issues})
c.commit();assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok';c.close();tmp.replace(root/'database/sonsuz-nur.sqlite');(root/'reports/import-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps([{k:v for k,v in r.items() if k!='review'}|{'review_count':len(r['review'])} for r in report],ensure_ascii=False,indent=2))
