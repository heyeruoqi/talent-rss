import concurrent.futures as cf,datetime as dt,io,json,re,subprocess
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from bs4 import BeautifulSoup
from html import escape
schools=json.loads(Path('schools.json').read_text(encoding='utf8'))
extra={0:['rsc.sxu.edu.cn/gkzp/index.htm'],1:['www.tyust.edu.cn/info/1092/14127.htm'],2:['rlzyglc.nuc.edu.cn/'],3:['renshi.tyut.edu.cn/rczp/rcyj.htm'],4:['news.sxau.edu.cn/','news.sxau.edu.cn/info/1058/56108.htm'],5:['www.sxmu.edu.cn/rsc/','www.sxmu.edu.cn/rsc/zpgg/gccrcyj.htm','www.sxmu.edu.cn/rsc/zpgg/byszp.htm'],7:['www.sxnu.edu.cn/tzgg.htm'],8:['www.tynu.edu.cn/index/tzgg.htm'],11:['rcgzb.czc.edu.cn/'],13:['rcb.xztu.edu.cn/'],14:['rsc.sxufe.edu.cn/index/tzgg.htm'],15:['news.sxtcm.edu.cn/tzgg.htm'],17:['www.tyu.edu.cn/index/tzgg.htm'],22:['xinxihr.jzci.edu.cn/']}
priority=[0,3,2,5,1,7,8,15,14,4,17]
order=priority+[i for i in range(len(schools)) if i not in priority]
def fetch(u):
 return subprocess.check_output(['curl','-fsSL','--proto','=https','--max-time','9','--max-filesize','8000000',u],stderr=subprocess.DEVNULL)
def doc(u):return BeautifulSoup(fetch(u).decode('utf8','ignore'),'html.parser')
def safe(url,home):
 host=urlsplit(url).hostname or ''
 return url.startswith('https://') and ('.'+host).endswith('.'+urlsplit(home).hostname.removeprefix('www.'))
def attachment(data):
 if data.startswith(b'%PDF'):
  from pypdf import PdfReader
  return '\n'.join(page.extract_text() or '' for page in list(PdfReader(io.BytesIO(data)).pages)[:25])
 if data.startswith(b'PK'):
  import openpyxl
  book=openpyxl.load_workbook(io.BytesIO(data),read_only=True,data_only=True)
  return '\n'.join(' '.join(str(x or '') for x in row) for sheet in book for row in sheet.iter_rows(max_row=600,max_col=30,values_only=True))
 if data.startswith(b'\xd0\xcf'):
  import xlrd
  return '\n'.join(' '.join(map(str,sh.row_values(j))) for sh in xlrd.open_workbook(file_contents=data).sheets() for j in range(min(600,sh.nrows)))
 return ''
def candidates(i):
 name,city,home=schools[i]; found={};ok=0
 if not home:return found,ok
 pages=[home]+['https://'+v for v in extra.get(i,[])]
 for u in pages:
  try:s=doc(u)
  except Exception:continue
  if len(s.get_text(strip=True))<120:continue
  ok+=1
  for a in s.select('a[href]'):
   t=(a.get('title') or a.get_text(strip=True)).strip()
   link=urljoin(u,a['href']).replace('http://','https://')
   if not safe(link,home):continue
   if re.fullmatch('人才招聘|招聘公告|高层次人才引进|通知公告|人才引进',t) and link not in pages and len(pages)<5:pages.append(link)
   if not 9<len(t)<100 or re.search('拟聘|公示|成绩|考核|面试|笔试|体育|体检|资格|名单|考试|辅导员|博士后|附属医院|第一医院|硕士|20[12][0-9]年博士研究生招生',t):continue
   if not re.search('招聘|人才引进|诚聘|招募',t) or not re.search('博士|高层次|科学技术史|人才引进',t):continue
   if re.search('20[12][0-9]年',t) and int(re.search('20[12][0-9]',t)[0])<dt.date.today().year:continue
   if 'info/' in link or re.search(r'/[a-f0-9]{16,}.htm',link):found[link]=(i,t)
  if u.endswith(('14127.htm','56108.htm')) and s.title:found[u]=(i,s.title.get_text(strip=True).split('-')[0])
 return found,ok
