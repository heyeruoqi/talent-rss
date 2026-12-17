from bs4 import BeautifulSoup
import json,re,sys,subprocess,datetime as dt,email.utils as eu
from urllib.parse import urljoin
from xml.etree import ElementTree as E
from pathlib import Path
src=[
('中国科学院声学研究所','https://ioa.cas.cn/rcdw/rczp/','www.ioa.cas.cn'),
('中国科学院自然科学史研究所','https://ihns.cas.cn/zprc/kyxlzp/','www.ihns.cas.cn'),
('山西大学','https://rsc.sxu.edu.cn/gkzp/index.htm','sxu.html'),
('太原市人力资源和社会保障局','https://rsj.taiyuan.gov.cn/tzgg.html','tz.html'),
('太原市人力资源和社会保障局','https://rsj.taiyuan.gov.cn/gsgg.html','policy.html')]
def load(url,file=None):
 data=Path(file).read_bytes() if file and '--sample' in sys.argv else subprocess.check_output(['curl','-fsSL','--max-time','10','--retry','0',url])
 return BeautifulSoup(data.decode('utf8'),'html.parser')
def topics(text):
 text=re.sub(r'水声(?:学)?(?:史|测量|信号处理)?|超声(?:学)?(?:史|测量|信号处理)?','',text)
 return [k for k in ['声学史','科学技术史','科技史','建筑声学','噪声控制','声学测量','声信号处理'] if k in text]
from html import escape
rows={}
for link,record in json.loads(Path('fallback.json').read_text(encoding='utf8')).items():
 if '含理学门类' in record[2] and dt.date.today()>dt.date(2026,12,18 if '12月18日' in record[3] else 31):continue
 if (dt.date.today()-dt.date.fromisoformat(record[0])).days<=365:rows[link]=tuple(record)
from opportunities import collect,TODAY,visible
from schools import scan,provincial,rank
import os
cache=Path('state');cache.mkdir(exist_ok=True)
def read(k):
 try:return json.loads((cache/k).read_text(encoding='utf8'))
 except (ValueError,OSError):return {}
def write(k,v):(cache/k).write_text(json.dumps(v,ensure_ascii=False),encoding='utf8')
rows.update({u:tuple(v) for u,v in read('jobs').items() if (TODAY-dt.date.fromisoformat(v[0])).days<=90})
if os.getenv('FULL','yes')=='yes' or not (cache/'directory').exists():
 for name,url,file in src:
  try:doc=load(url,file)
  except Exception as err:print(name,err);continue
  for li in doc.select('li,.box-s'):
   if li.find('ul'):continue
   a=li.select_one('a[href]')
   d=re.search(r'20\d\d[-/]\d\d[-/]\d\d',li.get_text())
   if not a or not d:continue
   link=urljoin(url,a['href']).replace('https://www.','https://')
   if link in rows or not link.startswith(url.rsplit('/',1)[0]+'/'):continue
   title=a.get_text(strip=True)
   if re.search('体育|公示|拟聘|成绩|笔试|面试|资格|名单|考察|办公室|管理岗位|机关部门|体检|水声|水下|舰船',title):continue
   if not topics(title) and not re.search('博士|人才引进|科研人员招聘|研究所.{0,8}招聘启事|教师招聘',title):continue
   date=d[0].replace('/','-')
   if (dt.date.today()-dt.date.fromisoformat(date)).days>365:continue
   try:body=load(link)
   except Exception as err:print(err);continue
   article=body.select_one('.TRS_Editor,.trs_editor_view,article,.article_con,#content,.article,.content')
   if not article:continue
   lines=[]
   for el in article.select('p,tr,li'):
    t=' '.join(el.stripped_strings)
    if len(t)<10 or re.search('研究所简介|研究方向包括|特色研究方向|主要研究领域|体育|水声|水下|超声|舰船|学院简介|联系人',t):continue
    if topics(t) and re.search('专业|学位|招聘|研究方向|岗位|博士|硕士|要求|从事|招收|人才引进',t):lines.append(t[:135])
   related=bool(lines)
   if not related:continue
   rows[link]=(date,name,title,'。'.join(dict.fromkeys(lines))[:220],related)
 
 for u,v in provincial(3).items():rows.setdefault(u,v)
 directory=scan(rows)

 write('jobs',{u:v for u,v in rows.items() if u not in json.loads(Path('fallback.json').read_text(encoding='utf8'))})
 write('directory',directory)
