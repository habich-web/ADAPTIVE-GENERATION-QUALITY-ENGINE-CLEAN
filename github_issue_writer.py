"""Explicitly configured GitHub issue writer; no credentials stored."""
import json
from urllib.request import Request, urlopen
from evidence_task_plan import REPOSITORIES

def issue_writer(token, transport=None):
    if not isinstance(token,str) or not token or any(c.isspace() for c in token):
        raise ValueError('invalid token')
    if transport is None:
        def transport(request):
            with urlopen(request,timeout=20) as response:
                return json.load(response)
    def create(repo,title,body):
        if repo not in REPOSITORIES.values(): raise ValueError('repository not allowed')
        if not isinstance(title,str) or not title or len(title)>256 or not isinstance(body,str) or len(body)>65536:
            raise ValueError('invalid issue draft')
        request=Request('https://api.github.com/repos/'+repo+'/issues',
            data=json.dumps(dict(title=title,body=body)).encode(),method='POST',
            headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json',
                     'Content-Type':'application/json','User-Agent':'AGQE-publication'})
        result=transport(request)
        if not isinstance(result,dict) or type(result.get('number')) is not int or result['number']<=0:
            raise ValueError('unconfirmed issue creation')
        return dict(repository=repo,number=result['number'])
    return create
