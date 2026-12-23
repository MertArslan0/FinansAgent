"""Verified Wings TL PDF reader; rejects documents whose totals do not reconcile."""
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
import re
import unicodedata

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold().replace('ı','i')) if not unicodedata.combining(c))

def category(desc):
    t=norm(desc)
    for pat,c in [
        (r'kart.*(?:ucret|aidat)|yillik.*(?:ucret|aidat)|faiz|komisyon|bsmv|kkdf','Banka masrafı'),
        (r'prime|youtube|apple|twitch|spotify|netflix|disney','Dijital hizmetler'),
        (r'amazon|hepsipay|hepsiburada|trendyol','Online alışveriş'),
        (r'hdi|sigorta','Sigorta'),(r'pegasus|thy|havayol|airlines','Seyahat'),
        (r'hgs|otopark|metro|taksi','Ulaşım HGS'),
        (r'tt\s*mobil|tt\s*mobyl|turk\s*telekom|turkcell|vodafone','Telefon faturası'),
        (r'uber\s*eats|yemek|restaurant|restoran|burger|pizza','Yemek'),
        (r'migros|carrefour|\bmarket\b|\bbim\b|\ba101\b','Market')]:
        if re.search(pat,t):return c
    return 'İncelenecek'

def decode(s,legacy):
    if not legacy:return s
    return ''.join(bytes([ord(c)]).decode('cp037') if ord(c)<256 else c for c in s)

def parse_wings(path):
    try: import fitz
    except ImportError: raise ValueError('PDF desteği için PyMuPDF kurulmalı: python -m pip install pymupdf')
    doc=fitz.open(path)
    if doc.needs_pass: doc.close(); raise ValueError('Şifreli PDF; önce bankanızın normal yönteminde açıp şifresiz kopya alın.')
    try:
        rows=[]; totals=[]; previous=None; payment_sum=Decimal(0); period=""
        # Characters are sometimes embedded using an old EBCDIC encoding.
        for p in doc:
            legacy=bool(re.search('[ðñòóôõö÷øù]{2,}',p.get_text()))
            scale=p.rect.width/595.2
            lines=[]
            for block in p.get_text('rawdict')['blocks']:
                for ln in block.get('lines',[]):
                    for span in ln.get('spans',[]):
                        for ch in span.get('chars',[]):
                            x,y=ch['origin']; x/=scale;y/=scale
                            old=next((r for r in lines if abs(r[0]-y)<3.7),None)
                            if old is None: old=[y,[]];lines.append(old)
                            old[1].append((x,ch['c']))
            def segment(chars,a,b):
                return ''.join(decode(c,legacy) for x,c in sorted(chars) if a<=x<b).strip()
            for y,chars in sorted(lines):
                left=segment(chars,45,98); desc=segment(chars,98,379); amt=segment(chars,379,442).replace(' ','')
                whole=segment(chars,40,570)
                header=norm(segment(chars,20,570))
                cut=re.match(r"hesap\s*kesim\s*tarihi\s*(\d{2}/\d{2}/\d{4})",header)
                if cut:period=datetime.strptime(cut[1],"%d/%m/%Y").date().isoformat()
                # Available amount column in a statement row only, never points/remaining installments.
                if not re.fullmatch(r'\d{1,3}(?:,\d{3})*\.\d{2}(?:\(-\))?|\d+\.\d{2}(?:\(-\))?',amt):continue
                amount=Decimal(amt.replace(',','').replace('(-)',''))*(-1 if '(-)' in amt else 1)
                n=norm(desc)
                if re.search(r'gnl|g\s*n\s*l|genel',norm(whole)) and 'toplam' in norm(whole):
                    totals.append(amount);continue
                if 'bakiy' in n and 'don' in n and not re.fullmatch(r'\d{2}/\d{2}/\d{4}',left):
                    previous=amount;continue
                if not re.fullmatch(r'\d{2}/\d{2}/\d{4}',left):continue
                if 'nternet' in n or 'odemeniz' in n or ('od m' in n and 't s' in n) or ('öd m' in n):
                    payment_sum+=amount;continue
                # Strip phone/account/reference suffixes to avoid exporting unnecessary identifiers.
                desc=re.sub(r'[- ]\d{7,}\b','',desc)
                desc=' '.join(desc.split())
                if not desc:continue
                rows.append({'EKSTRE_TARIHI':period,'ISLEM_TARIHI':datetime.strptime(left,'%d/%m/%Y').date().isoformat(),'IS_YERI':desc,'KATEGORI':category(desc),'TUTAR_TL':str(amount),'ACIKLAMA':'PDF - otomatik ayrıştırıldı'})
        if not period: raise ValueError('PDF içindeki hesap kesim tarihi doğrulanamadı.')
        for row in rows:row['EKSTRE_TARIHI']=period
        if not rows or not totals:raise ValueError('Wings biçimi veya toplam satırı doğrulanamadı.')
        calculated=sum((Decimal(r['TUTAR_TL']) for r in rows),Decimal(0))
        expected=totals[-1]-(previous or Decimal(0))-payment_sum
        if calculated!=expected: raise ValueError(f'PDF mutabakatı başarısız: çıkarılan {calculated} TL, beklenen {expected} TL. Veri eklenmedi.')
        return rows
    finally: doc.close()
