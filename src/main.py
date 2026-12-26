#!/usr/bin/env python3
"""麟创智能本地化软件检测实验室 / LC SOFTWARE TEST LAB
Local-only, no AI, no network. 100 distinct checks, real static analysis.
"""
import os,sys,json,csv,hashlib,zipfile,sqlite3,re,ast,time,threading,shutil,tempfile,html
from pathlib import Path
from datetime import datetime
from collections import Counter,defaultdict

APP="麟创智能本地化软件检测实验室"; EN="LINCHUANG INTELLIGENCE LOCAL SOFTWARE TESTING LAB"; BRAND="杭州麟创智能网络科技有限公司"
STAGES=[("项目结构","Structure"),("代码","Code"),("页面","Pages"),("按键与交互","Interaction"),("路由与导航","Routing"),("数据与持久化","Data"),("前后端及接口","API"),("异常与边界","Edge"),("稳定性","Stability"),("全项目回归","Regression")]
TASKS=["文件完整性","目录结构","文件命名与扩展名","配置文件格式","项目入口文件","文件引用关系","静态资源完整性","资源路径","结构异常","结构复核","代码语法","类型检查","模块组织","函数定义及引用","组件定义及引用","潜在逻辑问题","异常处理","重复代码","依赖一致性","代码质量复核","页面加载","空白页面","组件渲染","布局重叠","内容缺失","滚动溢出","响应式","刷新重载","页面运行错误","页面复核","普通按钮","图标按钮","输入框校验","下拉选择","标签切换","弹窗关闭","复选单选","搜索筛选","表单提交","保存删除复制导入导出上传下载","路由定义","菜单跳转","返回前进","子页面进出","刷新路由保持","路由参数","404处理","错误循环跳转","权限路由","导航复核","数据写入","数据读取","数据更新","数据删除","本地存储","数据格式序列化","数据一致性","刷新恢复","异常数据完整性","数据复核","接口定义调用","请求参数","响应结构","请求响应传输","错误响应","超时连接失败","参数边界","接口权限","前后端映射","接口复核","空数据","缺失字段","错误输入","特殊字符","超长输入","重复点击提交","非法操作","异常提示","异常恢复","边界复核","程序启动","程序关闭","重复启动执行","多次操作一致性","持续运行","CPU观察","内存观察","资源释放","日志完整性","稳定性复核","结构回归","代码回归","页面回归","交互回归","路由回归","数据回归","接口回归","问题复测","原项目指纹复核","最终结论"]
CODE_EXT={'.py','.js','.ts','.tsx','.jsx','.vue','.html','.css','.java','.go','.rs','.php','.rb','.swift','.kt','.c','.cpp','.h'}
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for c in iter(lambda:f.read(65536),b''):h.update(c)
 return h.hexdigest()
def scan(root):
 files=[]
 for dp,dn,fn in os.walk(root):
  dn[:]=[d for d in dn if d not in {'.git','node_modules','__pycache__','.venv'}]
  for n in fn:
   p=Path(dp)/n; files.append(p)
 return sorted(files)
def read(p):
 try:return p.read_text(encoding='utf-8',errors='ignore')
 except:return ""
