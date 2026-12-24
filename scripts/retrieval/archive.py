from browser.session import *
from pypdf import PdfReader
import hashlib,logging
logging.getLogger('pypdf').disabled=True
index=root/'metadata/library.json'
def key(m):
    return (m['doi'] or re.sub(r'\s+','',m['title'])+'|'+m['authors']+'|'+m['year']).casefold()
def rank(m,args):
    if any(v and v.casefold() not in m[k].casefold() for k,v in [('authors',args.author),('year',args.year),('journal',args.journal)]): return False
    content=' '.join(m[k] for k in ['title','abstract','keywords']).casefold()
    if args.topic and args.topic.casefold() not in content: return False
    terms=args.value.casefold().split()
    m['score']=sum((2 if t in m['title'].casefold() else int(t in content)) for t in terms)
    return True
def archive(tmp,topic):
    data=tmp.read_bytes()
    if not data.startswith(b'%PDF-') or b'%%EOF' not in data[-1024:]: raise ValueError()
    pdf=PdfReader(tmp,strict=True)
    if not len(pdf.pages): raise ValueError()
    for page in pdf.pages: page.get_contents()
    digest=hashlib.sha256(data).hexdigest()
    folder=root/'downloads'
    existing=next(folder.glob('*/'+digest+'.pdf'),None)
    dest=existing or folder/('方向_'+re.sub(r'[^\w-]','_',topic or '未分类')[:32])/(digest+'.pdf')
    dest.parent.mkdir(exist_ok=True)
    tmp.replace(dest)
    return dest.relative_to(root).as_posix()
def export(db):
    lines=['# 文献索引','']
    for m in db.values():
        lines.extend(['## '+m['title'],m['authors']+' · '+m['journal']+' '+m['year'],m['url'],m.get('file') or m.get('reason','未下载'),m['abstract'],''])
    (index.parent/'index.md').write_text('\n\n'.join(lines),'utf8')
