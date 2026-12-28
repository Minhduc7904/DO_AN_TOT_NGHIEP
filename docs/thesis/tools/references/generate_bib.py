"""Sinh references.bib (đối số 1) từ fetched-metadata.json, title-search-metadata.json và các mục thủ công đã mở nguồn.

Mỗi mục có note ghi nguồn đã kiểm; mục còn phần chưa kiểm có note bắt đầu bằng "chưa kiểm". Thiếu metadata, metadata
lỗi hoặc loại bản ghi lạ thì dừng với mã 1 thay vì bỏ mục. Thêm bài mới: thêm khóa vào LKEY (và DOI vào fetch_metadata.py).
"""
import json, html, re, sys
meta=json.load(open('fetched-metadata.json')); meta.update(json.load(open('title-search-metadata.json')))
ERR=[]
LKEY={'chandola2009anomaly':'L1','rousseeuw1993alternatives':'L2','liu2008isolation':'L3','mace2015pivot':'L5','wu2020microrca':'L6',
 'liu2021microhecl':'L7','lee2023eadro':'L8, L-Eadro','lavin2015nab':'L10','schmidl2022anomaly':'L11','yu2024survey':'L12','fang2025rethinking':'L-Fang2025',
 'pham2024howfar':'L-Pham2024ASE','pham2025rcaeval':'L-RCAEval','pham2024baro':'L-BARO','zhang2025failure':'L-Survey','chen2024rcacopilot':'L-RCACopilot',
 'locke2022logassist':'L-LogAssist','ahmed2023recommending':'L-Ahmed2023','hart1988nasatlx':'L-NASA-TLX','brooke1996sus':'L-SUS','kuzilek2017oulad':'L-OULAD',
 'kizilcec2013deconstructing':'L-Kizilcec2013','vogele2018wessbas':'L-WESSBAS','vanhoorn2008generating':'L-vanHoorn','paxson1995wide':'L-PaxsonFloyd',
 'feitelson2015workload':'L-Feitelson','lu2025uxagent':'L-UXAgent','atil2025nondeterminism':'L-LLMNondet','milani2022unistudium':'L-Unistudium',
 'tatbul2018precision':'L9','jha2025itbench':'L-ITBench','lu2025agentab':'L-AgentAB','castelo2026simgym':'L-SimGym',
 'li2021tracerca':'L-TraceRCA','mcnemar1947note':'kiểm định McNemar (bản đăng ký trước mục 1.3)','efron1979bootstrap':'bootstrap (protocol v1)','yu2021microrank':'L-MicroRank','yu2023nezha':'L-Nezha','li2022circa':'L-CIRCA',
 'zhou2021fault':'L-Zhou2021','jiang2026krca':'L-KRCA'}
D0=D='08/12/2026'
CHECKED={'zhou2021fault':'28/12/2026','jiang2026krca':'28/12/2026'}  # mục kiểm sau ngày D0
def esc(s):
    s=html.unescape(s or '')
    for a,b in [('\\','\\textbackslash{}'),('&','\\&'),('%','\\%'),('_','\\_'),('#','\\#'),('$','\\$')]: s=s.replace(a,b)
    return s.replace('“','``').replace('”',"''").replace("’","'")
def auth(lst): return ' and '.join(f"{esc(f)}, {esc(g)}".rstrip(', ') if g else esc(f) for g,f in lst)
def pages(p): return p.replace('-','--') if p else None
# Tên riêng viết hoa chữ đầu mà style BibTeX đổi sang chữ thường (sentence case) sẽ làm sai.
PROPER={'Python','Poisson','Bayesian','Numenta','Unistudium','Grafana','Docker','Compose','Tempo','Loki','Prometheus',
 'Dapper','Eadro','Nezha','Toxiproxy','Microsoft','Google','Meta'}
PHRASES=['Open University']  # tên riêng nhiều từ
def protect(title):
    """Bọc {} quanh từ viết tắt, từ có chữ hoa giữa từ (BARO, MicroRCA, AgentA/B, NASA-TLX) và tên riêng ở PROPER,
    để style BibTeX hạ chữ thường trong tiêu đề không làm hỏng chúng (task-01 tuần 23). biblatex mặc định không đổi chữ."""
    for ph in PHRASES: title=title.replace(ph,'{'+ph+'}')
    out=[]
    for tok in title.split(' '):
        m=re.fullmatch(r"([(\[`'\"]*)(.*?)([)\]:;,.?!'\"]*)",tok)
        lead,core,trail=m.groups()
        parts=re.split(r'[-/]',core)
        acronym=len(parts)>=2 and all(x.isupper() for x in parts if x)  # A/B
        if core and '{' not in core and (core in PROPER or acronym or any(len(x)>=2 and any(c.isupper() for c in x[1:]) for x in parts)):
            core='{'+core+'}'
        out.append(lead+core+trail)
    return ' '.join(out)