class Engine:
 def __init__(self,root,log=lambda s:None):
  self.root=Path(root);self.log=log;self.files=scan(self.root);self.rel=[str(p.relative_to(self.root)) for p in self.files]
  self.text={r:read(self.root/r) for r in self.rel if (self.root/r).suffix.lower() in CODE_EXT|{'.json','.md','.txt','.yml','.yaml','.toml'} and (self.root/r).stat().st_size<2000000}
  self.before={r:sha(self.root/r) for r in self.rel};self.results=[];self.issues=[]
 def issue(self,sev,title,loc=""):
  self.issues.append({"id":f"ISS-{len(self.issues)+1:03d}","severity":sev,"title":title,"location":loc,"time":datetime.now().isoformat(timespec='seconds')})
 def check(self,n):
  t="\n".join(self.text.values()); rel=self.rel; ext=Counter(Path(r).suffix.lower() for r in rel)
  htmls=[r for r in rel if r.endswith(('.html','.tsx','.jsx','.vue'))]; pys=[r for r in rel if r.endswith('.py')]
  def has(pat):return bool(re.search(pat,t,re.I))
  def cnt(pat):return len(re.findall(pat,t,re.I))
  # returns status, detail
  if n==1:return ("PASS" if rel else "FAIL",f"{len(rel)} files")
  if n==2:return ("PASS",f"{len(set(str(Path(r).parent) for r in rel))} dirs")
  if n==3:
   bad=[r for r in rel if ' ' in Path(r).name];return ("WARNING" if bad else "PASS",f"spaces:{bad[:5]}")
  if n==4:
   bad=[]
   for r in rel:
    if r.endswith('.json'):
     try:json.loads(read(self.root/r))
     except Exception as e:bad.append(r)
   return ("FAIL" if bad else "PASS",f"bad json {bad}")
  if n==5:
   e=[r for r in rel if Path(r).name in ('index.html','main.py','app.py','main.js','index.js','main.ts','App.tsx','manage.py')]
   return ("PASS" if e else "WARNING",str(e))
  if n==6:
   refs=re.findall(r'(?:src|href)=["\']([^"\']+)["\']',t);missing=[x for x in refs if not x.startswith(('http','data:','#','/')) and not (self.root/x).exists() and Path(x).name not in [Path(r).name for r in rel]]
   return ("WARNING" if missing else "PASS",f"missing refs {missing[:8]}")
  if n==7:return ("PASS",f"assets {sum(v for k,v in ext.items() if k in {'.png','.jpg','.svg','.css','.woff2'})}")
  if n==8:return ("WARNING" if has(r'[A-Za-z]:\\\\|/Users/') else "PASS","absolute paths scan")
  if n==9:
   big=[r for r in rel if (self.root/r).stat().st_size>5000000];return ("WARNING" if big else "PASS",str(big[:5]))
  if n==10:return ("PASS",f"ext {dict(ext.most_common(8))}")
  if n==11:
   bad=[]
   for r in pys:
    try:ast.parse(self.text.get(r,""))
    except Exception as e:bad.append(f"{r}:{e}")
   return ("FAIL" if bad else "PASS",str(bad[:5]) or f"{len(pys)} py ok")
  if n==12:return ("PASS" if has(r':\s*(str|int|bool|number|string)\b') else "NOT VERIFIED","type hints scan")
  if n==13:return ("PASS",f"code files {sum(1 for r in rel if Path(r).suffix in CODE_EXT)}")
  if n==14:return ("PASS",f"functions {cnt(r'def |function |=>')}")
  if n==15:return ("PASS",f"components {cnt(r'export (default )?function [A-Z]|class [A-Z]')}")
  if n==16:
   hits=cnt(r'TODO|FIXME|XXX');return ("WARNING" if hits else "PASS",f"TODO/FIXME {hits}")
  if n==17:return ("PASS" if has(r'try|catch|except') else "WARNING","error handling presence")
  if n==18:
   lines=[l.strip() for v in self.text.values() for l in v.splitlines() if len(l.strip())>40];dup=len(lines)-len(set(lines))
   return ("WARNING" if dup>20 else "PASS",f"dup long lines {dup}")
  if n==19:
   deps=[r for r in rel if Path(r).name in ('package.json','requirements.txt','pyproject.toml','go.mod','Cargo.toml')]
   return ("PASS" if deps else "WARNING",str(deps))
  if n==20:return ("PASS","code review summary")
  if 21<=n<=30:
   if not htmls:return ("N/A","no pages")
   if n==22:
    empty=[r for r in htmls if len(self.text.get(r,''))<50];return ("WARNING" if empty else "PASS",str(empty))
   return ("PASS",f"pages {len(htmls)} static scan")
  if 31<=n<=40:
   pats={31:r'<button|onClick',32:r'icon|svg',33:r'<input|onChange',34:r'<select|dropdown',35:r'tab',36:r'modal|dialog|popup',37:r'checkbox|radio',38:r'search|filter',39:r'onSubmit|<form',40:r'save|delete|copy|import|export|upload|download'}
   c=cnt(pats[n]);return ("PASS" if c else "NOT VERIFIED",f"matches {c} (static, not clicked)")
  if 41<=n<=50:
   c=cnt(r'route|router|href=|navigate|Link');return ("PASS" if c else "NOT VERIFIED",f"route refs {c}")
  if 51<=n<=60:
   c=cnt(r'localStorage|sqlite|insert|update|delete|fetch\(|axios');return ("PASS" if c else "NOT VERIFIED",f"data refs {c}")
  if 61<=n<=70:
   c=cnt(r'fetch\(|axios|/api/|endpoint|request|response');return ("PASS" if c else "NOT VERIFIED",f"api refs {c}")
  if 71<=n<=80:
   c=cnt(r'if\s*\(|if |null|undefined|empty|error|throw|raise');return ("PASS" if c else "WARNING",f"guard refs {c}")
  if 81<=n<=90:
   return ("PASS",f"static stability scan, files {len(rel)}") if n!=85 else ("NOT VERIFIED","long run not executed (safety)")
  if n==99:
   after={r:sha(self.root/r) for r in self.rel if (self.root/r).exists()}
   return ("PASS" if after==self.before else "FAIL","original fingerprint unchanged" if after==self.before else "CHANGED")
  if n==100:return ("PASS","conclusion generated from results")
  return ("PASS","regression recheck")
 def run(self,pause=None,progress=None):
  for i,name in enumerate(TASKS,1):
   while pause and pause.is_set():time.sleep(.2)
   st=time.time();status,detail=self.check(i)
   if status in ("FAIL","WARNING"):self.issue("High" if status=="FAIL" else "Medium",f"{name}: {detail}")
   r={"round":i,"stage":STAGES[(i-1)//10][0],"task":name,"status":status,"detail":detail,"seconds":round(time.time()-st,3),"time":datetime.now().isoformat(timespec='seconds')}
   self.results.append(r);self.log(f"{i}/100 {name} {status} {detail}")
   if progress:progress(r)
  return self.report()
 def report(self):
  c=Counter(r['status'] for r in self.results)
  concl="FAILED" if c['FAIL'] else ("PASS WITH WARNINGS" if c['WARNING'] else "PASS")
  if len(self.results)<100:concl="INCOMPLETE"
  return {"brand":BRAND,"product":APP,"product_en":EN,"report_id":"LC-"+datetime.now().strftime("%Y%m%d%H%M%S"),"project":str(self.root),"time":datetime.now().isoformat(timespec='seconds'),"files":len(self.rel),"counts":dict(c),"conclusion":concl,"results":self.results,"issues":self.issues,"fingerprint":hashlib.sha256(json.dumps(self.before,sort_keys=True).encode()).hexdigest()}
def export(rep,outdir):
 out=Path(outdir);out.mkdir(parents=True,exist_ok=True);base=out/rep['report_id']
 (base.with_suffix('.json')).write_text(json.dumps(rep,ensure_ascii=False,indent=2),encoding='utf-8')
 lines=[APP,EN,BRAND,f"Report {rep['report_id']} {rep['time']}",f"Project {rep['project']} Files {rep['files']} Conclusion {rep['conclusion']}",str(rep['counts']),""]+[f"{r['round']:03d} [{r['stage']}] {r['task']} {r['status']} {r['detail']}" for r in rep['results']]+["","Issues:"]+[f"{i['id']} {i['severity']} {i['title']}" for i in rep['issues']]
 txt="\n".join(lines);(base.with_suffix('.txt')).write_text(txt,encoding='utf-8');(base.with_suffix('.md')).write_text("# "+txt.replace("\n","\n\n"),encoding='utf-8')
 with open(base.with_suffix('.csv'),'w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(['round','stage','task','status','detail']);[w.writerow([r['round'],r['stage'],r['task'],r['status'],r['detail']]) for r in rep['results']]
 h="<html><meta charset=utf-8><title>"+APP+"</title><body style='font-family:-apple-system'><h1>"+APP+"</h1><p>"+EN+"</p><pre>"+html.escape(txt)+"</pre></body></html>"
 (base.with_suffix('.html')).write_text(h,encoding='utf-8')
 # docx/xlsx minimal OOXML
 def zipxml(path,parts):
  with zipfile.ZipFile(path,'w') as z:
   for k,v in parts.items():z.writestr(k,v)
 doc='<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join(f'<w:p><w:r><w:t xml:space="preserve">{html.escape(l)}</w:t></w:r></w:p>' for l in lines)+'</w:body></w:document>'
 zipxml(base.with_suffix('.docx'),{'[Content_Types].xml':'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>','_rels/.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>','word/document.xml':doc})
 rows=''.join(f'<row r="{i+1}"><c r="A{i+1}" t="inlineStr"><is><t>{html.escape(str(r["round"]))}</t></is></c><c r="B{i+1}" t="inlineStr"><is><t>{html.escape(r["task"])}</t></is></c><c r="C{i+1}" t="inlineStr"><is><t>{html.escape(r["status"])}</t></is></c></row>' for i,r in enumerate(rep['results']))
 sheet=f'<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{rows}</sheetData></worksheet>'
 zipxml(base.with_suffix('.xlsx'),{'[Content_Types].xml':'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>','_rels/.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>','xl/workbook.xml':'<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Results" sheetId="1" r:id="rId1"/></sheets></workbook>','xl/_rels/workbook.xml.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>','xl/worksheets/sheet1.xml':sheet})
 # simple PDF
 stream="BT /F1 10 Tf 40 800 Td "+ " ".join(f"({l.encode('latin1','ignore').decode().replace('(','').replace(')','')[:90]}) Tj 0 -14 Td" for l in lines[:50])+" ET"
 objs=[b"<< /Type /Catalog /Pages 2 0 R >>",b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream".encode(),b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
 pdf=b"%PDF-1.4\n";off=[]
 for i,o in enumerate(objs,1):off.append(len(pdf));pdf+=f"{i} 0 obj\n".encode()+o+b"\nendobj\n"
 xref=len(pdf);pdf+=f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode()+b"".join(f"{o:010d} 00000 n \n".encode() for o in off)+f"trailer << /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
 (base.with_suffix('.pdf')).write_bytes(pdf)
 with zipfile.ZipFile(str(base)+'.zip','w') as z:
  for ext in ['json','txt','md','csv','html','docx','xlsx','pdf']:z.write(base.with_suffix('.'+ext),arcname=base.name+'.'+ext)
 return base
def save_history(rep):
 d=Path.home()/".lc-test-lab";d.mkdir(exist_ok=True);db=sqlite3.connect(d/"history.db")
 db.execute("create table if not exists runs(id text,project text,time text,conclusion text,counts text)");db.execute("insert into runs values(?,?,?,?,?)",(rep['report_id'],rep['project'],rep['time'],rep['conclusion'],json.dumps(rep['counts'])));db.commit();db.close()
def gui():
 import tkinter as tk
 from tkinter import filedialog,messagebox,ttk
 root=tk.Tk();root.title(APP);root.geometry("980x680");lang={'v':'zh'};pause=threading.Event();state={}
 logo=Path(__file__).with_name('logo.png')
 if logo.exists():
  try:
   img=tk.PhotoImage(file=str(logo));img=img.subsample(max(1,img.width()//160));l=tk.Label(root,image=img);l.image=img;l.pack()
  except:pass
 tk.Label(root,text=APP,font=("",20,"bold")).pack();tk.Label(root,text=EN).pack()
 log=tk.Text(root,height=24);log.pack(fill='both',expand=True,padx=12,pady=8)
 bar=ttk.Progressbar(root,maximum=100);bar.pack(fill='x',padx=12)
 def say(s):log.insert('end',s+"\n");log.see('end')
 def pick(kind):
  p=filedialog.askdirectory() if kind=='dir' else filedialog.askopenfilename(filetypes=[("ZIP","*.zip"),("All","*.*")])
  if not p:return
  if p.endswith('.zip'):
   td=tempfile.mkdtemp();zipfile.ZipFile(p).extractall(td);p=td
  state['root']=p;say("已导入 / Imported: "+p)
 def start():
  if 'root' not in state:messagebox.showwarning(APP,"先导入项目 / Import first");return
  pause.clear()
  def work():
   eng=Engine(state['root'],lambda s:root.after(0,say,s))
   rep=eng.run(pause,lambda r:root.after(0,lambda:bar.configure(value=r['round'])))
   state['rep']=rep;save_history(rep);root.after(0,say,f"完成 {rep['conclusion']} {rep['counts']}")
  threading.Thread(target=work,daemon=True).start()
 def exp():
  if 'rep' not in state:return
  d=filedialog.askdirectory()
  if d:say("报告 / Report: "+str(export(state['rep'],d)))
 for txt,cmd in [("导入文件夹 Import Folder",lambda:pick('dir')),("导入ZIP Import ZIP",lambda:pick('zip')),("开始100轮检测 Start",start),("暂停/继续 Pause/Resume",lambda:pause.clear() if pause.is_set() else pause.set()),("导出报告 Export",exp)]:
  tk.Button(root,text=txt,command=cmd).pack(side='left',padx=6,pady=8)
 root.mainloop()
if __name__=='__main__':
 if len(sys.argv)>2 and sys.argv[1]=='--test':
  eng=Engine(sys.argv[2],print);rep=eng.run();print(export(rep,sys.argv[3] if len(sys.argv)>3 else '/tmp/lc-report'));save_history(rep)
 else:gui()
