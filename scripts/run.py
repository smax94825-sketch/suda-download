from browser.session import *
import argparse,sys
from adapters import cnki
import retrieval.archive as lib
from playwright.sync_api import TimeoutError as PWTimeout

def normalize(s):
    return ''.join(s.split()).casefold()

def ready(page):
    until=time.monotonic()+1200
    reported=False
    while True:
        status=inspect(page)[2]
        if status=='unknown':
            cnki.guard(page)
            return
        if status=='blocked' or time.monotonic()>until:
            raise RuntimeError('access_stopped')
        if not reported:
            emit(status=status)
            reported=True
        page.wait_for_timeout(3000)

def run(args):
    if not args.query.strip() or '://' in args.query:
        raise RuntimeError('use_title_or_keywords')
    lib.root=args.out.resolve()
    lib.index=lib.root/'metadata/library.json'
    lib.index.parent.mkdir(exist_ok=True,parents=True)
    (lib.root/'downloads').mkdir(exist_ok=True)
    with lock(),browser() as c:
        home=check(c)
        box=home.locator('#txt_SearchText:visible,#txt_search:visible,input.search-input:visible').first
        box.fill(args.query,timeout=10000)
        try:
            with c.expect_page(timeout=8000) as event:
                box.press('Enter')
            result=event.value
        except PWTimeout:
            result=home
        result.wait_for_timeout(6000)
        ready(result)
        links=result.locator('td.name a.fz14,td.name a[href*=detail],a.fz14')
        links.first.wait_for(timeout=16000)
        candidates=[]
        for link in links.all()[:10]:
            title=link.inner_text().strip()
            if title:
                candidates.append((title,link))
        emit(candidates=[name for name,_ in candidates])
        if not args.download:
            return
        matches=[link for name,link in candidates if normalize(name)==normalize(args.query)]
        if len(matches)!=1:
            raise RuntimeError('need_unique_exact_title')
        url=cnki.urljoin(result.url,matches[0].get_attribute('href') or '')
        if not trusted(url):
            raise RuntimeError('invalid_source')
        page=c.new_page()
        visit(page,url)
        ready(page)
        m=cnki.detail(page,url,loaded=True)
        if normalize(m['title'])!=normalize(args.query):
            raise RuntimeError('detail_title_mismatch')
        db=read(lib.index)
        record=db.setdefault(lib.key(m),{})
        record.update(m)
        tmp=lib.root/'downloads/current.part'
        try:
            s=read(state)
            if time.time()-s.get('attempt',0)<max(60,cfg['download_seconds']):
                raise RuntimeError('cooldown')
            if not inspect(home)[1]:
                raise RuntimeError('institution_unconfirmed')
            s['attempt']=time.time()
            save(state,s)
            cnki.download(page,tmp)
            record['file']=lib.archive(tmp,args.topic)
            record.pop('reason',None)
        except Exception as e:
            record['reason']=str(e) if type(e)==RuntimeError else type(e).__name__
            raise
        finally:
            tmp.unlink(missing_ok=True)
            save(lib.index,db)
            lib.export(db)
        emit(status='saved',path=str(lib.root/record['file']),metadata=m)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='SUDA CNKI single paper retrieval')
    parser.add_argument('query')
    parser.add_argument('--download',action='store_true',help='require one exact title match')
    parser.add_argument('--topic',default='未分类')
    parser.add_argument('--out',type=Path,required=True)
    try:
        run(parser.parse_args())
    except Exception as e:
        emit(error=str(e) if type(e)==RuntimeError and re.fullmatch('[a-z_]+',str(e)) else type(e).__name__)
        sys.exit(1)
