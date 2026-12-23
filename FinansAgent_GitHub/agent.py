"""Local spending assistant. No external AI calls or payment actions."""
import csv, json, os, re, sqlite3, sys
from collections import defaultdict
from datetime import date,datetime
from decimal import Decimal,InvalidOperation
from pathlib import Path
from pdf_reader import norm,parse_wings
from anomalies import review,summary

FIELDS=['EKSTRE_TARIHI','ISLEM_TARIHI','IS_YERI','KATEGORI','TUTAR_TL','ACIKLAMA']
MONTHS='Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık'.split()
BASE=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
ROOT=Path(os.getenv('LOCALAPPDATA',str(Path.home()))) / 'FinansAgent'
ROOT.mkdir(parents=True,exist_ok=True)

def tl(n):return f'{Decimal(n):,.2f}'.replace(',','X').replace('.',',').replace('X','.')+' TL'
def monthname(m):return MONTHS[int(m[5:7])-1]+' '+m[:4]
def valid_rows(rows):
    result=[]
    for i,r in enumerate(rows,1):
        if not all(k in r for k in FIELDS):raise ValueError('CSV kolonları başlangıç verisiyle aynı olmalı.')
        vals={k:str(r[k]).strip() for k in FIELDS}
        date.fromisoformat(vals['EKSTRE_TARIHI']);date.fromisoformat(vals['ISLEM_TARIHI'])
        a=Decimal(vals['TUTAR_TL'])
        if not a.is_finite():raise ValueError(f'Geçersiz tutar: satır {i}')
        vals['TUTAR_TL']=str(a.quantize(Decimal('.01')))
        if not vals['IS_YERI'] or not vals['KATEGORI']:raise ValueError(f'Boş alan: satır {i}')
        result.append(vals)
    if not result:raise ValueError('Veri dosyası boş.')
    return result

def read_csv(path):
    with open(path,encoding='utf-8-sig',newline='') as f:return valid_rows(list(csv.DictReader(f)))

class Data:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS tx (id INTEGER PRIMARY KEY, EKSTRE_TARIHI TEXT, ISLEM_TARIHI TEXT, IS_YERI TEXT, KATEGORI TEXT, TUTAR_TL TEXT, ACIKLAMA TEXT)')
        self.db.commit()
    def rows(self):
        return [dict(zip(FIELDS,r)) for r in self.db.execute('SELECT '+','.join(FIELDS)+' FROM tx ORDER BY EKSTRE_TARIHI, ISLEM_TARIHI,id')]
    def add(self,rows):
        rows=valid_rows(rows)
        periods=sorted({r['EKSTRE_TARIHI'] for r in rows})
        with self.db:
            for p in periods:self.db.execute('DELETE FROM tx WHERE EKSTRE_TARIHI=?',(p,))
            self.db.executemany('INSERT INTO tx ('+','.join(FIELDS)+') VALUES (?,?,?,?,?,?)',[tuple(r[k] for k in FIELDS) for r in rows])
        return len(rows)
    def months(self):return sorted({r['EKSTRE_TARIHI'][:7] for r in self.rows()},reverse=True)

def subset(rows,month):return rows if month=='all' else [r for r in rows if r['EKSTRE_TARIHI'].startswith(month)]
def aggregate(rows,key):
    d=defaultdict(Decimal)
    for r in rows:d[r[key]]+=Decimal(r['TUTAR_TL'])
    return sorted(d.items(),key=lambda x:x[1],reverse=True)
def total(rows):return sum((Decimal(r['TUTAR_TL']) for r in rows),Decimal(0))

def findings(rows):
    result=[]
    fees=[r for r in rows if r['KATEGORI']=='Banka masrafı' or re.search(r'aidat|komisyon|faiz|kart.*ucret',norm(r['IS_YERI']))]
    result.append(('Banka masrafları',tl(total(fees))+' — incelenen kayıtlarda '+str(len(fees))+' işlem.' if fees else 'Okunan işlemlerde kart aidatı, faiz veya komisyon bulunmadı.'))
    apple=[r for r in rows if 'apple' in norm(r['IS_YERI'])]
    if apple:result.append(('Apple harcamaları',f'{len(apple)} işlem, net {tl(total(apple))}. Abonelik mi satın alma mı, kontrol edilmeli.'))
    hgs=[r for r in rows if 'hgs' in norm(r['IS_YERI'])]
    if hgs:result.append(('HGS yüklemeleri',f'{len(hgs)} işlem, net {tl(total(hgs))}. Kullanım ve otomatik bakiye ayarlarını karşılaştır.'))
    refunds=[r for r in rows if Decimal(r['TUTAR_TL'])<0]
    if refunds:result.append(('İadeler',f'{len(refunds)} iade, {tl(-total(refunds))}. Net harcamadan düşüldü.'))
    unclear=[r for r in rows if r['KATEGORI']=='İncelenecek']
    if unclear:result.append(('Sınıflandırılamayan',f'{len(unclear)} işlem, {tl(total(unclear))}. İş yeri/açıklama kontrol edilmeli.'))
    dup=defaultdict(list)
    for r in rows:
        if Decimal(r['TUTAR_TL'])>0:dup[(r['EKSTRE_TARIHI'],r['ISLEM_TARIHI'],r['IS_YERI'],r['TUTAR_TL'])].append(r)
    suspect=[v for v in dup.values() if len(v)>1 and not any('taksit' in norm(x['IS_YERI']+' '+x['ACIKLAMA']) for x in v)]
    if suspect:result.append(('Olası mükerrer ödeme',f'{len(suspect)} aynı gün/iş yeri/tutar grubu. Kesin hata olduğu söylenemez.'))
    large=sorted([r for r in rows if Decimal(r['TUTAR_TL'])>0],key=lambda r:Decimal(r['TUTAR_TL']),reverse=True)
    if large:result.append(('En yüksek işlem',large[0]['IS_YERI']+' — '+tl(large[0]['TUTAR_TL'])+'. Yüksek olması tek başına anomali değildir.'))
    return result

