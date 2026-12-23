"""Explainable local review rules. Flags are not fraud determinations."""
from collections import Counter, defaultdict
from decimal import Decimal
from statistics import median
import re
from pdf_reader import norm, category

LEVELS={3:'Öncelikli',2:'Kontrol et',1:'İncelenecek'}
def money(n):return f'{n:,.2f}'.replace(',','X').replace('.',',').replace('X','.')+' TL'
def merchant(r):return ' '.join(norm(r['IS_YERI']).split())
def amount(r):return Decimal(r['TUTAR_TL'])

def review(rows, period):
    """Use only strictly earlier statement periods for historical comparisons."""
    if not period:return []
    positives=[r for r in rows if amount(r)>0]
    counts=Counter((r['EKSTRE_TARIHI'],r['ISLEM_TARIHI'],merchant(r),amount(r)) for r in positives)
    histories=defaultdict(list)
    for r in positives:histories[merchant(r)].append(r)
    out=[]
    for r in positives:
        if period!='all' and not r['EKSTRE_TARIHI'].startswith(period):continue
        a=amount(r); m=merchant(r); reasons=[];level=0
        def add(n,short,detail):
            nonlocal level
            reasons.append((n,short,detail));level=max(level,n)
        c=r['KATEGORI']
        if c=='Banka masrafı' or category(r['IS_YERI'])=='Banka masrafı':
            add(3,'Banka masrafı','Kart aidatı, faiz, komisyon veya benzeri banka masrafı tanımı. Banka ekstresinden türünü doğrula.')
        count=counts[(r['EKSTRE_TARIHI'],r['ISLEM_TARIHI'],m,a)]
        if count>1 and not re.search(r'taksit|\b\d{1,2}/\d{1,2}\b',norm(r['IS_YERI']+' '+r['ACIKLAMA'])):
            add(3,'Olası tekrar',f'Aynı ekstre, gün, iş yeri ve tutarda {count} kayıt var. Ayrı alışverişler de olabilir.')
        prior=[amount(p) for p in histories[m] if p['EKSTRE_TARIHI']<r['EKSTRE_TARIHI']]
        if len(prior)>=3:
            med=median(prior)
            if a>=2*med and a-med>=Decimal(500):
                add(2,'Geçmişe göre yüksek',f'Bu iş yerinde önceki {len(prior)} işlemin medyanı {money(med)}; bu işlem {money(a)} ({a/med:.1f} kat).')
        if c=='İncelenecek':
            add(1,'Kategori belirsiz','İş yeri otomatik sınıflandırılamadı; açıklamayı kontrol et. Bu tek başına anomali değildir.')
        if c=='Dijital hizmetler':
            add(1,'Dijital harcama','Abonelik veya tek seferlik ödeme olabilir; tanıyıp tanımadığını kontrol et.')
        if 'hgs' in m:
            add(1,'HGS yüklemesi','Geçişler ve otomatik bakiye yüklemeleriyle karşılaştır.')
        if reasons:
            reasons.sort(key=lambda x:-x[0])
            out.append({'row':r,'level':level,'priority':LEVELS[level],'reason':' · '.join(x[1] for x in reasons),'detail':'\n'.join(x[2] for x in reasons)})
    return sorted(out,key=lambda x:(x['level'],amount(x['row']),x['row']['ISLEM_TARIHI']),reverse=True)

def summary(flags):
    counts=Counter(x['level'] for x in flags)
    return f"{counts[3]} öncelikli · {counts[2]} geçmişe göre kontrol · {counts[1]} incelenecek"
