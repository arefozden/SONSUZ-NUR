from atlas import build_atlas
from pathlib import Path
import sqlite3,json,re,html,shutil,collections,os,posixpath
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'dist'; BASE='/SONSUZ-NUR/'
def esc(x): return html.escape(str(x),quote=True)
def link(path,label): return f'<a href="{BASE}{path}">{esc(label)}</a>'
NAV=[('','Ana Sayfa'),('kitaplar/','Kitaplar'),('bolumler/','Bölümler'),('kavramlar/','Kavramlar'),('kesfet/','Keşfet'),('arama/','Arama'),('okuma-listem/','Okuma Listem'),('istatistikler/','İstatistikler'),('hakkinda/','Hakkında'),('indeksler/','İndeksler'),('notlarim/','Notlarım')]
def navigation():
 groups=[('Siyer Yolculuğu',[('siyer/','Kronoloji'),('siyer/mekke/','Mekke dönemi'),('siyer/medine/','Medine dönemi'),('mekanlar/','Mekânlar')]),('Peygamberimizi Tanıyalım',[('konular/','Konular'),('kisiler/','Kişiler'),('kavramlar/','Kavramlar')]),('Kütüphane',[('kitaplar/','Kitaplar'),('bolumler/','Bölümler'),('indeksler/','İndeksler'),('kaynaklar/','Kaynaklar')]),('Kütüphanem',[('okuma-listem/','Okuma listem'),('notlarim/','Notlarım')]),('Hakkında',[('hakkinda/','Hakkında'),('istatistikler/','İstatistikler')])]
 def group(g):return '<details class="nav-group"><summary>'+esc(g[0])+'</summary><div>'+''.join(link(*x) for x in g[1])+'</div></details>'
 return link('','Ana Sayfa')+''.join(group(g) for g in groups[:3])+link('kesfet/','Keşfet')+link('arama/','Arama')+''.join(group(g) for g in groups[3:])
def page(path,title,body,article=False):
 p=OUT/path/'index.html';p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(f'''<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)} | Sonsuz Nur</title><meta name="description" content="{esc(title)} — Sonsuz Nur dijital kütüphanesi ve siyer atlası."><link rel="canonical" href="https://arefozden.github.io{BASE}{path}"><link rel="stylesheet" href="{BASE}style.css"><script defer src="{BASE}site.js"></script></head><body><header><div class="wrap"><a class="brand" href="{BASE}">Sonsuz Nur <small>DİJİTAL KÜTÜPHANE</small></a><button id="theme" aria-label="Tema değiştir">◐</button><nav>{navigation()}</nav></div></header><main class="wrap {'reading-page' if article else ''}" {'data-pagefind-body' if article else 'data-pagefind-ignore'}>{body}</main><footer><div class="wrap footer-wrap"><div class="foot"><div><a class="brand" href="{BASE}">Sonsuz Nur<small>DİJİTAL KÜTÜPHANE</small></a><p>Sonsuz Nur eserini kitap, bölüm ve kavram üzerinden keşfedin.</p></div><div><h2>Kütüphaneyi Keşfet</h2>{' '.join(link(*x) for x in [NAV[1],NAV[2],NAV[3],NAV[4],NAV[5]])}</div><div><h2>Bilgi ve Hizmetler</h2>{' '.join(link(*x) for x in [NAV[8],NAV[7],NAV[6]])}<a href="https://arefozden.github.io/SIZINTI/">Sızıntı Dijital Arşiv</a><a href="https://arefozden.github.io/CAG-VE-NESIL/">Çağ ve Nesil</a></div></div><div class="legal"><p>Yazı ve görsellerin yayın hakları ilgili hak sahiplerine aittir.</p><div class="footer-bottom"><span>© {__import__('datetime').date.today().year} Sonsuz Nur Dijital Kütüphanesi</span><a href="https://arefozden.github.io/">Developed by <strong>JAO</strong> ↗</a></div></div></div></footer></body></html>''',encoding='utf-8')
def clean(t):
 # Only join physical line endings; retain internal hyphens and original spelling.
 lines=[re.sub(r'[ \t]+',' ',x).strip() for x in t.splitlines()]
 paras=[]; current=''
 for line in lines:
  if not line:
   if current: paras.append(current); current=''
   continue
  if current and re.search(r'[^\W\d_]-$',current) and re.match(r'[a-zçğıöşüâîû]',line):
   current=current[:-1]+line
  elif current and re.search(r'[.!?…][”’»)]?$',current) and re.match(r'[A-ZÇĞİÖŞÜÂÎÛ“]',line):
   paras.append(current);current=line
  else: current=(current+' '+line).strip()
 if current: paras.append(current)
 return '\n\n'.join(paras)
