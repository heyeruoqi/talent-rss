"""Public call and commissioning leads. Never infer open status from publication."""
import datetime as dt,re,concurrent.futures as cf,json
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from schools import doc
TODAY=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()
SOURCES=[
 ('武汉音乐学院','https://www.whcm.edu.cn/'),
 ('武汉音乐学院','https://www.whcm.edu.cn/tzgg1/tzgg.htm'),
 ('中国非物质文化遗产网','https://www.ihchina.cn/news_2'),
 ('中国文物保护技术协会','https://www.cactch.org.cn/news.html?id=9'),
 ('全国哲学社会科学工作办公室','https://www.nopss.gov.cn/GB/219469/index.html'),
 ('文化和旅游部科技教育司','https://zwgk.mct.gov.cn/zfxxgkml/kjjy/'),
 ('四川音乐学院西南音乐研究中心','https://www.sccm.edu.cn/ky_xnyyyjzx/'),
 ('忻州师范学院科研部','https://keyan.xztu.edu.cn/xmsb.htm'),
 ('山西省科学技术厅','https://kjt.shanxi.gov.cn/xxgk/zfxxgkml/azt_11688/tzgg_11716/'),
 ('山西能源学院科技产业部','https://www.sxie.edu.cn/kyxb/xmgl/xmsb.htm'),
 ('忻州师范学院科研部','https://keyan.xztu.edu.cn/'),
 ('山西大学社会科学处','https://skc.sxu.edu.cn/tzgg/index.htm'),
 ('山西大学社会科学处','https://skc.sxu.edu.cn/tzgg/xmsb/index.htm'),
 ('山西省文化和旅游厅','https://wlt.shanxi.gov.cn/xwzx/tzgg/'),
 ('山西省文物局','https://wwj.shanxi.gov.cn/zwgk/tzgg_31117/'),
 ('山西省文物局','https://wwj.shanxi.gov.cn/zwgk/tzgg_31117/zbgg_31119/'),
 ('山西大学校务公开平台','https://infogk2.sxu.edu.cn/xxgklm/cwzc/zbcg/dzwzfwlxmcgxx/index.htm'),
 ('山西省招标投标公共服务平台','https://www.sxbid.com.cn/'),
 ('金蝉电子招投标综合交易平台','https://www.jcebid.com/announcement/page'),
 ('金蝉电子招投标综合交易平台','https://www.jcebid.com/announcement/page?from=FZB')]
ART=r'传统音乐|古戏台|传统戏台|古戏楼|古剧场|古代剧场|戏台声学|剧场声学|传统乐器|古代乐器|民族乐器|民族器乐|民乐器|古琴|编钟|古筝|琵琶|笙箫|唢呐|乐器声学|乐器音色|乐器测量|音乐考古|乐律学'
CULTURE=ART+r'|艺术学重大|文物保护|音乐文化|文化研究|文化传播|传统文化|文化自信|中国自信|中华文化|三晋文化|黄河文化|非物质文化遗产|非遗|文化遗产|晋剧|戏曲|文化传承|文明探源|文化主体性|中华文明|古建声学|古建筑|声音景观|声景|文化数字化|艺术科学规划|哲学社会科学规划|冷门绝学|艺术学年度|社科联.*课题'
def classify(t):
 if re.search('报告题目|申报策略|申报培训|专题讲座|报告人|结果公告|拟立项|中标|成交公告|获奖|结项|验收|拟入选|名单公示|流标|废标|终止公告',t):return
 if re.search(ART,t) and re.search('委托|招标|征集|合作|采购|需求|谈判|磋商|询比|比选|揭榜|横向',t):return '合作线索'
 if re.search(CULTURE,t) and re.search('课题|征集|项目申报|申报|研究专项|项目招标|揭榜',t):return '课题'
