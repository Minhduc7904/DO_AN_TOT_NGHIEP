"""Lấy metadata chính thức (Crossref theo DOI, DataCite cho Zenodo, arXiv API) cho danh mục trích dẫn; ghi ra file JSON ở đối số 1."""
import json, os, urllib.parse, urllib.request, time, sys, xml.etree.ElementTree as ET
UA={"User-Agent":"bib-check/1.0"}
def get(url):
    req=urllib.request.Request(url,headers=UA)
    with urllib.request.urlopen(req,timeout=30) as r: return r.read()
dois={
 'chandola2009anomaly':'10.1145/1541880.1541882','rousseeuw1993alternatives':'10.1080/01621459.1993.10476408',
 'liu2008isolation':'10.1109/ICDM.2008.17','mace2015pivot':'10.1145/2815400.2815415','wu2020microrca':'10.1109/NOMS47738.2020.9110353',
 'liu2021microhecl':'10.1109/ICSE-SEIP52600.2021.00043','lee2023eadro':'10.1109/ICSE48619.2023.00150','lavin2015nab':'10.1109/ICMLA.2015.141',
 'schmidl2022anomaly':'10.14778/3538598.3538602','yu2024survey':'10.1016/j.jnca.2024.103842','fang2025rethinking':'10.1145/3797100',
 'pham2024howfar':'10.1145/3691620.3695065','pham2025rcaeval':'10.1145/3701716.3715290','pham2024baro':'10.1145/3660805',
 'zhang2025failure':'10.1145/3715005','chen2024rcacopilot':'10.1145/3627703.3629553','locke2022logassist':'10.1109/TSE.2021.3083715',
 'ahmed2023recommending':'10.1109/ICSE48619.2023.00149','hart1988nasatlx':'10.1016/S0166-4115(08)62386-9','brooke1996sus':'10.1201/9781498710411-35',
 'kuzilek2017oulad':'10.1038/sdata.2017.171','kizilcec2013deconstructing':'10.1145/2460296.2460330','vogele2018wessbas':'10.1007/s10270-016-0566-5',
 'vanhoorn2008generating':'10.1007/978-3-540-69814-2_9','paxson1995wide':'10.1109/90.392383','feitelson2015workload':'10.1017/CBO9781139939690',
 'lu2025uxagent':'10.1145/3706599.3719729','atil2025nondeterminism':'10.18653/v1/2025.eval4nlp-1.12',
 'mcnemar1947note':'10.1007/BF02295996','efron1979bootstrap':'10.1214/aos/1176344552',
 'zhou2021fault':'10.1109/TSE.2018.2887384',
}
out={}
old=json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else {}
for k,d in dois.items():
    try:
        m=json.loads(get('https://api.crossref.org/works/'+urllib.parse.quote(d)))['message']
        out[k]={'doi':d,'src':'crossref','type':m.get('type'),'title':(m.get('title') or [''])[0],'subtitle':(m.get('subtitle') or [None])[0],
          'author':[(a.get('given',''),a.get('family',a.get('name',''))) for a in m.get('author',[])],
          'editor':[(a.get('given',''),a.get('family','')) for a in m.get('editor',[])],
          'container':(m.get('container-title') or [''])[0],'publisher':m.get('publisher'),
          'year':(m.get('issued',{}).get('date-parts') or [[None]])[0][0],'year_print':(m.get('published-print',{}).get('date-parts') or [[None]])[0][0],'volume':m.get('volume'),'issue':m.get('issue'),
          'page':m.get('page'),'article':m.get('article-number'),'isbn':m.get('ISBN')}
    except Exception as e:
        out[k]={'doi':d,'error':str(e)}
    time.sleep(0.3)
# DataCite zenodo
try:
    m=json.loads(get('https://api.datacite.org/dois/10.5281/zenodo.13763175'))['data']['attributes']
    out['milani2022unistudium']={'doi':'10.5281/zenodo.13763175','src':'datacite','title':m['titles'][0]['title'],
      'author':[(c.get('givenName',''),c.get('familyName',c.get('name',''))) for c in m['creators']],'publisher':m.get('publisher'),
      'year':m.get('publicationYear'),'version':m.get('version'),'rights':[r.get('rights') for r in m.get('rightsList',[])]}
except Exception as e: out['milani2022unistudium']={'error':str(e)}
# arXiv
ns={'a':'http://www.w3.org/2005/Atom','x':'http://arxiv.org/schemas/atom'}
arx={'tatbul2018precision':'1803.03639','jha2025itbench':'2502.05352','lu2025agentab':'2504.09723','castelo2026simgym':'2602.01443','jiang2026krca':'2607.01788'}
for k,i in arx.items():
    try:
        root=ET.fromstring(get('http://export.arxiv.org/api/query?id_list='+i))
        e=root.find('a:entry',ns)
        out[k]={'arxiv':i,'src':'arxiv','title':' '.join(e.find('a:title',ns).text.split()),
          'author':[a.find('a:name',ns).text for a in e.findall('a:author',ns)],'year':e.find('a:published',ns).text[:4],
          'journal_ref':(e.find('x:journal_ref',ns).text if e.find('x:journal_ref',ns) is not None else None),
          'version':e.find('a:id',ns).text.rsplit('v',1)[-1]}
    except Exception as ex: out[k]={'arxiv':i,'error':str(ex)}
    time.sleep(3)
# Truy vấn lỗi (ví dụ arXiv trả 429) thì giữ bản đã lấy được lần trước, không ghi đè bằng lỗi.
for k,v in out.items():
    if 'error' in v and k in old and 'error' not in old[k]:
        out[k]=old[k]; out[k]['kept_from_previous_fetch']=True
errors=[k for k,v in out.items() if 'error' in v]
json.dump(out,open(sys.argv[1],'w'),ensure_ascii=False,indent=1)
kept=[k for k,v in out.items() if v.get('kept_from_previous_fetch')]
print(len(out),'mục; làm mới',len(out)-len(kept)-len(errors),'; giữ bản cũ vì truy vấn lỗi:',kept,'; lỗi chưa có bản cũ:',errors)
sys.exit(1 if errors else 0)
