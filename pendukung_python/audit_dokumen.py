import zipfile, re, sys, collections
import xml.etree.ElementTree as ET
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
d=zipfile.ZipFile(sys.argv[1]).read('word/document.xml')
root=ET.fromstring(d)
paras=[]
for p in root.iter(W+'p'):
    t=''.join((x.text or '') if x.tag==W+'t' else ('\n' if x.tag==W+'br' else '') for x in p.iter() if x.tag in (W+'t',W+'br'))
    if t.strip(): paras.append(t.strip())
open('audit_text.txt','w').write('\n'.join(paras))
text='\n'.join(paras)
# bagian isi (setelah daftar gambar) untuk pemeriksaan sitasi
i0=text.find('BAB I\nPENDAHULUAN')
body=text[i0:text.find('DAFTAR PUSTAKA',i0+10)] if i0>0 else text
# ---- 1. rujukan silang ----
defs_tab=set(re.findall(r'^Tabel (\d\.\d+) ',text,flags=re.M))
defs_gbr=set(re.findall(r'^Gambar (\d\.\d+) ',text,flags=re.M))
defs_eq=set(re.findall(r'\((\d\.\d+)\)\s*$',text,flags=re.M))
defs_sub=set(re.findall(r'^(\d\.\d+(?:\.\d+)?) [A-Z]',text,flags=re.M))
print("Tabel terdefinisi:",sorted(defs_tab,key=lambda s:[int(x) for x in s.split('.')]))
print("Gambar terdefinisi:",sorted(defs_gbr))
print("Persamaan terdefinisi:",sorted(defs_eq,key=lambda s:[int(x) for x in s.split('.')]))
def chk(pattern,defs,name):
    refs=set(re.findall(pattern,body))
    miss=refs-defs
    print(f"{name}: dirujuk {len(refs)}; tidak terdefinisi: {sorted(miss)}")
    unused=defs-refs
    print(f"   terdefinisi tapi tak dirujuk: {sorted(unused)}")
chk(r'Tabel (\d\.\d+)',defs_tab,'Tabel')
chk(r'Gambar (\d\.\d+)',defs_gbr,'Gambar')
refs_eq=set(re.findall(r'Persamaan (\d\.\d+)',body)); refs_eq|=set(re.findall(r'(?:Persamaan|Pers\.) (\d\.\d+) sampai (\d\.\d+)',body) and [])
print("Persamaan dirujuk:",sorted(refs_eq),"tak terdefinisi:",sorted(refs_eq-defs_eq))
refs_sub=set(re.findall(r'Subbab (\d\.\d+(?:\.\d+)?)',body))
print("Subbab dirujuk:",sorted(refs_sub),"tak terdefinisi:",sorted(refs_sub-defs_sub))
refs_bab=set(re.findall(r'BAB ([IVX]+)',body)); print("BAB dirujuk:",sorted(refs_bab))
refs_lamp=set(re.findall(r'Lampiran ([AB])',body)); print("Lampiran dirujuk:",refs_lamp, "ada:", set(re.findall(r'^LAMPIRAN ([AB])',text,flags=re.M)))
# ---- 2. sitasi vs daftar pustaka ----
pust=text[text.rfind('\nDAFTAR PUSTAKA\n'):]
pust=pust[:pust.find('LAMPIRAN A')]
entries=[l for l in pust.split('\n')[1:] if l.strip()]
keys=set()
for e in entries:
    m=re.match(r'([^,(]+).*?\((\d{4}[ab]?)\)',e)
    if m: keys.add((m.group(1).strip(),m.group(2)))
print("\nEntri pustaka:",len(entries)); 
for k in sorted(keys): print("  ",k)
cites=set()
for m in re.finditer(r'\(([^()]*?\d{4}[ab]?[^()]*?)\)',body):
    for part in m.group(1).split(';'):
        mm=re.match(r'\s*([A-Za-zÀ-ÿ\' .&-]+?)(?: dkk\.| & [A-Za-z]+)?,\s*(\d{4}[ab]?)\s*$',part)
        if mm: cites.add((mm.group(1).strip(),mm.group(2)))
for m in re.finditer(r'([A-Z][A-Za-z]+)(?: dkk\.| & [A-Z][a-z]+)? \((\d{4}[ab]?)\)',body):
    cites.add((m.group(1),m.group(2)))
print("Sitasi di teks:",sorted(cites))
def norm(n): return n.split()[0].replace(',','')
pk={(norm(a),b) for a,b in keys}
alias={'BIPM':'Bureau','JCGM':'Joint','NASA':'National','Ling':'Ling'}
miss=[]
for a,b in cites:
    n=alias.get(norm(a),norm(a))
    if (n,b) not in pk: miss.append((a,b))
print("Sitasi tanpa entri pustaka:",sorted(miss))
cited_names={alias.get(norm(a),norm(a))+b for a,b in cites}
print("Entri pustaka tak pernah disitasi:",[k for k in pk if k[0]+k[1] not in cited_names])
# ---- 3. kalimat berulang ----
sents=[s.strip() for s in re.split(r'(?<=[.!?])\s+',body) if len(s.strip())>45]
c=collections.Counter(sents)
print("\nKalimat berulang:",[(s[:80],n) for s,n in c.items() if n>1])
# ---- 4. placeholder / pola mencurigakan ----
for pat in [r'\[[^\]]{0,200}\]',r'…',r'TODO',r'lorem',r'  +',r' ,',r' \.',r'\(\s',r'\s\)',r'\bdan dan\b',r'\byang yang\b',r'\bdi di\b',r'\bdengan dengan\b',r'\bdari dari\b']:
    hits=[m.group(0)[:90] for m in re.finditer(pat,text)]
    if hits: print(f"pola {pat!r}: {len(hits)} -> {hits[:8]}")
nocode=text[:text.find('LAMPIRAN A', text.rfind('\nDAFTAR PUSTAKA\n'))]
print('\nstraight quotes di luar kode:', re.findall(r'.{25}"[^"]{0,30}"?',nocode)[:10])
