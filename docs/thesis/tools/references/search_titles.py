"""Tìm DOI trên Crossref cho bài chưa có DOI trong repo; chỉ nhận kết quả trùng đúng tiêu đề; ghi title-search-metadata.json."""
import json,urllib.request,urllib.parse,time,sys
UA={"User-Agent":"bib-check/1.0"}
q={'li2021tracerca':'Practical Root Cause Localization for Microservice Systems via Trace Analysis',
 'yu2021microrank':'MicroRank: End-to-End Latency Issue Localization with Extended Spectrum Analysis in Microservice Environments',
 'yu2023nezha':'Nezha: Interpretable Fine-Grained Root Causes Analysis for Microservices on Multi-modal Observability Data',
 'li2022circa':'Causal Inference-Based Root Cause Analysis for Online Service Systems with Intervention Recognition',
 'schroeder2006open':'Open Versus Closed: A Cautionary Tale'}
out={}
def norm(s): return ''.join(c for c in s.lower() if c.isalnum())
for k,t in q.items():
    u='https://api.crossref.org/works?rows=5&query.bibliographic='+urllib.parse.quote(t)
    items=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read())['message']['items']
    hit=[m for m in items if norm((m.get('title') or [''])[0])==norm(t)]
    if hit:
        m=hit[0]
        out[k]={'doi':m['DOI'],'src':'crossref','type':m.get('type'),'title':m['title'][0],'subtitle':(m.get('subtitle') or [None])[0],'author':[(a.get('given',''),a.get('family','')) for a in m.get('author',[])],
          'container':(m.get('container-title') or [''])[0],'year':(m.get('issued',{}).get('date-parts') or [[None]])[0][0],'year_print':(m.get('published-print',{}).get('date-parts') or [[None]])[0][0],'volume':m.get('volume'),'issue':m.get('issue'),'page':m.get('page'),'publisher':m.get('publisher')}
        print(k,m['DOI'],out[k]['container'][:80],out[k]['year'],len(out[k]['author']))
    else: print(k,'NO EXACT MATCH',[ (m.get('title') or [''])[0][:60] for m in items[:2]])
    time.sleep(0.5)
json.dump(out,open('title-search-metadata.json','w'),ensure_ascii=False,indent=1)
