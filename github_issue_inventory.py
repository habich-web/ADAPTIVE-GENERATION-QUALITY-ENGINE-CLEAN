"""Read complete public GitHub issue inventories, including closed issues."""
import json
from urllib.request import Request, urlopen
from evidence_task_plan import REPOSITORIES

def read_inventory(fetch=None):
    if fetch is None:
        def fetch(url):
            with urlopen(Request(url,headers={'Accept':'application/vnd.github+json','User-Agent':'AGQE-inventory'}),timeout=20) as response:
                return json.load(response)
    inventory={}
    for repo in sorted(REPOSITORIES.values()):
        bodies=[]
        for page in range(1,101):
            rows=fetch(f'https://api.github.com/repos/{repo}/issues?state=all&per_page=100&page={page}')
            if not isinstance(rows,list) or len(rows)>100: raise ValueError('invalid issue page')
            for row in rows:
                if 'pull_request' not in row:
                    body=row.get('body')
                    if body is not None and not isinstance(body,str): raise ValueError('invalid issue body')
                    bodies.append(body or '')
            if len(rows)<100: break
        else: raise ValueError('issue inventory exceeds pagination limit')
        inventory[repo]=bodies
    return inventory