def entry(typ,key,fields,comment):
    out=[f"% {'literature-matrix: ' if comment.startswith('L') else ''}{comment}",f"@{typ}{{{key},"]
    for k,v in fields:
        if k=='title' and v: v=protect(v)
        if v not in (None,'',[]): out.append(f"  {k} = {{{v}}},")
    out[-1]=out[-1].rstrip(',')
    out.append('}'); return '\n'.join(out)
E=[]
order=list(LKEY)
for k in order:
    D=CHECKED.get(k,D0)
    m=meta.get(k)
    if not m or 'error' in m: ERR.append(f'{k}: thiếu metadata hoặc có lỗi'); continue
    lk=LKEY[k]
    if m.get('src')=='crossref':
        t=m['type']; note=f"Đã kiểm: Crossref, {D}"
        year=m['year']
        if m.get('year_print') and m.get('volume') and m['year_print']!=m['year']:
            note+=f"; năm theo bản in ({m['year_print']}) vì có số tập, Crossref ghi bản online năm {m['year']}"; year=m['year_print']
        a=m['author']
        if not a:
            a=None
            author_text={'hart1988nasatlx':'Hart, Sandra G. and Staveland, Lowell E.','brooke1996sus':'Brooke, John'}[k]
            note=f"chưa kiểm tác giả: Crossref không có trường tác giả, tên lấy từ literature-matrix-v1 (nguồn ở đó là trang tổng quan, không phải bản gốc); phần còn lại đã kiểm Crossref, {D}"
        ttl=m['title']+(': '+m['subtitle'] if m.get('subtitle') else '')
        common=[('author',auth(a) if a else author_text),('title',esc(ttl))]
        tail=[('year',year),('volume',m.get('volume')),('number',m.get('issue')),('pages',pages(m.get('page'))),('doi',m['doi']),('note',note)]
        if t=='journal-article':
            if k=='kuzilek2017oulad': tail=[('year',m['year']),('volume',m['volume']),('number',m['issue']),('eid','170171'),('doi',m['doi']),('note',note)]
            if k=='fang2025rethinking': note+="; Crossref ghi năm 2026 (vol. 3, FSE), trong repo gọi là Fang2025 theo bản arXiv 2510.04711"; tail[-1]=('note',note)
            E.append(entry('article',k,common+[('journal',esc(m['container']))]+tail,lk))
        elif t=='proceedings-article':
            E.append(entry('inproceedings',k,common+[('booktitle',esc(m['container'])),('publisher',esc(m.get('publisher')))]+tail,lk))
        elif t=='book-chapter':
            E.append(entry('incollection',k,common+[('booktitle',esc(m['container'])),('publisher',esc(m.get('publisher')))]+tail,lk))
        elif t=='monograph':
            E.append(entry('book',k,common+[('publisher',esc(m.get('publisher'))),('year',m['year']),('isbn',m['isbn'][0]),('doi',m['doi']),('note',note)],lk))
        else:
            ERR.append(f'{k}: loại Crossref chưa xử lý {t}')
    elif m.get('src')=='datacite':
        E.append(entry('misc',k,[('author','Milani, Alfredo and Biondi, Giulio and Franzoni, Valentina'),('title',esc(m['title'])),('howpublished','Dataset, Zenodo'),
          ('version',m['version']),('year',m['year']),('doi',m['doi']),('note',f"Đã kiểm: DataCite, {D}; giấy phép {m['rights'][0]}; DataCite viết tên tác giả thứ hai là ``GIulio''")],lk))
    elif m.get('src')=='arxiv':
        pass
    else:
        ERR.append(f'{k}: nguồn metadata lạ {m.get("src")}')
    if m.get('src')=='arxiv':
        title=esc(m['title']).replace('A/BTesting','A/B Testing')
        n=f"Đã kiểm: arXiv API, {D}; bản mới nhất v{m['version']}"
        if k=='lu2025agentab': n+="; arXiv ghi tiêu đề ``A/BTesting'' (thiếu khoảng trắng), sửa thành ``A/B Testing''"
        if k=='tatbul2018precision': n=f"chưa kiểm nơi đăng: literature-matrix-v1 ghi NeurIPS 2018; đã kiểm arXiv API, {D}, bản mới nhất v{m['version']}"
        E.append(entry('misc',k,[('author',' and '.join(esc(x) for x in m['author'])),('title',title),('year',m['year']),('eprint',m['arxiv']),('archiveprefix','arXiv'),('note',n)],lk))
