#!/usr/bin/env python3
"""Expand without changing old entries. WordNet 3.0 licensed definitions/relations,
CC0 Tatoeba English usage where available, clearly labeled definition context otherwise."""
import re,json,collections,unicodedata,datetime,sys,bz2
from pathlib import Path
from zoneinfo import ZoneInfo
P=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/tmp/editorial-expand')
WN=P/'wordnet'; LIVE=P/'live'; OUT=P/'out'; OUT.mkdir(exist_ok=True)
manifest=json.loads((LIVE/'catalog.json').read_text())
old=[e for n in manifest['parts'] for e in json.loads((LIVE/n).read_text())]
def key(w):return re.sub(r"[\s\-‐‑‒–—−']", "", unicodedata.normalize('NFKC',w).casefold().replace('’',"'"))
old_keys={key(e['word']) for e in old};assert len(old)==len(old_keys)==manifest['count']
bad=re.compile(r"\b(?:slur|racist|derogatory|vulgar|obscene|offensive term|sexual intercourse|pornograph\w*|prostitut\w*|fuck\w*|shit\w*|cunt|bitch|nigger|faggot|rape|masturbat\w*|genital\w*|idiot|retard\w*|goddam\w*)\b",re.I)
def tokens(s):return set(re.findall(r"[a-z][a-z-]*",s.casefold()))
stop=set("a an the of in on by to with for and or from as at is are be that this those these it they he she you i its his her their our them us him not or was were been being will would can could should do does have has had very more most some any such one two".split())
data={}
for name,p in [('noun','n'),('verb','v'),('adj','a'),('adv','r')]:
 for line in (WN/f'data.{name}').read_text(encoding='utf-8').splitlines():
  if not line[:1].isdigit():continue
  raw,gloss=line.split('|',1);parts=raw.split();off,lex,typ=parts[:3];n=int(parts[3],16)
  words=[re.sub(r'\((?:a|p|ip)\)$','',parts[4+2*i]) for i in range(n)]
  j=4+2*n;nptr=int(parts[j]);j+=1
  data[p,off]=(words,[parts[j+i*4:j+i*4+4] for i in range(nptr)],re.findall(r'"([^"]+)"',gloss),re.split(r'[;,]\s*"',gloss,1)[0].strip().rstrip(';').strip(),int(lex))
counts={}
for line in (WN/'index.sense').read_text().splitlines():
 v=line.split()
 if len(v)!=4:continue
 w,code=v[0].split('%',1);p={'1':'n','2':'v','3':'a','4':'r','5':'a'}.get(code[0])
 if p:counts[(w.casefold(),p,v[1])]=(int(v[3]),int(v[2]))
posnames={'n':'noun','v':'verb','a':'adjective','r':'adverb'}
def display(w):return w.replace('_',' ').strip().lower()
def matches(w,ex):
 w=re.escape(w)
 return bool(re.search(r'(?<![a-z])'+w+r'(?:s|es|ed|ing|ly)?(?![a-z])',ex,re.I))
# Select a clear single-word headword with genuine same-sense synonyms.
candidates=collections.defaultdict(list)
for (p,off),(words,refs,examples,meaning,lex) in data.items():
 if len(meaning)<8 or bad.search(meaning) or any(c in meaning for c in ['<','>']):continue
 for i,raw in enumerate(words,1):
  # Do not introduce proper nouns as common words.
  if not re.fullmatch(r'[a-z][a-z-]{2,28}',raw) or bad.search(raw):continue
  w=raw
  if key(w) in old_keys:continue
  syn=list(dict.fromkeys(display(s) for s in words if key(display(s))!=key(w) and not bad.search(display(s))))[:5]
  if not syn:continue
  ant=[]
  for symbol,o,tpos,indices in refs:
   if symbol!='!':continue
   fr,to=int(indices[:2],16),int(indices[2:],16)
   if fr!=i:continue
   target=data.get(('a' if tpos=='s' else tpos,o))
   if target and 0<to<=len(target[0]):
    a=display(target[0][to-1])
    if key(a)!=key(w) and not bad.search(a):ant.append(a)
  n,rank=counts.get((w,p,off),(0,20))
  authentic=[e.strip() for e in examples if len(e.strip())>=8 and matches(w,e) and not bad.search(e)]
  info=dict(word=w,pos=posnames[p],meaning=meaning[:1].upper()+meaning[1:].rstrip('.')+'.',urdu='',synonyms=syn,antonyms=list(dict.fromkeys(ant))[:5],examples=authentic[:2],topic='General vocabulary',editorial=False,source='WordNet 3.0',article='')
  ctx=(tokens(meaning+' '+' '.join(syn))-stop-{w})
  # Favor higher-frequency senses, authentic usage, and relationships.
  score=10*n-max(0,rank-1)*2+5*bool(authentic)+2*bool(ant)
  candidates[w].append((score,n,rank,ctx,info))
print('Unique candidate headwords',len(candidates),flush=True)
# Collect up to five strongest sentence samples for each sense using CC0 dataset.
# Matching token alone is not an endorsement of a particular sense.
best={}
english_count=0
cc0=set()
with (P/'sentences_CC0.csv').open(encoding='utf-8') as f:
 for line in f:
  t=line.split('\t',2)
  if len(t)>2 and t[1]=='eng':cc0.add(t[0])