def one(pair):
 name,url=pair;found={}
 try:s=doc(url)
 except Exception as e:print('栏目读取失败',url,type(e).__name__);return found
 for a in s.select('a[href]'):
  t=(a.get('title') or a.get_text(' ',strip=True)).strip()
  kind=classify(t)
  if not kind and re.search('申报|征集|招标',t) and re.search('社科|科研项目|横向|技术需求|合作需求|文化|科技战略|人文|文旅|揭榜',t):kind='待筛'
  if not kind:continue
  u=urljoin(url,a['href'])
  if urlsplit(u).netloc!=urlsplit(url).netloc or not u.startswith('https://'):continue
  block=a.find_parent('li') or a.parent
  dates=re.findall(r'(20\d\d)[./年-](\d{1,2})[./月-](\d{1,2})',block.get_text(' ')+u)
  if not dates:
   flipped=re.search(r'(\d{1,2})\s+(20\d\d)-(\d{2})',block.get_text(' '))
   if flipped:dates=[(flipped[2],flipped[3],flipped[1])]
  if not dates:
   md=re.search(r'(?<![0-9])([01][0-9])-([0-3][0-9])(?![0-9])',block.get_text(' '))
   yr=re.search('20[0-9]{2}',t)
   if not md or not yr:continue
   dates=[(yr[0],md[1],md[2])]
  try:d=dt.date(*map(int,dates[0]))
  except ValueError:continue
  if not 0<=(TODAY-d).days<=100:continue
  try:
   page=doc(u)
   paragraphs=[' '.join(x.stripped_strings) for x in page.select('p,td')]
  except Exception:paragraphs=[]
  if kind=='待筛':
   focus=[x for x in paragraphs if re.search(CULTURE,x) and not re.search('指导思想|深入贯彻|新时代中国特色社会主义思想',x)]
   if not focus:continue
   kind='合作线索' if re.search(ART,''.join(focus)) and re.search('委托|招标|采购|合作|需求',t) else '课题'
  relevant=[x[:100] for x in paragraphs if 8<len(x)<450 and re.search('截止|申报时间|受理时间|申报条件|申报对象|申请人须|报名时间|项目需求|采购内容|采购人：|提交时间|投标人资格|报送时间|日前|日前报|前提交',x)]
  if not relevant:relevant=[x[:100] for x in paragraphs if re.search(CULTURE,x) and len(x)>28]
  summary=' '.join(dict.fromkeys(relevant))[:200] or ('请查原文的单位资质及投标时间；未确认个人可参与。' if kind=='合作线索' else '请核对申报指南、依托单位和截止时间。')
  text=' '.join(paragraphs)
  if re.search('在校研究生不得|在读研究生不得|不接受在读|在读博士不得|仅限在职',text):summary='主持资格有限制，优先了解团队参与。'+summary
  elif re.search('在读博士研究生可|在读博士生可|欢迎在读博士|在读研究生可以',text):summary='在读可关注，核对导师及单位条件。'+summary
  found[u]=(d.isoformat(),name,kind+'｜'+t.replace('社科处：','')[:85],summary,True)
 print(name,len(found))
 return found
def collect():
 data=json.loads(Path('leads.json').read_text(encoding='utf8'))
 with cf.ThreadPoolExecutor(6) as pool:
  for group in pool.map(one,SOURCES):
   for u,r in group.items():data.setdefault(u,r)
 return {k:tuple(v) for k,v in data.items() if 0<=(TODAY-dt.date.fromisoformat(v[0])).days<=365}
if __name__=='__main__':
 for u,x in collect().items():print(u,x[:3])

def visible(u,v):
 d,n,t,s,r=v
 if re.search('名单公布|立项名单|中标结果|拟立项|获奖名单|评审结果|立项结果',t):return False
 if '古戏台全空间数字化采集' in t or '已截止' in t or '20261211_656340940' in u or '1099/30206.htm' in u:return False
 if '11380081' in u:return TODAY<=dt.date(2026,12,30)
 if 'isgma-2027' in u:return TODAY<=dt.date(2026,12,20)
 if (TODAY-dt.date.fromisoformat(d)).days>45:return False
 deadline=re.search(r'(?:截止(?:日期|时间|期)?(?:为|至)?|申报至)[：:\s]*(20\d\d)年(\d{1,2})月(\d{1,2})日',s)
 if deadline:
  try:return TODAY<=dt.date(*map(int,deadline.groups()))
  except ValueError:pass
 return True