D=D0
manual=[
 ('techreport','sigelman2010dapper',[('author','Sigelman, Benjamin H. and Barroso, Luiz André and Burrows, Mike and Stephenson, Pat and Plakal, Manoj and Beaver, Donald and Jaspan, Saul and Shanbhag, Chandan'),('title','Dapper, a Large-Scale Distributed Systems Tracing Infrastructure'),('institution','Google, Inc.'),('year','2010'),('url','https://research.google/pubs/dapper-a-large-scale-distributed-systems-tracing-infrastructure/'),('note',f'Đã kiểm: trang Google Research, {D}')],'L4'),
 ('inproceedings','ikram2022rcd',[('author','Ikram, Azam and Chakraborty, Sarthak and Mitra, Subrata and Saini, Shiv and Bagchi, Saurabh and Kocaoglu, Murat'),('title','Root Cause Analysis of Failures in Microservices through Causal Discovery'),('booktitle','Advances in Neural Information Processing Systems 35 (NeurIPS 2022)'),('year','2022'),('url','https://proceedings.neurips.cc/paper_files/paper/2022/hash/c9fcd02e6445c7dfbad6986abee53d0d-Abstract.html'),('note',f'Đã kiểm: trang NeurIPS Proceedings, {D}')],'L-RCD'),
 ('inproceedings','xu2025openrca',[('author','Xu, Junjielong and Zhang, Qinan and Zhong, Zhiqing and He, Shilin and Zhang, Chaoyun and Lin, Qingwei and Pei, Dan and He, Pinjia and Zhang, Dongmei and Zhang, Qi'),('title','OpenRCA: Can Large Language Models Locate the Root Cause of Software Failures?'),('booktitle','The Thirteenth International Conference on Learning Representations (ICLR 2025)'),('year','2025'),('url','https://openreview.net/forum?id=M4qNIzQYpd'),('note',f'Đã kiểm: trích dẫn trong README chính thức github.com/microsoft/OpenRCA, {D}')],'L-OpenRCA'),
 ('inproceedings','schroeder2006open',[('author','Schroeder, Bianca and Wierman, Adam and Harchol-Balter, Mor'),('title','Open Versus Closed: A Cautionary Tale'),('booktitle','3rd USENIX Symposium on Networked Systems Design and Implementation (NSDI 06)'),('year','2006'),('url','https://www.usenix.org/legacy/events/nsdi06/tech/full_papers/schroeder/schroeder_html/index.html'),('note',f'chưa kiểm số trang; tiêu đề, tác giả, hội nghị đã kiểm trên trang USENIX, {D}')],'L-Schroeder'),
 ('misc','wilson2011think',[('author','Wilson, Tim'),('title','What Were They Thinking: Modeling Think Times for Performance Testing'),('howpublished','CMG MeasureIT'),('url','https://www.cmg.org/wp-content/uploads/2011/03/m_77_6.pdf'),('note','chưa kiểm: năm suy từ đường dẫn (2011), không ghi vào year; URL trả về PDF ngày 08/12/2026 nhưng chưa đối chiếu nội dung')],'L-Wilson'),
 ('misc','meta2024incident',[('author','{Meta Engineering}'),('title','Leveraging AI for efficient incident response'),('howpublished','Engineering at Meta (blog)'),('year','2024'),('url','https://engineering.fb.com/2024/06/24/data-infrastructure/leveraging-ai-for-efficient-incident-response/'),('note',f'Đã kiểm: trang blog, {D}; ngày 24/06/2024 theo đường dẫn')],'L-MetaRCA'),
 ('article','holm1979simple',[('author','Holm, Sture'),('title','A Simple Sequentially Rejective Multiple Test Procedure'),('journal','Scandinavian Journal of Statistics'),('year','1979'),('volume','6'),('number','2'),('pages','65--70'),('url','https://www.jstor.org/stable/4615733'),('note','chưa kiểm: không có DOI trên Crossref, trang JSTOR chặn truy cập tự động ngày 08/12/2026')],'phương pháp Holm (bản đăng ký trước mục 1.3)'),
 ('article','pedregosa2011scikit',[('author','Pedregosa, Fabian and Varoquaux, Gaël and Gramfort, Alexandre and Michel, Vincent and Thirion, Bertrand and Grisel, Olivier and Blondel, Mathieu and Prettenhofer, Peter and Weiss, Ron and Dubourg, Vincent and Vanderplas, Jake and Passos, Alexandre and Cournapeau, David and Brucher, Matthieu and Perrot, Matthieu and Duchesnay, Édouard'),('title','Scikit-learn: Machine Learning in Python'),('journal','Journal of Machine Learning Research'),('year','2011'),('volume','12'),('number','85'),('pages','2825--2830'),('url','https://jmlr.org/papers/v12/pedregosa11a.html'),('note',f'Đã kiểm: BibTeX chính thức của JMLR, {D}; dự án dùng scikit-learn 1.7.2 (uv.lock) cho Isolation Forest')],'thư viện Isolation Forest'),
]
for typ,k,f,c in manual: E.append(entry(typ,k,f,c))
SW=[('opentelemetry','OpenTelemetry','{OpenTelemetry Authors}','https://opentelemetry.io/','Collector contrib 0.163.1 (image otel/opentelemetry-collector-contrib)'),
 ('prometheus','Prometheus','{Prometheus Authors}','https://prometheus.io/','3.15.0 (image prom/prometheus:v3.15.0)'),
 ('grafanatempo','Grafana Tempo','{Grafana Labs}','https://grafana.com/oss/tempo/','3.1.0'),
 ('grafanaloki','Grafana Loki','{Grafana Labs}','https://grafana.com/oss/loki/','3.7.9'),
 ('grafana','Grafana','{Grafana Labs}','https://grafana.com/oss/grafana/','13.2.4'),
 ('k6','Grafana k6','{Grafana Labs}','https://grafana.com/docs/k6/latest/','1.3.0 (image grafana/k6:1.3.0)'),
 ('toxiproxy','Toxiproxy','{Shopify}','https://github.com/Shopify/toxiproxy','2.12.0'),
 ('rabbitmq','RabbitMQ','{RabbitMQ Team}','https://www.rabbitmq.com/','4.1.4 (image rabbitmq:4.1.4-management-alpine)'),
 ('postgresql','PostgreSQL','{The PostgreSQL Global Development Group}','https://www.postgresql.org/','17.6 (image postgres:17.6-alpine)'),
 ('dockercompose','Docker Compose','{Docker, Inc.}','https://docs.docker.com/compose/','không ghim trong repo; máy thử dùng v5.3.0'),
 ('rcaeval','RCAEval (gói Python)',None,'https://pypi.org/project/RCAEval/1.12.3/','1.12.3 (adapter BARO, ghim trong pyproject.toml)')]
