import time
from schools import rank

def choose(rows,projects,read,write,clock=time.time):
    issue=int(clock()//1200)
    state=read('rotation')
    last=state.get('history',{})
    eligible={u:v for u,v in rows.items() if '已截止' not in v[2] and '综合招聘｜' not in v[2]}
    if not eligible:eligible={u:v for u,v in rows.items() if '已截止' not in v[2]}
    if state.get('issue')==issue and all(u in eligible for u in state['group']):
        return issue,state['group']
    # First issue avoids the three headlines that were pinned by the old client.
    def score(u):
        d,n,t,s,r=eligible[u]
        return (last.get(u,0),n=='忻州师范学院' or '海德堡' in t,u not in projects,rank((u,eligible[u])),u)
    group=sorted(eligible,key=score)[:3]
    write('rotation',dict(issue=issue,group=group,history={u:issue if u in group else last.get(u,0) for u in eligible}))
    return issue,group