def detail(pair):
 u,(i,title)=pair;name,city,home=schools[i]
 try:s=doc(u)
 except Exception:return
 body=s.select_one('#vsb_content,.v_news_content,.TRS_Editor,article,.article_con,.article') or s
 text=' '.join(body.stripped_strings)
 dates=re.findall(r'(20\d\d)[./年月-](\d{1,2})[./月-](\d{1,2})',s.get_text(' ',strip=True))
 if not dates:return
 try:date=dt.date(*map(int,dates[0]))
 except ValueError:return
 if not 0<=(dt.date.today()-date).days<366:return
 files=[]
 for a in body.select('a[href]'):
  link=urljoin(u,a['href']).replace('http://','https://')
  if not safe(link,home) or not re.search('岗位|计划表|需求表|职位表',a.get_text(strip=True)):continue
  try:files.append(attachment(fetch(link)))
  except Exception:pass
  if len(files)>=3:break
 hits=[]
 for line in re.split('[。；\\n]',text+'\n'+'\n'.join(files)):
  line=re.sub(r'\s+','',line)
  if re.search('申请人|名单|研究方向包括|体育|专业介绍|水声',line):continue
  m=re.search('科学技术史|声学史|建筑声学|噪声控制|声学测量|声信号处理',line)
  if m:hits.append(line[max(0,m.start()-18):m.end()+30])
 if not hits and i not in priority:return
 if re.search('仅限医学|仅限临床|仅限体育',text) and not hits:return
 tag='专业线索' if hits else '综合招聘'
 info=('原文提及：'+hits[0] if hits else '未确认科学技术史专业，请核对岗位表。')
 details=[x.strip() for x in re.split('[。；]',text) if re.search('报名时间|报名截止|共招聘|招聘.*?名博士|报名日期',x) and len(x)<160]
 if details:info+=' '+details[0][:100]
 title=re.sub(r'^[\d.\-年月日 ]+(?='+name+')','',title).removeprefix(name)
 return u,(date.isoformat(),name,tag+'｜'+title,info,bool(hits))
def scan(rows):
 jobs={};status={}
 with cf.ThreadPoolExecutor(9) as pool:
  for i,(found,ok) in zip(order,pool.map(candidates,order)):
   jobs.update(found);status[i]=ok
  for result in pool.map(detail,[(k,v) for k,v in jobs.items() if k not in rows]):
   if not result:continue
   url,row=result
   if not row[-1] and any(x[1]==row[1] and '含理学' in x[2] for x in rows.values()):continue
   if not any(x[1:3]==row[1:3] for x in rows.values()):rows[url]=row
 print('Schools reached:',sum(bool(n) for n in status.values()),'Candidates:',len(jobs))
 return '<details><summary>山西本科高校名录与核查入口（36 所）</summary><p>按教育部名单标注学校所在地，实际校区以公告为准。网页可访问不代表全部岗位表可读。</p>'+''.join('<p>'+escape(schools[i][1])+' · '+('<a href="'+schools[i][2]+'">'+schools[i][0]+'</a>' if schools[i][2] else schools[i][0])+(' · 已读取网页' if status[i] else ' · 暂未读取')+'</p>' for i in order)+'</details>'
base='https://rst.shanxi.gov.cn/ztzl/zpxx/szsydwzpgg/'
def provincial(count):
 def listing(i):
  try:s=doc(base+('index_%d.shtml'%i if i else ''))
  except Exception:return {}
  out={}
  for a in s.select('a[href*="/t20"]'):
   t=re.sub(r'\s+','',a.get_text(strip=True))
   if '博士' not in t or '招聘' not in t or re.search('补充公告|公示|成绩|医院|名单|考试|面试|取消|体检|笔试',t):continue
   for j,(name,_,_) in enumerate(schools):
    if t.startswith(name):
     out[urljoin(base,a['href'])]=(j,t);break
  return out
 def parse(pair):
  u,(i,t)=pair
  try:s=doc(u)
  except Exception:return
  body=s.get_text(strip=True)
  for a in s.select('a[href]'):
   v=urljoin(u,a['href'])
   if not v.startswith(base) or not re.search('岗位|需求表|计划表',a.get_text()):continue
   try:body+='\n'+attachment(fetch(v))
   except Exception:continue
  body=re.sub('[ \t\r]','',body)
  m=re.search('科学技术史|科技史|声学史|建筑声学|噪声控制|声学测量|声信号处理|(?<![0-9])0712(?:00)?(?![0-9])',body)
  print(schools[i][0],u,len(body),body[m.start()-30:m.end()+40] if m else '-',flush=True)
  broad=re.search('(?:、|，| )理学[、，（(]|专业不限|不限专业',body)
  if (m and not m[0].isdigit()) or broad:
   day=dt.datetime.strptime(re.search('/t(20[0-9]{6})_',u)[1],'%Y%m%d').date().isoformat()
   specific=m and not m[0].isdigit()
   spot=m if specific else broad
   when=re.search('报名时间.{0,55}',body)
   info=('专业线索：' if specific else '门类线索，未确认具体方向：')+body[max(0,spot.start()-16):spot.end()+32]
   if when:info+='。'+when[0]
   return u,(day,schools[i][0],t.removeprefix(schools[i][0]),info,bool(specific))
 with cf.ThreadPoolExecutor(4) as pool:
  pairs={}
  for batch in pool.map(listing,range(count)):pairs.update(batch)
  return dict(x for x in pool.map(parse,pairs.items()) if x)
def rank(pair):
 u,(d,n,t,s,rel)=pair
 urgent='12月18日' in s and dt.date.today()<=dt.date(2026,12,18)
 near=n in [schools[j][0] for j in priority]+['太原工业学院','山西工程科技职业大学','晋中学院','山西传媒学院']
 return (0 if urgent else 6 if '已截止' in t else 1 if rel else 2 if n=='山西医科大学' else 3 if near and '含理学' in t else 4 if near else 5,-dt.date.fromisoformat(d).toordinal())

