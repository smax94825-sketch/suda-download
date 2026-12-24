import os,time,json,re,msvcrt,yaml
from pathlib import Path
from urllib.parse import urlsplit
from contextlib import contextmanager
from playwright.sync_api import sync_playwright,Error
root=Path(__file__).resolve().parents[1]
cfg=yaml.safe_load((root/'config.yaml').read_text('utf8'))
private=Path(os.environ['LOCALAPPDATA'])/'AcademicHarness'/'Suda'
state=private/'status.json'
def save(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    tmp.replace(path)
def read(path):
    return json.loads(path.read_text('utf8')) if path.exists() else {}
def emit(**data):
    print(json.dumps(data,ensure_ascii=False),flush=True)
@contextmanager
def lock():
    private.mkdir(parents=True,exist_ok=True)
    with (private/'session.lock').open('a+b') as f:
        try: msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError: raise RuntimeError('profile_busy')
        yield
@contextmanager
def browser(directory=None,hidden=False):
    with sync_playwright() as pw:
        c=pw.chromium.launch_persistent_context(str(directory or private/'profile'),channel=cfg['channel'],headless=hidden,args=["--no-proxy-server"] if cfg.get("direct") else [],accept_downloads=True)
        try: yield c
        finally: c.close()
def visit(p,url):
    p.goto(url,wait_until='domcontentloaded',timeout=45000)
    p.wait_for_timeout(2200)
    return p
def trusted(url):
    u=urlsplit(url)
    h=u.hostname or ''
    return u.scheme=='https' and (h=='cnki.net' or h.endswith(('.cnki.net','.wvpn.suda.edu.cn')) or h=='wvpn.suda.edu.cn') and not u.username
def inspect(p):
    if urlsplit(p.url).hostname=='auth.suda.edu.cn' and p.locator('input[type=password]:visible').count(): return False,False,'expired'
    if not trusted(p.url): return False,False,'unknown'
    host=urlsplit(p.url).hostname
    school=host=='wvpn.suda.edu.cn'
    body=p.locator('body').inner_text(timeout=1500)[:3000]
    if re.search('会话已过期|登录已失效|请重新登录',body) or p.locator('input[type=password]:visible').count():
        return False,False,'expired'
    if re.search('IP被限制访问|访问过于频繁',body): return False,False,'blocked'
    a=school and (bool(re.search(cfg['school_marker'],body)) or
        ('#/home/work-bench' in p.url and '工作台' in body and '图书资源' in body))
    if a or 'work-bench' in p.url: return a,False,'unknown'
    header=p.locator('header:visible,.header:visible,.top:visible,[class*=org]:visible,[class*=login]:visible,#header:visible').all_inner_texts()
    b=bool(re.search('知网|CNKI',p.title()+body,re.I) and re.search(cfg['institution'],' '.join(header)))
    b=b or ('中国知网' in p.title()+body and bool(re.search(r'苏州大学图书馆\s*个人登录',body[:450])))
    challenge=p.get_by_text(re.compile(r'^(安全验证|拖动下方拼图完成验证)$')).filter(visible=True).count()
    return a,b,'challenge' if challenge else 'unknown'
def check(c,interactive=True,initial=False):
    s=read(state)
    old=set(c.pages)
    portal=visit(c.new_page(),cfg['vpn'])
    opened=False
    deadline=time.time()+cfg['wait_minutes']*60
    last=None
    while c.pages and any(not p.is_closed() for p in c.pages):
        a=False
        db=None
        reason='unknown'
        for p in c.pages:
            if p in old: continue
            try: x,y,r=inspect(p)
            except Error: continue
            a |= x
            if y and opened and p!=portal: db=p
            if r!='unknown' and reason!='blocked': reason=r
        if a and not db and not opened:
            portal.get_by_text('图书资源',exact=True).first.click(timeout=6000)
            portal.get_by_text('中国知网',exact=True).first.click(timeout=6000)
            portal.wait_for_timeout(15000)  # allow delayed CNKI challenges to appear
            deadline=time.time()+cfg['wait_minutes']*60
            opened=True
            continue
        if a and db and reason=='unknown': reason='verified'
        if last!=(a,bool(db),reason):
            last=a,bool(db),reason
            s.update(checked=time.time(),school=a,institution=bool(db),status=reason)
            if a: s['school_verified']=s['checked']
            if db: s['institution_seen']=s['checked']
            if reason in ('verified','expired'): s[reason]=s['checked']
            save(state,s)
            emit(**s)
        if reason=='verified': return db
        if not interactive and time.time()<deadline-cfg['wait_minutes']*60+20:
            c.pages[0].wait_for_timeout(1500)
            continue
        if not interactive or time.time()>deadline or reason=='blocked': break
        c.pages[0].wait_for_timeout(4000)
    raise RuntimeError('manual_check_needed')