def normalize_heading(t):
 return re.sub(r'[^\w]+','',t.casefold().replace('i\u0307','i'))
def repair_body(a, pages):
 title=a['title']; target=normalize_heading(title); chunks=[]
 for i,raw in enumerate(pages):
  lines=raw.splitlines()
  # Running headers with printed page numbers; never remove ordinary numbered text.
  if lines and '____' in lines[0] and re.search(r'\d',lines[0]): lines.pop(0)
  lines=[line for line in lines if '____' not in line]
  if i==0:
   for k in range(1,min(5,len(lines))+1):
    candidate=' '.join(lines[:k]).replace('_','')
    if normalize_heading(candidate)==target:
     lines=lines[k:];break
   # A detached initial (drop cap) is a single capital on its own line.
   if len(lines)>1 and re.fullmatch(r'[A-ZÇĞİÖŞÜÂÎÛ]',lines[0].strip()) and re.match(r'[a-zçğıöşüâîû]',lines[1].lstrip()):
    lines=[lines[0].strip()+lines[1].lstrip()]+lines[2:]
  chunks.append('\n'.join(lines))
 return '\n'.join(chunks)
def reader_html(t):
 t=re.sub(r'(?m)^\s*Sayfa \d+ / \d+\s*$','',t)
 return ''.join('<p dir="auto">'+esc(x)+'</p>' for x in t.split('\n\n') if x.strip())
