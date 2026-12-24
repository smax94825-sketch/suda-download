from browser.session import trusted,visit,inspect
from urllib.parse import urljoin,urlsplit,urlencode,parse_qsl
import re
def clean(url):
    if not trusted(url): return ''
    u=urlsplit(url)
    if not (u.hostname or '').endswith('.cnki.net') or not re.fullmatch(r'/[a-zA-Z0-9_./-]+',u.path): return ''
    args={k:v for k,v in parse_qsl(u.query) if k.lower() in ('dbname','dbcode','filename','uniplatform','vplatform') and re.fullmatch(r'[a-zA-Z0-9_.-]+',v)}
    return u._replace(query=urlencode(args),fragment='').geturl()
def guard(p):
    if not trusted(p.url) or inspect(p)[2]!='unknown': raise RuntimeError('access_interrupted')
def search(p,q,n):
    guard(p)
    box=p.locator('#txt_SearchText:visible,#txt_search:visible,input.search-input:visible').first
    box.fill(q,timeout=6000)
    from playwright.sync_api import TimeoutError as PWTimeout
    try:
        with p.context.expect_page(timeout=6500) as new:
            box.press('Enter')
        target=new.value
    except PWTimeout:
        target=p
    return rows(target,n)
def rows(p,n):
    links=p.locator('td.name a.fz14,td.name a[href*=detail],a.fz14')
    links.first.wait_for(timeout=15000)
    guard(p)
    return [urljoin(p.url,l.get_attribute('href') or '') for l in links.all()[:n]]
def detail(p,url,loaded=False):
    if not trusted(url): raise RuntimeError('invalid_source')
    if not loaded: visit(p,url)
    guard(p)
    def field(css):
        return ' '.join(' '.join(p.locator(css).all_inner_texts()).split())
    title=field('.wx-tit h1,h1')
    if not title or not p.locator('.wx-tit,#ChDivSummary,.doc-top').count(): raise RuntimeError('detail_unrecognized')
    source=field('.top-tip,.doc-top .top-tip,.source')
    doi=re.search(r'10\.\d{4,9}/[-._;()/:A-Za-z0-9]+',field('.brief,.doc-bottom,.doi'),re.I)
    year=re.search(r'(19|20)\d{2}',source)
    return dict(title=title,authors=field('#authorpart,.wx-tit .author:first-of-type'),abstract=field('#ChDivSummary,.abstract-text'),keywords=field('.keywords'),journal=field('.top-tip a:first-child') or source,year=year[0] if year else '',doi=doi[0] if doi else '',url=clean(p.url) or clean(url),classification=dict.fromkeys(['CSSCI','北大核心','SSCI'],'待核验'))
def download(p,path):
    guard(p)
    with p.expect_download(timeout=30000) as event:
        p.locator('#pdfDown:visible,a:visible').filter(has_text=re.compile('PDF下载|下载PDF',re.I)).first.click(timeout=5000)
    event.value.save_as(path)