else:directory=read('directory')
projects={u:tuple(v) for u,v in read('projects').items() if (TODAY-dt.date.fromisoformat(v[0])).days<=100}
projects.update(collect())
projects={u:v for u,v in projects.items() if visible(u,v) and not re.search('报告题目|申报策略|专题讲座|申报培训',v[2])}
write('projects',projects)
rows.update(projects)
def sortkey(kv):
 u,(d,n,t,s,r)=kv
 return ('已截止' in t,0 if u in projects else 1,-int(d.replace('-','')),0 if u in projects else 1,rank(kv))
def note(u,v):
 d,n,t,s,r=v
 if u in projects or '已截止' in t:return s
 grad=os.getenv('GRAD_MONTH','')
 if grad and grad[:4]+'届' in s+t:return '毕业年度匹配，核对双证月份。'+s
 if grad and d[:4]<grad[:4]:return '往届公告，先核实取得双证时限。'+s
 if grad and d[:7]<=grad:return '核实是否接收应届博士及双证期限。'+s
 return s
Path('public').mkdir(exist_ok=True)
from rotation import choose
issue,group=choose(rows,projects,read,write)
for file,only in [('all',False),('full',False),('major',True),('projects',False)]:
 root=E.Element('rss',version='2.0');c=E.SubElement(root,'channel')
 def put(p,t,v):E.SubElement(p,t).text=v
 put(c,'title','科学技术史与声学 · 专业公告' if only else ('文化课题与产学研' if file=='projects' else '山西博士招聘与文化课题'));put(c,'link','https://heyeruoqi.github.io/talent-rss/');put(c,'description','官网公告索引，含往期公告，不表示仍在报名')
 for link,(date,name,title,summary,related) in sorted(rows.items(),key=sortkey):
  if file=='all' and link not in group:continue
  if file=='projects' and link not in projects:continue
  if only and (not related or link in projects):continue
  summary=note(link,rows[link])
  item=E.SubElement(c,'item')
  put(item,'title','【'+name+'】'+title.removeprefix(name))
  put(item,'description',date+' · '+summary)
  put(item,'link',link)
  guid=link+'#institution'
  if file=='all':
   guid=link+'#brief-'+str(issue)
   item.find('description').text=summary+'（原公告 '+date+'）'
  put(item,'guid',guid)
  put(item,'pubDate',eu.format_datetime(dt.datetime.fromisoformat(date+'T00:00:00+08:00')))
 if not rows:raise RuntimeError('无可用条目，保留上次部署')

 base='https://heyeruoqi.github.io/talent-rss/'+file
 now=dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
 if file=='all':
  c.find('title').text='眼镜三条简报'
  c.find('description').text='每期轮换三条，发布时间为简报时间，原公告日期见摘要。'
  items=c.findall('item')
  for i in items:c.remove(i)
  for i in sorted(items,key=lambda x:group.index(x.findtext('link'))):c.append(i)
 put(c,'language','zh-CN');put(c,'ttl','20')
 put(c,'lastBuildDate',eu.format_datetime(now,usegmt=True))
 for i in c.findall('item'):
  pd=i.find('pubDate')
  if file=='all':
   pd.text=eu.format_datetime(dt.datetime.fromtimestamp(issue*1200-group.index(i.findtext('link')),dt.timezone.utc),usegmt=True)
   continue
  pd.text=eu.format_datetime(eu.parsedate_to_datetime(pd.text).astimezone(dt.timezone.utc),usegmt=True)
 def save(node,suffix):
  E.indent(node)
  Path('public/'+file+suffix).write_text('<?xml version="1.0" encoding="UTF-8"?>\n'+E.tostring(node,encoding='unicode')+'\n',encoding='utf-8')
 save(root,'.xml')
 save(root,'.rss')
 atom=E.Element('feed',xmlns='http://www.w3.org/2005/Atom')
 put(atom,'title',c.findtext('title'))
 put(atom,'id',base+'.atom')
 put(atom,'updated',now.isoformat())
 put(E.SubElement(atom,'author'),'name','人才公告索引')
 E.SubElement(atom,'link',href=base+'.atom',rel='self',type='application/atom+xml')
 for i in c.findall('item'):
  entry=E.SubElement(atom,'entry')
  put(entry,'title',i.findtext('title'))
  put(entry,'id',i.findtext('guid'))
  E.SubElement(entry,'link',href=i.findtext('link'),rel='alternate')
  put(entry,'updated',eu.parsedate_to_datetime(i.findtext('pubDate')).isoformat())
  put(entry,'summary',i.findtext('description'))
 save(atom,'.atom')