def main():
 db=sqlite3.connect(ROOT/'database/sonsuz-nur.sqlite');db.row_factory=sqlite3.Row
 names=['Sonsuz Nur – Cilt I','Sonsuz Nur – Cilt II']
 books=[dict(r,title=names[r['id']-1],cover=f'covers/{r["id"]}.png') for r in db.execute('select * from books order by id')]
 arts=[dict(r,text=r['body']) for r in db.execute("select * from sections where kind not in ('front','index') order by book_id,id")]; tags=collections.defaultdict(set); concepts=collections.defaultdict(list); refs=[]
 indexes=[dict(r) for r in db.execute("select * from sections where kind='index' and title!='İndeksler'")]
 subs=collections.defaultdict(list)
 for r in db.execute("select * from sections where parent_id is not null order by id"): subs[r['parent_id']].append(dict(r))
 for a in arts:
  lines=a['body'].splitlines()
  for k in range(1,min(5,len(lines))+1):
   if normalize_heading(' '.join(lines[:k]))==normalize_heading(a['title']):
    lines=lines[k:];break
  a['text']='\n'.join(lines)
 db.close()
 for a in arts:
  refs.append(dict(term=a['title'],book_id=a['book_id'],printed_page=a['start_page']-1,pdf_page=a['start_page'])); concepts[a['title']].append(a['id'])
  tags[a['id']]=set(re.findall(r'[^\W\d_]{4,}',a['title'].lower()))
 assert len(books)==2 and len(arts)==213
 if OUT.exists(): shutil.rmtree(OUT)
 OUT.mkdir();shutil.copytree(ROOT/'public/covers',OUT/'covers');
 for f in (ROOT/'web').iterdir(): shutil.copy2(f,OUT/f.name)
 for f in (ROOT/'public').glob('google*.html'): shutil.copy2(f,OUT/f.name)
 byid={a['id']:a for a in arts};bn={b['id']:b for b in books}; bybook={b['id']:[a for a in arts if a['book_id']==b['id']] for b in books}
 def counts(items):
  return f"{len(items)} başlık · {sum(len(subs[a['id']]) for a in items)} alt başlık"
 def al(a):return link('yazi/'+a['id']+'/',a['title'])
 def listing(items):return '<ul class="entries">'+''.join(f'<li style="padding-inline-start:{min(4,max(0,a["level"]-1))*16}px">{al(a)} <small>{esc(bn[a["book_id"]]["title"])} · PDF {a["start_page"]}</small></li>' for a in items)+'</ul>'
 cards=''.join(f'<a class="book" href="{BASE}kitap/{b["id"]}/"><img src="{BASE}{esc(b["cover"])}" alt="{esc(b["title"])} kapağı" loading="lazy"><strong>{esc(b["title"])}</strong><small>{counts(bybook[b["id"]])}</small></a>' for b in books)
 backlinks=build_atlas(page,link,byid,BASE,cards)
 page('kitaplar/','Kitaplar',f'<h1>Kitaplar</h1><div class="books">{cards}</div>');page('bolumler/','Bölümler','<h1>Bölümler</h1>'+link('indeksler/','Orijinal indeksler')+listing(arts));page('indeksler/','İndeksler','<h1>Orijinal indeksler ve kaynakça</h1>'+''.join('<p>'+link('indeks/'+x['id']+'/',f'Cilt {x["book_id"]} · {x["title"]}')+'</p>' for x in indexes))
 for x in indexes:page('indeks/'+x['id']+'/',x['title'],f'<h1>{esc(x["title"])}</h1><p>Cilt {x["book_id"]} · PDF {x["start_page"]}–{x["end_page"]}. Otomatik aktarım; karakterler kontrol gerektirebilir.</p><pre style="white-space:pre-wrap;overflow-wrap:anywhere">{esc(x["body"])}</pre>')
 for b in books:
  aa=bybook[b['id']];page(f'kitap/{b["id"]}/',b['title'],f'<div class="bookhead"><img src="{BASE}{esc(b["cover"])}" alt="Kapak"><div><p>Sonsuz Nur · {b["id"]}</p><h1>{esc(b["title"])}</h1><p>{counts(aa)} · {b["pages"]} PDF sayfası</p><p data-book="{b["id"]}"></p></div></div><h2>İçindekiler</h2>'+listing(aa))
  for i,a in enumerate(aa):
   aid=a['id']; related=sorted((x for x in arts if x['id']!=aid),key=lambda x:(-len(tags[aid]&tags[x['id']]),x['id']));related=[x for x in related if tags[aid]&tags[x['id']]][:5]
   prev=al(aa[i-1]) if i else '';nxt=al(aa[i+1]) if i+1<len(aa) else ''
   body=f'''<p>{link('kitap/'+str(b['id'])+'/',b['title'])} / PDF {a['start_page']}–{a['end_page']}</p><h1>{esc(a['title'])}</h1><span hidden data-pagefind-filter="Cilt">Cilt {b['id']}</span><div class="tools" data-pagefind-ignore><button id="save">Kaydet</button><button id="done">Okundu</button><button id="smaller">A−</button><button id="larger">A+</button><button id="speak">Sesli oku</button><button id="stop">Durdur</button><label>Genişlik <select id="width"><option value="650">Dar</option><option value="850">Normal</option><option value="1100">Geniş</option></select></label><label>Satır aralığı <select id="spacing"><option value="1.5">Sık</option><option value="1.75">Normal</option><option value="2">Geniş</option></select></label><button id="focus" aria-pressed="false">Odak modu</button><button id="cite">Kaynakçayı kopyala</button></div><div class="read-progress" role="progressbar" aria-label="Okuma ilerlemesi" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span></span></div>{('<details data-pagefind-ignore><summary>Alt başlıklar</summary><ul>'+''.join('<li>'+al(x)+' · PDF '+str(x['start_page'])+'</li>' for x in subs[aid])+'</ul></details>') if subs[aid] else ''}<article id="reader" data-id="{aid}" data-book="{b['id']}" data-title="{esc(a['title'])}" data-cite="{esc(b['title']+' — '+a['title']+', PDF '+str(a['start_page']))}">{reader_html(a['text']) or '<p>Bu başlığın metni alt bölümlerde yer alabilir.</p>'}</article><section data-pagefind-ignore><label for="note">Kişisel not</label><textarea id="note" rows="4"></textarea><p>{prev} · {nxt}</p><h2>Benzer bölümler</h2>{listing(related)}</section>''';body+=('<section data-pagefind-ignore><h2>Siyer yolculuğu</h2>'+ ' · '.join(link(*x) for x in backlinks[aid])+'</section>') if aid in backlinks else '';page('yazi/'+aid+'/',a['title'],body,True)
 topics={'Nübüvvet':['nübüvvet','peygamber','risalet'],'Ahlâk':['ahlâk','ahlak','şefkat','merhamet'],'Terbiye':['terbiye','aile','çocuk'],'Sünnet':['sünnet','hadis'],'Siyer':['mekke','medine','hicret']}
 people=['Ebû Bekir','Hz. Ömer','Hz. Osman','Hz. Ali','Hz. Âişe','Hz. Hatice','Hz. Fatıma','Hz. Hamza','Hz. Bilâl']
 def matches(words):return [a for a in arts if any(w.casefold() in a['text'].casefold() for w in words)]
 page('konular/','Konular','<h1>Konu atlası</h1><p>Otomatik kelime eşleşmeleri.</p>'+''.join('<details><summary>'+esc(t)+'</summary>'+listing(matches(w))+'</details>' for t,w in topics.items()))
 page('kisiler/','Kişiler','<h1>Kişiler</h1><p>Seçili isimlerin otomatik metin eşleşmeleri; eksiksiz bir dizin değildir.</p>'+''.join('<details><summary>'+esc(t)+'</summary>'+listing(matches([t]))+'</details>' for t in sorted(people)))
 page('kaynaklar/','Kaynaklar','<h1>Kaynaklar</h1><p>Orijinal kaynak ve indeks başlıkları. Âyet ve hadis atıfları henüz ayrı doğrulanmadı.</p>'+''.join('<p>'+link('indeks/'+x['id']+'/',x['title'])+'</p>' for x in indexes))
 grouped=collections.defaultdict(list)
 for r in refs:grouped[r['term']].append(r)
 terms=sorted(grouped,key=str.casefold); rows=[]
 for i,t in enumerate(terms):
  rr=grouped[t]; aa=[byid[x] for x in concepts[t] if x in byid];path=f'kavram/{i+1}/';rows.append(f'<li>{link(path,t)} <small>{len(rr)} referans</small></li>');page(path,t,f'<h1>{esc(t)}</h1><h2>Başlık referansları</h2><ul>'+''.join(f'<li>{link("kitap/"+str(r["book_id"])+"/",bn[r["book_id"]]["title"])} · PDF {r["pdf_page"]}</li>' for r in rr)+'</ul><h2>İlgili başlıklar</h2>'+listing(aa))
 page('kavramlar/','Kavramlar','<h1>Kavramlar</h1><p>Yazı ve alt başlıklardan oluşturulan kavram listesi. Orijinal indeksler ayrı bölümde.</p><input id="filter" placeholder="Kavram ara" aria-label="Kavram ara"><ul class="entries" id="filterlist">'+''.join(rows)+'</ul>')
 import datetime
 daily=arts[datetime.date.today().toordinal()%len(arts)]
 page('gunun-okumasi/','Günün okuması','<h1>Günün okuması</h1><p>Derleme tarihinde seçilen okuma.</p>'+listing([daily]))
 page('kesfet/','Keşfet','<h1>Keşfet</h1><p>'+link('gunun-okumasi/','Günün okuması')+'</p><h2>Kavram başlıkları</h2><div class="chips">'+''.join(link(f'kavram/{terms.index(t)+1}/',t) for t in sorted(terms,key=lambda t:-len(grouped[t]))[:40])+'</div><h2>Her ciltten bir bölüm</h2>'+listing([bybook[b['id']][1] for b in books]))
 page('arama/','Arama',f'<h1>Metinlerde ara</h1><link rel="stylesheet" href="{BASE}pagefind/pagefind-ui.css"><div id="search"></div><script src="{BASE}pagefind/pagefind-ui.js"></script><script>window.addEventListener("DOMContentLoaded",()=>{{if(window.PagefindUI)new PagefindUI({{element:"#search",showImages:false,baseUrl:"{BASE}"}});else document.getElementById("search").textContent="Arama indeksi henüz oluşturulmadı."}})</script>')
 page('okuma-listem/','Okuma Listem','<h1>Okuma Listem</h1><p>Bilgiler bu tarayıcıda saklanır.</p><div id="library"></div>');page('istatistikler/','İstatistikler',f'<h1>İstatistikler</h1><p>2 kitap · {len(arts)} metin · {sum(b["pages"] for b in books)} PDF sayfası · {len(refs)} başlık referansı</p>');page('hakkinda/','Hakkında','<h1>Hakkında</h1><p>Sonsuz Nur eserinin dijital okuma ve araştırma kütüphanesi. Metinler kaynak PDF dosyalarından otomatik aktarılmıştır. İndeks eşleşmeleri ve metin biçimi kontrol gerektirebilir.</p><p>Yayın hakları ilgili hak sahiplerine aittir.</p>')
 page('notlarim/','Notlarım','<h1>Notlarım</h1><p>Notlar bu tarayıcıda saklanır.</p><button id="exportnotes">JSON yedekle</button> <label>Yedekten birleştir <input type="file" id="importnotes" accept=".json"></label><div id="notes"></div>')
 (OUT/'catalog.json').write_text(json.dumps([dict(id=a['id'],title=a['title'],book=a['book_id']) for a in arts],ensure_ascii=False),encoding='utf-8');(OUT/'.nojekyll').touch();(OUT/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>https://arefozden.github.io'+BASE+('' if p.parent==OUT else p.parent.relative_to(OUT).as_posix()+'/')+'</loc></url>' for p in sorted(OUT.rglob('index.html')))+'</urlset>',encoding='utf-8');(OUT/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: https://arefozden.github.io'+BASE+'sitemap.xml\n',encoding='utf-8');print('Built',len(list(OUT.rglob('index.html'))),'pages')
if __name__=='__main__':main()