with bz2.open(P/'eng_sentences_detailed.tsv.bz2','rt',encoding='utf-8') as f:
 for line in f:
  t=line.rstrip('\n').split('\t',5)
  if len(t)<4 or t[1]!='eng':continue
  english_count+=1
  sid,sentence,author=t[0],t[2].strip(),t[3]
  if sid not in cc0 and (not author or author==r'\N'):continue
  if len(sentence)<12 or len(sentence)>180 or not re.search(r'[.?!]$',sentence) or bad.search(sentence):continue
  st=tokens(sentence)
  common=[w for w in st if w in candidates]
  if not common:continue
  for w in common:
   for j,(score,n,rank,ctx,info) in enumerate(candidates[w]):
    if info['examples']: continue
    overlap=len(ctx & st)
    # Prefer matching definitions/synonyms in context; otherwise retain a
    # corpus hit only for top-ranked sense, clearly labeled as unverified sense.
    if overlap==0 and rank>1:continue
    val=overlap*100+min(45,len(st))-abs(len(sentence)-65)/20
    if val>best.get((w,j),(-1,None,None,None))[0]:
     best[w,j]=(val,sid,sentence,overlap,author,sid in cc0)
print('English Tatoeba sentences scanned',english_count,'sense hits',len(best),flush=True)
# Choose the sense with evidence, frequency, and domain-relevant general terms.
all_rows=[]
seen=old_keys.copy()
for w,opts in candidates.items():
 options=[]
 for j,(base,n,rank,ctx,info) in enumerate(opts):
  corpus=best.get((w,j))
  quality=3 if info['examples'] else (2 if corpus and corpus[3]>0 else 1 if corpus else 0)
  opt_score=(base+quality*9+2*bool(info['antonyms']),quality,n,-rank)
  options.append((opt_score,quality,n,info,corpus))
 opt_score,quality,n,entry,corpus=max(options,key=lambda x:x[0])
 # Favor common/educational terms. Genuine usage helps outweigh rare jargon.
 all_rows.append((n>0, quality, min(n,100), opt_score, w,entry,corpus))
all_rows.sort(key=lambda x:(x[1]>0,x[0],x[1],x[2],x[3],x[4]),reverse=True)
need=30000-len(old)
added=[];example_stats=collections.Counter()
for _,quality,n,score,w,entry,corpus in all_rows:
 if key(w) in seen:continue
 seen.add(key(w))
 if entry['examples']:
  entry['example_source']='WordNet 3.0'
  example_stats['wordnet']+=1
 elif corpus:
  _,sid,s,overlap,author,zero=corpus
  entry['example_url']='https://tatoeba.org/en/sentences/show/'+sid
  entry['example_source']='Tatoeba CC0 1.0' if zero else 'Tatoeba CC BY 2.0 FR'
  entry['example_author']=author if author!=r'\N' else ''
  entry['example_text']=s
  if zero:
   entry['examples']=[s+'\n— Tatoeba (CC0 1.0), '+entry['example_url']]
  else:
   entry['examples']=[s+'\n— '+author+', Tatoeba ('+entry['example_url']+'), CC BY 2.0 FR (https://creativecommons.org/licenses/by/2.0/fr/)']
  entry['example_note']='Authentic usage; sense match not manually verified.'
  example_stats['tatoeba_context' if overlap else 'tatoeba_keyword']+=1
 else:
  # A dictionary context sentence, not a fabricated quotation or attested
  # natural usage example. The explicit label travels with the text.
  d=entry['meaning'].rstrip('.')
  entry['examples']=[f'Definition-based usage note: The term “{w}” has the meaning “{d[:1].lower()+d[1:]}”.']
  entry['example_source']='Definition-based usage note (not attested)'
  entry['example_note']='An explanatory sentence, not an attested example.'
  example_stats['definition_note']+=1
 if not entry['antonyms']:entry['antonym_note']='No direct antonym is recorded for this sense.'
 added.append(entry)
 if len(added)==need:break
assert len(added)==need,(len(added),need)
assert len({key(e['word']) for e in old+added})==30000
assert all(e['meaning'] and e['synonyms'] and e['examples'] for e in old+added)
# Preserve all existing shards exactly, append new parts. Old app supports schema 2.
added.sort(key=lambda e:e['word'])
parts=manifest['parts'].copy()
for i in range(0,len(added),1000):
 shard=f'catalog-{len(parts)+1:02}.json'
 parts.append(shard);(OUT/shard).write_text(json.dumps(added[i:i+1000],ensure_ascii=False,separators=(',',':')),encoding='utf-8')
manifest.update(count=len(old)+len(added),parts=parts,generated_at=str(datetime.datetime.now(ZoneInfo('Asia/Karachi')).date()),version=datetime.datetime.now(ZoneInfo('Asia/Karachi')).strftime('%Y-%m-%d.%H%M%S'),example_sources={'wordnet':'WordNet 3.0 license','tatoeba':'Tatoeba CC0 1.0 or CC BY 2.0 FR; author, URL and license credits are stored per entry.','definition_note':'Explicitly labeled explanatory usage notes, not attested sentences.'})
(OUT/'catalog.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
stats={'old':len(old),'added':len(added),'total':len(old)+len(added),'example_stats':dict(example_stats),'direct_antonyms':sum(bool(e['antonyms']) for e in old+added),'urdu':sum(bool(e['urdu']) for e in old+added),'editorial':sum(bool(e['editorial']) for e in old+added),'duplicates':0}
(P/'stats.json').write_text(json.dumps(stats,indent=2))
print(json.dumps(stats,indent=2),flush=True)
