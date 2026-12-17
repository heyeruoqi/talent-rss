from bs4 import BeautifulSoup
import json,re,sys,subprocess,datetime as dt,email.utils as eu
from urllib.parse import urljoin
from xml.etree import ElementTree as E
from pathlib import Path
src=[
('声学所','https://ioa.cas.cn/rcdw/rczp/','www.ioa.cas.cn'),
('科学史所','https://ihns.cas.cn/zprc/kyxlzp/','www.ihns.cas.cn'),
('山大','https://rsc.sxu.edu.cn/gkzp/index.htm','sxu.html'),
('太原人社','https://rsj.taiyuan.gov.cn/tzgg.html','tz.html'),
('太原政策','https://rsj.taiyuan.gov.cn/gsgg.html','policy.html')]
def load(url,file=None):
 data=Path(file).read_bytes() if file and '--sample' in sys.argv else subprocess.check_output(['curl','-fsSL','--max-time','10','--retry','0',url])
 return BeautifulSoup(data.decode('utf8'),'html.parser')
def topics(text):
 text=re.sub(r'水声(?:学)?(?:史|测量|信号处理)?|超声(?:学)?(?:史|测量|信号处理)?','',text)
 return [k for k in ['声学史','科学技术史','科技史','建筑声学','噪声控制','声学测量','声信号处理'] if k in text]
rows={}
for link,record in json.loads(Path('fallback.json').read_text(encoding='utf8')).items():
 if (dt.date.today()-dt.date.fromisoformat(record[0])).days<=365:
  rows[link]=tuple(record)
for n,(name,url,file) in enumerate(src):
 try:doc=load(url,file)
 except Exception as err:print(name,err);continue
 for li in doc.select('li,.box-s'):
  if li.find('ul'):continue
  a=li.select_one('a[href]')
  d=re.search(r'20\d\d[-/]\d\d[-/]\d\d',li.get_text())
  if not a or not d:continue
  link=urljoin(url,a['href'])
  if not link.replace('://www.', '://').startswith(url.rsplit('/',1)[0].replace('://www.', '://')+'/'+('' if n<3 else file.split('.')[0].replace('tz','tzgg').replace('policy','gsgg')+'/')):continue
  title=re.sub('^【教师招聘】','',a.get_text(strip=True))
  if re.search('机关部门|办公室|后勤|财务|保卫|司机|体育教师资格|企业职工|职业技能|名单|成绩公示',title):continue
  if not re.search(['招聘|博士后','招聘|博士后','博士|高层次人才','人才|毕业生|博士|安家|住房补贴|事业单位公开招聘','人才|毕业生|博士|安家|住房补贴'][n],title):continue
  date=d[0].replace('/','-')
  if any(v[:3]==(date,name,title) and key!=link for key,v in rows.items()):continue
  if (dt.date.today()-dt.date.fromisoformat(date)).days>365:continue
  summary=['声学方向机构，岗位要求见原文','科学技术史方向机构，岗位要求见原文','综合公告，专业待核','太原综合公告','太原就业政策'][n]
  hits=topics(title)
  if n<=2 and not hits:
   try:
    body=load(link)
    article=body.select_one('.TRS_Editor,.trs_editor_view,article,.article_con,#content,.article,.content')
    if article:hits=topics('。'.join(t for t in re.split('[。；]',article.get_text(strip=True)) if not re.search('特色研究方向|研究所简介|主要研究领域|研究方向包括',t)))
   except Exception as err:print('正文未取得',link,err)
  if n==0 and not hits:continue
  if hits:summary='提及'+'、'.join(hits)+'，请核对专业限制'
  elif n==1:summary='科学技术史机构招聘，具体方向待核'
  rows[link]=(date,name,title,summary,n==1 or bool(hits))
  print(date,name,title[:35],summary)
Path('public').mkdir(exist_ok=True)
for file,only in [('all',False),('major',True)]:
 root=E.Element('rss',version='2.0');c=E.SubElement(root,'channel')
 def put(p,t,v):E.SubElement(p,t).text=v
 put(c,'title','科学技术史与声学史'+(' · 专业线索' if only else ' · 山西人才'));put(c,'link',src[2][1]);put(c,'description','官网公告索引，含往期公告，不表示仍在报名')
 for link,(date,name,title,summary,related) in sorted(rows.items(),key=lambda x:x[1][0],reverse=True):
  if only and not related:continue
  item=E.SubElement(c,'item')
  put(item,'title','【'+name+'】'+re.sub('^(中国科学院自然科学史研究所|中国科学院声学研究所|山西大学|太原市)','',title))
  put(item,'description',date+' · '+summary);put(item,'link',link);put(item,'guid',link)
  put(item,'pubDate',eu.format_datetime(dt.datetime.fromisoformat(date+'T00:00:00+08:00')))
 if not c.findall('item'):raise RuntimeError('无可用条目，保留上次部署')

 base='https://heyeruoqi.github.io/talent-rss/'+file
 now=dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
 put(c,'language','zh-CN')
 put(c,'lastBuildDate',eu.format_datetime(now,usegmt=True))
 for i in c.findall('item'):
  pd=i.find('pubDate')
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