def detect_month(query,months):
    t=norm(query)
    if re.search(r'\b(tum|hepsi|butun)\b',t):return 'all'
    m=re.search(r'\b(20\d{2})[-./](0[1-9]|1[0-2])\b',t)
    if m:return m[1]+'-'+m[2]
    yr=re.search(r'\b20\d{2}\b',t)
    for i,name in enumerate(MONTHS,1):
        if re.search(r'\b'+norm(name)+r'\b',t):
            matches=[x for x in months if x[5:]==f'{i:02d}' and (not yr or x[:4]==yr[0])]
            return matches[0] if matches else ((yr[0] if yr else (months[0][:4] if months else str(date.today().year)))+f'-{i:02d}')
    if 'son ay' in t or 'en son' in t:return months[0] if months else None

def respond(query,rows,active,months):
    t=norm(query); m=detect_month(t,months)
    if m and m!='all' and m not in months:return active,'Bu aya ait ekstre yok. Mevcut aylar: '+', '.join(map(monthname,months))
    if m:active=m
    if 'karsilastir' in t or 'kiyasla' in t:
        lines=[f'{monthname(x)}: {tl(total(subset(rows,x)))}' for x in reversed(months)]
        if len(months)>=2:
            a,b=total(subset(rows,months[0])),total(subset(rows,months[1]))
            if b:lines.append(f'Son iki dönem farkı: %{(a-b)/b*100:.1f}')
        return active,'\n'.join(lines) or 'Karşılaştırma için veri yok.'
    if active is None:return active,'Önce hangi ekstre ayına bakalım? '+', '.join(map(monthname,months))
    part=subset(rows,active); title='Tüm ekstre dönemleri' if active=='all' else monthname(active)
    if re.search('anomali|anormal|supheli|incele|gereksiz|sacma',t):
        flags=review(rows,active)
        return active,title+' — '+summary(flags)+'\n'+'\n'.join(f"• {x['priority']}: {x['row']['IS_YERI']} — {tl(x['row']['TUTAR_TL'])} — {x['reason']}" for x in flags[:10])+'\nTam liste sağdaki sekmede. Uyarılar kesin hata değildir.'
    if re.search('aidat|faiz|komisyon|masraf',t):
        return active,title+' — İncelenecek noktalar:\n'+'\n'.join('• '+k+': '+v for k,v in findings(part))
    if re.search('abonelik|dijital|apple|youtube|prime',t):
        v=[r for r in part if r['KATEGORI']=='Dijital hizmetler'];return active,title+' — Dijital harcamalar: '+tl(total(v))+'\n'+'\n'.join(f'• {k}: {tl(a)}' for k,a in aggregate(v,'IS_YERI'))+'\nHer dijital işlem kesin abonelik değildir.'
    if re.search('en cok|en buyuk|is yeri|magaza|nerelere',t):
        return active,title+' — İş yerlerine göre net harcama:\n'+'\n'.join(f'• {k}: {tl(a)}' for k,a in aggregate(part,'IS_YERI')[:10])
    if m or re.search('harca|ozet|grafik|analiz|toplam|ne kadar|kategori',t):
        return active,f'{title}: net {tl(total(part))}, {len(part)} işlem/iade.\n'+'\n'.join(f'• {k}: {tl(a)}' for k,a in aggregate(part,'KATEGORI'))+'\nGrafik güncellendi. İstersen masrafları veya dijital hizmetleri inceleyebiliriz.'
    if re.search('merhaba|selam|yardim|ne yap',t):return active,'Hangi ekstre ayını inceleyelim? '+', '.join(map(monthname,months))+'\nÖrnek: "Kasım harcamalarım", "kart aidatı var mı?", "ayları karşılaştır".'
    return active,'Bunu henüz anlayamadım. Ay seç, harcamalar, abonelikler, masraflar veya karşılaştırma hakkında sor.'