cards=[]
for url,(date,name,title,summary,_) in sorted(rows.items(),key=sortkey):
 cards.append(f'<article data-group="{"projects" if url in projects else "jobs"}"><small>{escape(name)}　·　{date}</small><h2>{escape(title)}</h2><p>{escape(note(url,rows[url]))}</p><a href="{escape(url,quote=True)}">阅读官网原文 ↗</a></article>')
Path('public/index.html').write_text("""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>山西博士招聘与文化课题</title><style>body{margin:0 auto;padding:36px 20px;max-width:640px;background:#f5f4ec;color:#183633;font:16px/1.8 system-ui}h1{font: bold 28px serif}h2{font-size:20px;line-height:1.5}small{color:#586861}article{background:white;border-radius:18px;padding:22px;margin:20px 0}a{display:inline-block;padding:9px 16px;background:#15584d;color:white;border-radius:24px;text-decoration:none}p{overflow-wrap:anywhere}button{border:0;border-radius:10px;padding:10px;margin:3px 0;color:#15584d;background:#e2ece4}button.on{background:#15584d;color:white}article button{margin-left:12px}</style><main><small>研究与招聘　/　专业简报</small><h1>山西博士招聘与文化课题</h1><nav><button data-tab="all">全部</button> <button data-tab="projects">课题与合作</button> <button data-tab="jobs">招聘</button> <button id="unread">只看未读</button></nav><p id="count"></p><small>更新于北京时间 """+now.astimezone(dt.timezone(dt.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')+'</small>'+''.join(cards)+directory+"""<small>综合招聘不保证专业对口。报名时间与专业要求以原公告为准。</small></main><script>
let tab='all',fresh=false,articles=[...document.querySelectorAll('article')];
function show(){
 let n=0;for(let e of articles){e.hidden=(tab!='all'&&tab!=e.dataset.group)||(fresh&&e.seen);if(!e.hidden)n++}
 document.querySelector('#count').textContent=n?'共 '+n+' 条 · 阅读状态保存在本机浏览器':'暂无符合条件的消息';
 document.querySelectorAll('[data-tab]').forEach(b=>b.classList.toggle('on',b.dataset.tab==tab))
}
for(let e of articles){let a=e.querySelector('a'),b=document.createElement('button'),k='read:'+a.href;
 function mark(v){e.seen=v;b.textContent=v?'撤销已读':'标为已读';try{localStorage.setItem(k,v?'1':'0')}catch{}show()}
 e.append(b);let seen=false;try{seen=localStorage.getItem(k)=='1'}catch{}mark(seen);
 b.onclick=()=>mark(!e.seen);a.onclick=()=>mark(true)}
 document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{tab=b.dataset.tab;show()});
 document.querySelector('#unread').onclick=function(){this.classList.toggle('on',fresh=!fresh);show()};show()
</script></html>""",encoding='utf8')