for k,t,a,u,v in SW:
    E.append(entry('misc',k,[('author',a),('title',t),('version',v),('url',u),('note',f'Phần mềm; URL đã mở được ngày {D}; phiên bản theo mốc phát hành (system-release-baseline-v1)')],'phần mềm'))
hdr="""% BibTeX nháp của báo cáo đồ án (task-05 tuần 22).
% Sinh ngày 08/12/2026, bổ sung hai mục ngày 28/12/2026, từ metadata chính thức: Crossref (DOI), DataCite (Zenodo), arXiv API,
% trang dự án hoặc nhà xuất bản. Mỗi mục có trường note ghi nguồn đã kiểm; mục còn phần chưa kiểm có note bắt đầu bằng "chưa kiểm".
% Dòng chú thích "literature-matrix: …" trên mục là khóa trong docs/processed/plan/literature-matrix-v1.md.
% Không sửa tay trường lấy từ metadata; muốn đổi thì kiểm lại nguồn và ghi vào note.

"""
expected=len(LKEY)+len(manual)+len(SW)
if len(E)!=expected: ERR.append(f'sinh {len(E)} mục, kỳ vọng {expected}')
if ERR:
    print('LỖI, không ghi file:'); [print(' -',e) for e in ERR]; sys.exit(1)
open(sys.argv[1],'w').write(hdr+'\n\n'.join(E)+'\n')
print(len(E),'mục')
