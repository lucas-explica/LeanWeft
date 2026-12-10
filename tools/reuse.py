#!/usr/bin/env python3
"""Optional, bounded package evidence and candidate comparison; never installs or authorizes."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request
from urllib.error import URLError

SYSTEMS = ('npm', 'pypi', 'nuget', 'maven', 'go', 'cargo', 'rubygems')
GRAPH_SYSTEMS = {'npm', 'pypi', 'maven', 'cargo'}
BASE = 'https://api.deps.dev/v3/systems/'
MAX_RESPONSE = 2 * 1024 * 1024
WEIGHTS = {'fit':25, 'security':20, 'maintenance':15, 'simplicity':15,
           'compatibility':10, 'operational_cost':10, 'replaceability':5}
GATES = ('license', 'provenance', 'security', 'compatibility')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compact(s, limit=240):
    return isinstance(s, str) and 0 < len(s.strip()) <= limit and len(s) <= limit and s.isprintable()


def package_url(system, name, version=None):
    require(system in SYSTEMS, 'Unsupported ecosystem')
    require(isinstance(name,str) and re.fullmatch(r'[A-Za-z0-9@_./:+-]{1,200}', name)
            and not any(x in ('.','..','') for x in name.split('/')), 'Invalid public package name')
    url = BASE + system + '/packages/' + quote(name, safe='')
    if version is not None:
        require(isinstance(version,str) and re.fullmatch(r'[A-Za-z0-9._+!:-]{1,120}', version)
                and version not in ('.','..','latest','main','master'), 'Specify an exact public version')
        url += '/versions/' + quote(version, safe='')
    return url


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirect refused')


def fetch(url):
    # Fixed public origin, no implicit proxies, credentials, redirects or retries.
    require(url.startswith(BASE), 'Unexpected endpoint')
    opener = build_opener(ProxyHandler({}), NoRedirect())
    with opener.open(Request(url, headers={'Accept':'application/json','User-Agent':'LeanWeft/reuse'}), timeout=8) as response:
        raw = response.read(MAX_RESPONSE+1)
    require(len(raw)<=MAX_RESPONSE, 'Provider response too large')
    data=json.loads(raw)
    require(isinstance(data,dict), 'Invalid provider response')
    return data


def identity(data, field, system):
    key=data.get(field)
    require(isinstance(key,dict) and str(key.get('system','')).lower()==system
            and compact(key.get('name'),200), 'Invalid package identity')
    return {k:key[k] for k in ('system','name','version') if k in key}


def evidence(system, name, version=None, graph=False, allow_network=False, get=fetch):
    url=package_url(system,name,version)
    require(allow_network, 'Network permission required; sends only public package coordinates')
    require(not graph or version is not None, 'Graph requires an exact version')
    data=get(url)
    result={'source':url, 'observed_at':datetime.now(timezone.utc).isoformat(),
            'authorization_proven':False, 'requested':{'system':system,'name':name,'version':version}}
    if version is None:
        result['package']=identity(data,'packageKey',system)
        versions=data.get('versions',[])
        require(isinstance(versions,list), 'Invalid versions response')
        defaults=[v for v in versions if isinstance(v,dict) and v.get('isDefault') is True]
        default=identity(defaults[0],'versionKey',system).get('version') if len(defaults)==1 else None
        require(default is None or compact(default,120),'Invalid default version')
        result['default_version']=default
        result['note']='Default is not necessarily suitable or safe; inspect an exact version.'
        return result
    key=identity(data,'versionKey',system)
    require(compact(key.get('version'),120), 'Invalid version identity')
    licenses=data.get('licenses',[]); advisories=data.get('advisoryKeys',[])
    require(isinstance(licenses,list) and all(compact(x) for x in licenses), 'Invalid license data')
    require(isinstance(advisories,list) and all(isinstance(x,dict) and compact(x.get('id')) for x in advisories), 'Invalid advisory data')
    require(type(data.get('isDeprecated',False)) is bool, 'Invalid deprecation data')
    published=data.get('publishedAt')
    require(published is None or compact(published,64),'Invalid publication timestamp')
    result.update(version=key, published_at=published, deprecated=data.get('isDeprecated',False),
                  licenses=licenses[:20], licenses_truncated=len(licenses)>20,
                  direct_advisories=[a['id'] for a in advisories[:20]], direct_advisory_count=len(advisories),
                  graph={'status':'not_requested'},
                  limits=['Known direct advisories only; absence is not safety.', 'Verify license, exact artifact, provenance and actual project lockfile independently.'])
    if graph:
        if system not in GRAPH_SYSTEMS:
            result['graph']={'status':'unsupported'}
        else:
            try:
                g=get(url+':dependencies'); nodes=g.get('nodes')
                require(isinstance(nodes,list) and bool(nodes) and all(isinstance(n,dict) and n.get('relation') in ('SELF','DIRECT','INDIRECT') for n in nodes), 'Invalid graph')
                require(nodes[0]['relation']=='SELF' and identity(nodes[0],'versionKey',system)==key, 'Graph root mismatch')
                result['graph']={'status':'partial' if g.get('error') or any(n.get('errors') for n in nodes) else 'reported',
                                 'direct_nodes':sum(n['relation']=='DIRECT' for n in nodes),
                                 'indirect_nodes':sum(n['relation']=='INDIRECT' for n in nodes)}
            except (OSError,ValueError,TypeError,KeyError,RecursionError):
                result['graph']={'status':'unavailable'}
            result['limits'].append('Generic provider graph is not the actual lockfile or a transitive vulnerability audit.')
    return result


def compare(records):
    """Caller-authored evidence only: no score or positive verdict with incomplete gates."""
    require(isinstance(records,list) and 1<=len(records)<=3,'Compare one to three candidates')
    output=[]; seen=set()
    for r in records:
        require(isinstance(r,dict) and set(r)=={'name','kind','gates','criteria'},'Invalid candidate fields')
        name=r['name']; kind=r['kind']; gates=r['gates']; criteria=r['criteria']
        require(compact(name) and name not in seen and kind in ('existing','native','library','custom'),'Invalid candidate identity')
        seen.add(name)
        require(isinstance(gates,dict) and set(gates)==set(GATES),'All four gates required')
        require(isinstance(criteria,dict) and set(criteria)==set(WEIGHTS),'All weighted criteria required')
        for g in gates.values():
            require(isinstance(g,dict) and set(g)=={'status','evidence'} and g['status'] in ('pass','fail','unknown') and compact(g['evidence']),'Invalid gate evidence')
        for c in criteria.values():
            require(isinstance(c,dict) and set(c)=={'score','evidence'} and (c['score'] is None or type(c['score']) is int and 0<=c['score']<=5) and compact(c['evidence']),'Invalid criterion evidence')
        failed=[k for k in GATES if gates[k]['status']=='fail']; unknown=[k for k in GATES if gates[k]['status']=='unknown']
        missing=[k for k in WEIGHTS if criteria[k]['score'] is None]
        score=None if failed or unknown or missing else round(sum(WEIGHTS[k]*criteria[k]['score']/5 for k in WEIGHTS),1)
        output.append({'name':name,'kind':kind,'status':'blocked' if failed else 'incomplete' if unknown or missing else 'reviewable',
                       'failed_gates':failed,'unknown_gates':unknown,'unknown_criteria':missing,'score':score})
    return {'candidates':output,'weights':WEIGHTS,'authorization_proven':False,
            'note':'Caller-attested evidence, not automated verification. No automatic selection or installation.'}


def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='action',required=True)
    q=sub.add_parser('metadata');q.add_argument('system',choices=SYSTEMS);q.add_argument('name');q.add_argument('--version');q.add_argument('--graph',action='store_true');q.add_argument('--allow-network',action='store_true')
    q=sub.add_parser('compare');q.add_argument('record',type=Path)
    a=p.parse_args()
    try:
        if a.action=='metadata':result=evidence(a.system,a.name,a.version,a.graph,a.allow_network)
        else:
            with a.record.open('rb') as f: raw=f.read(32769)
            require(len(raw)<=32768,'Record too large');result=compare(json.loads(raw))
        print(json.dumps(result,ensure_ascii=True,sort_keys=True))
    except (OSError,URLError,ValueError,TypeError,KeyError,RecursionError):
        p.exit(2,'Evidence unavailable or invalid; no approval inferred. Review input, permission or provider availability.\n')


if __name__=='__main__':main()
