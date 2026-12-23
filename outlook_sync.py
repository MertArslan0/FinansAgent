"""Read-only Classic Outlook sync, using Windows PowerShell COM automation."""
import base64, json, os, re, subprocess, tempfile
from pathlib import Path
from pdf_reader import parse_wings

def account_ok(value):
    return bool(re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value or ''))

def process_manifest(root, manifest, existing_periods):
    result={k:int(manifest.get(k,0)) for k in ('matched','no_pdf','rejected')}
    result.update(already=0,missing_date=0,errors=[],rows=[],periods=[])
    seen=set(existing_periods)
    for filename in manifest.get('files',[]):
        try:
            if not re.fullmatch(r'statement_\d+\.pdf',filename):raise ValueError()
            p=Path(root)/filename
            if p.stat().st_size>15*1024*1024:raise ValueError()
            with p.open('rb') as f:
                if f.read(5)!=b'%PDF-':raise ValueError()
            rows=parse_wings(p)
            actual={r['EKSTRE_TARIHI'] for r in rows}
            if len(actual)!=1:raise ValueError()
            period=actual.pop()
            if period in seen:result['already']+=1;continue
            result['rows'].extend(rows);result['periods'].append(period);seen.add(period)
        except Exception as exc:
            result['rejected']+=1
            result['errors'].append('PDF doğrulanamadı: '+type(exc).__name__)
    if manifest.get('warnings'):
        result['errors'].append('Klasör tarama sınırına ulaşıldı; bazı mailler taranmamış olabilir.')
    return result

def scan(account, existing_periods):
    if os.name!='nt':raise RuntimeError('Klasik Outlook bağlantısı yalnızca Windows üzerinde çalışır.')
    if not account_ok(account):raise ValueError('Geçerli Outlook e-posta adresini girin.')
    script=Path(__file__).resolve().with_name('outlook_classic.ps1').read_text(encoding='utf-8')
    command=base64.b64encode(script.encode('utf-16le')).decode('ascii')
    powershell=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
    with tempfile.TemporaryDirectory(prefix='finansagent_') as tmp:
        env=dict(os.environ,FINANS_OUTLOOK_ACCOUNT=account,FINANS_OUTLOOK_TEMP=tmp)
        try:
            proc=subprocess.run([str(powershell),'-NoProfile','-NonInteractive','-EncodedCommand',command],
                env=env,capture_output=True,timeout=300,creationflags=subprocess.CREATE_NO_WINDOW)
        except subprocess.TimeoutExpired:raise RuntimeError('Outlook taraması zaman aşımına uğradı. Outlook Classic açıkken yeniden deneyin.') from None
        except OSError:raise RuntimeError('Windows PowerShell başlatılamadı.') from None
        try:manifest=json.loads(proc.stdout.decode('utf-8-sig'))
        except (ValueError,UnicodeError):raise RuntimeError('Outlook Classic yanıt vermedi. Outlook oturumunu kontrol edin.') from None
        if proc.returncode or 'error' in manifest:
            msg={'ACCOUNT_NOT_FOUND':'Bu e-posta adresi Outlook Classic içinde bulunamadı. Hesap ayarlarını kontrol edin.',
                 'STORE_NOT_FOUND':'Outlook posta kutusu henüz hazır değil. Eşitlemenin bitmesini bekleyin.',
                 'FOLDER_LIMIT':'Outlook klasör tarama sınırı aşıldı.'}
            raise RuntimeError(msg.get(manifest.get('error'),'Outlook Classic bağlantısı kurulamadı. Klasik Outlook açık ve oturum açılmış olmalı.'))
        return process_manifest(tmp,manifest,existing_periods)
