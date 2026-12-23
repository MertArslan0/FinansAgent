import tkinter as tk
import threading, queue
from outlook_sync import scan, account_ok
from tkinter import ttk,filedialog,messagebox,simpledialog
from pathlib import Path
from datetime import datetime
from decimal import Decimal
import csv
from agent import *
from anomalies import review, summary
from llm_agent import run as run_agent,settings
BG='#eef2f7'; PANEL='#ffffff'; NAVY='#172b42'; TEXT='#1a2a3d'; MUTED='#62758a'; ACC='#087f78'; LINE='#dae3eb'
class App:
    def __init__(self, root):
        self.root=root;root.title('FinansAgent | Kişisel Harcama Asistanı');root.geometry('1160x790');root.minsize(940,680);root.config(bg=BG)
        self.data=Data(ROOT/'finans.sqlite3')
        if not self.data.rows() and (BASE/'baslangic_verisi.csv').exists():self.data.add(read_csv(BASE/'baslangic_verisi.csv'))
        self.ask_busy=False;self.cloud_enabled=tk.BooleanVar(value=False);self.agent_queue=queue.Queue();self.active=next(iter(self.data.months()),None);self.monthmap={};self.sync_queue=queue.Queue();self.sync_busy=False;self.config_file=ROOT/'outlook_classic_config.json'
        self.style=ttk.Style();self.style.theme_use('clam');self.style.configure('Treeview',rowheight=25,font=('Segoe UI',10));self.style.configure('Treeview.Heading',font=('Segoe UI',10,'bold'));self.style.configure('TCombobox',padding=6)
        header=tk.Frame(root,bg=NAVY,padx=22,pady=13);header.pack(fill='x');tk.Label(header,text='FinansAgent',font=('Segoe UI',23,'bold'),fg='white',bg=NAVY).pack(side='left');tk.Label(header,text='Yerel harcama analizi',font=('Segoe UI',11),fg='#b8cfdf',bg=NAVY).pack(side='left',padx=18)
        self.syncbtn=self.button(header,'Outlook bağla / güncelle',self.outlook,ACC);self.syncbtn.pack(side='right',padx=(8,0));self.button(header,'PDF / CSV ekle',self.load,ACC).pack(side='right');self.button(header,'Raporu dışa aktar',self.export,'#425c76').pack(side='right',padx=8)
        main=tk.Frame(root,bg=BG,padx=14,pady=14);main.pack(fill='both',expand=True)
        main.columnconfigure(0,weight=2,minsize=380);main.columnconfigure(1,weight=3,minsize=540);main.rowconfigure(0,weight=1)
        left=tk.Frame(main,bg=PANEL,padx=15,pady=15);left.grid(row=0,column=0,sticky='nsew',padx=(0,8))
        right=tk.Frame(main,bg=PANEL,padx=15,pady=15);right.grid(row=0,column=1,sticky='nsew',padx=(8,0))
        tk.Label(left,text='Agent ile konuş',font=('Segoe UI',17,'bold'),fg=TEXT,bg=PANEL).pack(anchor='w')
        tk.Label(left,text='Ekstre dönemini seç veya sorunu yaz.',fg=MUTED,bg=PANEL,font=('Segoe UI',10)).pack(anchor='w',pady=(2,12))
        self.combo=ttk.Combobox(left,state='readonly');self.combo.pack(fill='x');self.combo.bind('<<ComboboxSelected>>',self.pick)
        self.chat=tk.Text(left,wrap='word',font=('Segoe UI',11),bg='#f3f7fa',fg=TEXT,relief='flat',padx=11,pady=9,state='disabled',spacing3=5,height=16);self.chat.pack(fill='both',expand=True,pady=(10,8));self.chat.tag_configure('agent',foreground=ACC,font=('Segoe UI',10,'bold'));self.chat.tag_configure('user',foreground='#315886',font=('Segoe UI',10,'bold'))
        chips=tk.Frame(left,bg=PANEL);chips.pack(fill='x',pady=3)
        for t in ['Anomaliler','Harcamalar','Masraflar','Karşılaştır']:
            self.button(chips,t,lambda x=t:self.ask(x),'#e2eaf0',TEXT,9).pack(side='left',padx=(0,4))
        tk.Checkbutton(left,text='Gemini ile araç seçimi (isteğe bağlı)',variable=self.cloud_enabled,command=self.toggle_cloud,bg=PANEL,fg=MUTED,anchor='w').pack(fill='x')
        entrybar=tk.Frame(left,bg=PANEL);entrybar.pack(fill='x',pady=(6,0));self.entry=tk.Entry(entrybar,font=('Segoe UI',11),relief='solid',bd=1);self.entry.pack(side='left',fill='x',expand=True,ipady=8,padx=(0,6));self.entry.bind('<Return>',lambda e:self.send());self.button(entrybar,'Gönder',self.send,ACC).pack(side='right')
        self.label=tk.Label(right,text='Ekstre analizi',font=('Segoe UI',16,'bold'),fg=TEXT,bg=PANEL);self.label.pack(anchor='w'); self.total=tk.Label(right,text='—',font=('Segoe UI',29,'bold'),fg=NAVY,bg=PANEL);self.total.pack(anchor='w')
        self.meta=tk.Label(right,text='Ay seçildiğinde grafik gösterilir.',font=('Segoe UI',10),fg=MUTED,bg=PANEL);self.meta.pack(anchor='w',pady=(0,8))
        self.tabs=ttk.Notebook(right);self.tabs.pack(fill='both',expand=True)
        self.review_tab=tk.Frame(self.tabs,bg=PANEL,padx=8,pady=8);self.overview_tab=tk.Frame(self.tabs,bg=PANEL,padx=8,pady=8)
        self.tabs.add(self.review_tab,text='İncelenecek işlemler');self.tabs.add(self.overview_tab,text='Grafik ve tüm işlemler')
        self.flag_count=tk.Label(self.review_tab,fg='#9a4b19',bg=PANEL,font=('Segoe UI',11,'bold'),anchor='w');self.flag_count.pack(fill='x',pady=(0,6))
        tk.Label(self.review_tab,text='Öncelik sırasına göre. Ayrıntı için işlemi seç.',fg=MUTED,bg=PANEL,font=('Segoe UI',9)).pack(anchor='w')
        area=tk.Frame(self.review_tab,bg=PANEL);area.pack(fill='both',expand=True,pady=6)
        self.flags=ttk.Treeview(area,columns=('priority','merchant','amount','reason'),show='headings',height=6)
        for col,title,width in [('priority','Öncelik',83),('merchant','İş yeri',132),('amount','Tutar',88),('reason','Neden',150)]:
            self.flags.heading(col,text=title);self.flags.column(col,width=width,minwidth=55,anchor='e' if col=='amount' else 'w')
        scroll=ttk.Scrollbar(area,orient='vertical',command=self.flags.yview);self.flags.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y');self.flags.pack(side='left',fill='both',expand=True)
        for lev,bg in [(3,'#fce4e4'),(2,'#fff0d7'),(1,'#edf2f7')]:self.flags.tag_configure(str(lev),background=bg)
        self.flags.bind('<<TreeviewSelect>>',self.flag_detail)
        self.details=tk.Text(self.review_tab,height=6,wrap='word',bg='#f3f7fa',fg=TEXT,relief='flat',font=('Segoe UI',10),padx=8,pady=6,state='disabled');self.details.pack(fill='x')
        tk.Label(self.review_tab,text='Uyarılar kesin hatalı işlem veya dolandırıcılık tespiti değildir.',fg=MUTED,bg=PANEL,font=('Segoe UI',9)).pack(anchor='w',pady=(5,0))
        self.chart=tk.Canvas(self.overview_tab,bg=PANEL,height=280,highlightthickness=0);self.chart.pack(fill='x');self.chart.bind('<Configure>',lambda e:self.draw())
        self.table=ttk.Treeview(self.overview_tab,columns=('date','merchant','category','amount'),show='headings',height=7);self.table.pack(fill='both',expand=True,pady=(10,0))
        for col,title,width in [('date','İşlem tarihi',90),('merchant','İş yeri',180),('category','Kategori',125),('amount','Tutar (TL)',95)]:self.table.heading(col,text=title);self.table.column(col,width=width,minwidth=65,anchor='e' if col=='amount' else 'w')
        tk.Label(self.overview_tab,text='Tutarlar ekstre dönemine göre; iadeler düşülür.',bg=PANEL,fg=MUTED,font=('Segoe UI',9)).pack(anchor='w',pady=(7,0))
        self.flag_map={};self.refresh_months();self.refresh();self.say('Agent',self.welcome());self.root.after(100,self.poll_sync); self.root.after(100,self.poll_agent); self.root.after(800,self.auto_sync)
    def set_detail(self,msg):
        self.details.configure(state='normal');self.details.delete('1.0','end');self.details.insert('1.0',msg);self.details.configure(state='disabled')
    def flag_detail(self,event=None):
        selected=self.flags.selection()
        if not selected or selected[0] not in self.flag_map:return
        f=self.flag_map[selected[0]];r=f['row']
        self.set_detail(f"{r['IS_YERI']} · {tl(r['TUTAR_TL'])}\nİşlem: {r['ISLEM_TARIHI']} | Ekstre: {r['EKSTRE_TARIHI']}\n{f['detail']}")
    def refresh_flags(self,allrows):
        self.flags.delete(*self.flags.get_children());self.flag_map={}
        flags=review(allrows,self.active)
        self.flag_count.config(text=summary(flags) if flags else ('İşaretlenen işlem yok' if self.active else 'Henüz ekstre yok'))
        for i,f in enumerate(flags):
            r=f['row'];key=str(i);self.flag_map[key]=f
            self.flags.insert('','end',iid=key,values=(f['priority'],r['IS_YERI'],tl(r['TUTAR_TL']),f['reason']),tags=(str(f['level']),))
        if flags:self.flags.selection_set('0');self.flag_detail()
        else:self.set_detail('Bu dönemde kurallara uyan uyarı bulunmadı. Bu, tüm işlemlerin hatasız olduğunu garanti etmez.')
    def config(self):
        try: return json.loads(self.config_file.read_text(encoding='utf-8'))
        except (OSError,ValueError):return {}
    def outlook(self):
        if self.sync_busy:return
        c=self.config()
        account=simpledialog.askstring('Outlook Classic','Klasik Outlook uygulamasında açık olan e-posta adresini girin. Şifre veya Client ID gerekmez.',initialvalue=c.get('account',''),parent=self.root)
        if account is None:return
        account=account.strip()
        if not account_ok(account):messagebox.showerror('Outlook hesabı','Geçerli e-posta adresini girin.');return
        if not messagebox.askyesno('Outlook erişimi','FinansAgent seçtiğiniz Outlook hesabında son 180 günün Gelen ve Gönderilen klasörlerinde Wings konulu veya Wings isimli PDF eklerini arar. Mail göndermez, silmez veya bağlantı açmaz. Devam edilsin mi?'):return
        auto=messagebox.askyesno('Otomatik güncelleme','Her açılışta yeni Wings ekstreleri kontrol edilsin mi?')
        self.config_file.write_text(json.dumps({'account':account,'auto':auto}),encoding='utf-8')
        self.start_sync(account)
    def auto_sync(self):
        c=self.config()
        if c.get('auto') and account_ok(c.get('account')):self.start_sync(c['account'])
    def start_sync(self,account):
        if self.sync_busy:return
        self.sync_busy=True;self.syncbtn.config(state='disabled')
        self.say('Agent','Outlook Classic kontrol ediliyor. Posta kutusunun eşitlenmiş olduğundan emin olun. Yeni PDF ekstreleri aranıyor…')
        existing={r['EKSTRE_TARIHI'] for r in self.data.rows()}
        def worker():
            try:
                self.sync_queue.put(('ok',scan(account,existing)))
            except Exception as e:self.sync_queue.put(('error',str(e) if isinstance(e,(RuntimeError,ValueError)) else type(e).__name__))
        threading.Thread(target=worker,daemon=True).start()
    def poll_sync(self):
        try:
            kind,data=self.sync_queue.get_nowait()
            if kind=='ok':
                existing={r['EKSTRE_TARIHI'] for r in self.data.rows()}
                newrows=[r for r in data['rows'] if r['EKSTRE_TARIHI'] not in existing]
                if newrows:
                    prior_latest=next(iter(self.data.months()),None)
                    n=self.data.add(newrows)
                    if self.active is None or self.active==prior_latest:self.active=next(iter(self.data.months()),None)
                    self.tabs.select(self.review_tab)
                    dates=sorted({r['EKSTRE_TARIHI'] for r in newrows})
                    message=f'{n} yeni işlem kaydedildi. Ekstreler: '+', '.join(dates)+'. Hangi aya bakalım?'
                else:message='Yeni doğrulanmış PDF ekstre bulunmadı.'
                message+=f"\n{data['matched']} ilgili mail; {data['already']} kayıtlı dönem; {data['no_pdf']} PDF eki olmayan mail; {data['missing_date']} tarihi belirsiz PDF; {data['rejected']} reddedilen PDF."
                if data['no_pdf']:message+='\nPDF eki olmayan bağlantılı mailler açılmaz; ilgili PDF’yi indirip içe aktarabilirsin.'
                if data['errors']:message+='\nMutabakat veya dosya hataları: '+', '.join(data['errors'])
                self.say('Agent',message);self.log('Outlook güncelleme',message);self.refresh_months();self.refresh()
            else:self.say('Agent',data)
            self.sync_busy=False;self.syncbtn.config(state='normal')
        except queue.Empty:pass
        except Exception:
            self.sync_busy=False;self.syncbtn.config(state='normal');self.say('Agent','Güncelleme kaydedilemedi. Veritabanını kontrol edin.')
        self.root.after(100,self.poll_sync)
    def button(self,parent,text,fn,color,fg='white',size=10):
        return tk.Button(parent,text=text,command=fn,bg=color,fg=fg,activebackground=color,activeforeground=fg,relief='flat',bd=0,padx=10,pady=8,font=('Segoe UI',size,'bold'),cursor='hand2')
    def welcome(self):
        return ('Merhaba! '+monthname(self.active)+' için '+summary(review(self.data.rows(),self.active))+' işlem işaretlendi. Önce incelenecek işlemlere bakalım.\n' if self.active else 'Merhaba! Ekstre yükleyerek başlayalım.\n')+'Hangi aya bakalım?\n'+', '.join(monthname(x) for x in self.data.months())+' veya tüm dönemler.\nÖrneğin: "Kasım 2026", "kart aidatı var mı?".'
    def refresh_months(self):
        self.monthmap={'Ay seçin…':None,**{monthname(x):x for x in self.data.months()},'Tüm dönemler':'all'}
        self.combo.configure(values=list(self.monthmap)); self.combo.set(next((k for k,v in self.monthmap.items() if v==self.active),'Ay seçin…'))
    def say(self,who,msg):
        self.chat.configure(state='normal');self.chat.insert('end',who+'\n','agent' if who=='Agent' else 'user');self.chat.insert('end',msg+'\n\n');self.chat.configure(state='disabled');self.chat.see('end')
    def toggle_cloud(self):
        if not self.cloud_enabled.get():return
        if not settings()['GEMINI_API_KEY']:
            self.cloud_enabled.set(False);messagebox.showinfo('LLM ayarı','GEMINI_API_KEY ortam değişkenini veya EXE yanındaki .env dosyasını ayarlayın. Yerel mod kullanılacak.');return
        if not messagebox.askyesno('Bulut model izni','Yalnızca yazdığın soru ve mevcut dönem listesi Google Gemini’ye gönderilir. Ekstre satırları, posta, iş yeri listesi ve hesap bilgisi gönderilmez. Sorularına kişisel bilgi yazma. Devam edilsin mi?'):
            self.cloud_enabled.set(False)
    def ask(self,q):
        if self.ask_busy:return
        self.say('Sen',q)
        rows=self.data.rows();current=self.active;cloud=self.cloud_enabled.get()
        if not cloud:self.finish_ask(q,run_agent(q,rows,current));return
        self.ask_busy=True;self.say('Agent','Gemini araç seçimi yapıyor…')
        def worker():
            result=run_agent(q,rows,current,cloud=True)
            self.agent_queue.put((q,result))
        threading.Thread(target=worker,daemon=True).start()
    def poll_agent(self):
        try:
            q,result=self.agent_queue.get_nowait()
            self.ask_busy=False;self.finish_ask(q,result)
        except queue.Empty:pass
        self.root.after(100,self.poll_agent)
    def finish_ask(self,q,result):
        self.active=result['period'];trace=result['trace'];reply=result['answer']
        if trace['tool'] in ('review_anomalies','bank_fees'):self.tabs.select(self.review_tab)
        elif detect_month(q,self.data.months()):self.tabs.select(self.review_tab)
        else:self.tabs.select(self.overview_tab)
        self.say('Agent',reply+'\n[ '+trace['mode']+' · '+trace['tool']+' · '+str(trace['duration_ms'])+' ms ]')
        self.refresh_months();self.refresh()
        with open(ROOT/'tool_trace.jsonl','a',encoding='utf-8') as f:f.write(json.dumps(trace,ensure_ascii=False)+'\n')
    def send(self):
        q=self.entry.get().strip()
        if q:self.entry.delete(0,'end');self.ask(q)
    def pick(self,event=None):
        choice=self.combo.get()
        if self.monthmap.get(choice):self.ask(choice)
    def refresh(self):
        self.table.delete(*self.table.get_children())
        allrows=self.data.rows();self.refresh_flags(allrows)
        if self.active is None:return
        rows=subset(self.data.rows(),self.active);self.label.config(text='Tüm dönemler' if self.active=='all' else monthname(self.active));self.total.config(text=tl(total(rows)));self.meta.config(text=f'{len(rows)} işlem / iade · Net harcama')
        for r in sorted(rows,key=lambda x:x['ISLEM_TARIHI'],reverse=True):self.table.insert('','end',values=(r['ISLEM_TARIHI'],r['IS_YERI'],r['KATEGORI'],tl(r['TUTAR_TL'])))
        self.draw()
    def draw(self):
        self.chart.delete('all'); W=self.chart.winfo_width()
        if W<100:return
        if not self.active:self.chart.create_text(W/2,125,text='Önce bir ekstre ayı seç.',fill=MUTED,font=('Segoe UI',12));return
        cats=aggregate(subset(self.data.rows(),self.active),'KATEGORI'); cats=cats[:9]; maxv=max([abs(a) for _,a in cats]+[Decimal(1)])
        H=29; labelw=140; barw=max(30,W-labelw-105)
        for i,(name,val) in enumerate(cats):
            y=i*H+8;self.chart.create_text(2,y+8,text=name[:24],anchor='w',fill=TEXT,font=('Segoe UI',9))
            self.chart.create_rectangle(labelw,y, labelw+barw,y+15,fill='#eaf0f4',outline='')
            self.chart.create_rectangle(labelw,y,labelw+float(abs(val)/maxv)*barw,y+15,fill=ACC if val>=0 else '#b55e5a',outline='')
            self.chart.create_text(W-3,y+8,text=tl(val),anchor='e',fill=TEXT,font=('Segoe UI',9))
    def load(self):
        p=filedialog.askopenfilename(filetypes=[('Ekstre PDF veya CSV','*.pdf *.csv'),('CSV','*.csv'),('PDF','*.pdf')])
        if not p:return
        try:
            rows=valid_rows(parse_wings(p)) if p.lower().endswith('.pdf') else read_csv(p)
            periods=sorted({r['EKSTRE_TARIHI'] for r in rows})
            existing={r['EKSTRE_TARIHI'] for r in self.data.rows()}
            if existing.intersection(periods) and not messagebox.askyesno('Dönem güncellemesi','Bu dönem zaten var. Mevcut Wings dönem verisi yeni dosyayla değiştirilsin mi?'):return
            n=self.data.add(rows);self.active=periods[-1][:7];self.tabs.select(self.review_tab);self.say('Agent',f'{n} işlem eklendi; dönemler: '+', '.join(periods));self.refresh_months();self.refresh();self.log('Dosya içe aktarma',f'{n} işlem; {periods}')
        except Exception as e:messagebox.showerror('İçe aktarılamadı',str(e))
    def export(self):
        if not self.active:messagebox.showinfo('Ay seç','Önce ekstre dönemi seçin.');return
        p=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')],initialfile='finans_raporu.csv')
        if not p:return
        rows=subset(self.data.rows(),self.active)
        with open(p,'w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
        self.say('Agent',f'{len(rows)} kayıt CSV raporuna aktarıldı.')
    def log(self,query,result):
        with open(ROOT/'agent_log.jsonl','a',encoding='utf-8') as f:f.write(json.dumps({'time':datetime.now().isoformat(timespec='seconds'),'query':query,'result':result},ensure_ascii=False)+'\n')

if __name__=='__main__':
    r=tk.Tk();App(r);r.mainloop()
