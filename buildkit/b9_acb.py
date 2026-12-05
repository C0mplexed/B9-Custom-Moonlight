#!/usr/bin/env python3
"""Manual, opt-in A/B test of B9 ACB setLowDelayMode over SSH."""
import argparse, json, re, shlex, subprocess

APPS=('com.b9custom.moonlight','com.limelight.webos','com.b9custom.audiotest')

def select_pipeline(data, app):
    if not isinstance(data,list): raise ValueError('Unexpected getActivePipelines response')
    matches=[p for p in data if isinstance(p,dict) and p.get('appId')==app and p.get('is_foreground') is True and p.get('mediaState') in ('play','playing')]
    if len(matches)!=1: raise ValueError(f'Expected exactly one playing foreground pipeline for {app}; found {len(matches)}. No change made.')
    p=matches[0]
    if not re.fullmatch(r'[A-Za-z0-9_-]+',p.get('id','')): raise ValueError('Invalid pipeline ID')
    return p

def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('status','on','off'))
    parser.add_argument('--host', required=True, help='TV IP address or hostname')
    parser.add_argument('--app',choices=APPS,default=APPS[0])
    args=parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9.-]+',args.host): parser.error('Invalid host')
    def luna(service,payload):
        cmd='luna-send -n 1 -f '+shlex.quote('luna://'+service)+' '+shlex.quote(json.dumps(payload,separators=(',',':')))
        out=subprocess.check_output(['ssh','-o','ConnectTimeout=5','root@'+args.host,cmd],text=True,timeout=60)
        return json.loads(out)
    try:
        p=select_pipeline(luna('com.webos.media/getActivePipelines',{}),args.app)
        print(json.dumps(p,indent=2))
        if args.mode=='status': return
        payload={'appId':args.app,'pipelineId':p['id'],'lowDelayMode':args.mode=='on','forced':False}
        result=luna('com.webos.service.acb/setLowDelayMode',payload)
        print(json.dumps(result,indent=2))
        if result.get('returnValue') is not True: raise ValueError('ACB did not accept the request')
        print('ACB accepted request; actual latency effect is not verified.')
    except (ValueError,subprocess.SubprocessError,OSError) as exc: raise SystemExit(str(exc))

if __name__=='__main__': run()
