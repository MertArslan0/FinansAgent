"""Entirely synthetic, intentionally includes known anomaly cases."""
from decimal import Decimal
from agent import FIELDS
def fake(p,d,merchant,amount,category):
    return dict(zip(FIELDS,[p,d,merchant,category,format(Decimal(str(amount)),'.2f'),'Sentetik demo']))
def sample_rows():
    rows=[]
    for month,amounts in [('09',[100,160,200]),('10',[130,180,250])]:
        for i,v in enumerate(amounts):
            rows.append(fake(f'2026-{month}-23',f'2026-{month}-{7+i:02d}','Market A',v,'Market'))
        rows += [fake(f'2026-{month}-23',f'2026-{month}-10','Restoran B',350,'Yemek'),fake(f'2026-{month}-23',f'2026-{month}-15','Dijital Servis',150,'Dijital hizmetler')]
    p='2026-11-23'
    for i,(m,a,c) in enumerate([('Market A',1100,'Market'),('Kart aidatı',600,'Banka masrafı'),('Örnek İş Yeri',100,'İncelenecek'),('Örnek İş Yeri',100,'İncelenecek'),('Dijital Servis',160,'Dijital hizmetler'),('Restoran B',350,'Yemek'),('Restoran B',-50,'Yemek'),('HGS',200,'Ulaşım HGS')]):
        rows.append(fake(p,'2026-11-12' if m=='Örnek İş Yeri' else f'2026-11-{i+4:02d}',m,a,c))
    return rows
