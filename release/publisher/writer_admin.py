"""Local administrator enrollment for the first-release writer.

Default mode is a read-only plan. --apply requires an exact interactive
confirmation. It never writes application refs, releases, images or secrets.
Only the existing creation hold and one exact creation ruleset are involved.
"""
import argparse
import datetime as dt
import json
import os
import subprocess
from pathlib import Path

import publish_entry as q


def need(ok, label):
    q.need(ok, label)


def write_api(method, path, body):
    import publisher as p
    need(method in ('POST','PUT') and path in (p.BASE+'/rulesets',p.BASE+'/rulesets/'+str(q.CREATION_HOLD)), 'unexpected administrator mutation')
    env = dict(os.environ); env.pop('GH_DEBUG',None); env.update(GH_PROMPT_DISABLED='1',GH_PAGER='cat')
    r = subprocess.run(['gh','api','--hostname','github.com','--method',method,'-H','Accept: application/vnd.github+json',
                        '-H','X-GitHub-Api-Version: 2026-03-10',path,'--input','-'],input=json.dumps(body).encode(),
                       stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=60,env=env)
    need(r.returncode==0,'administrator mutation failed; preserve existing rules and reconcile')
    return p.strict_json(r.stdout)


def exact_rule(app_id):
    return {'name':'xtraPEC - 1.0.0 exact tag creation','target':'tag','enforcement':'active',
            'bypass_actors':[{'actor_id':app_id,'actor_type':'Integration','bypass_mode':'always'}],
            'conditions':{'ref_name':{'include':sorted(q.EXACT_TAGS),'exclude':[]}},'rules':[{'type':'creation'}]}


def global_hold(row):
    return {'name':row['name'],'target':'tag','enforcement':'active','bypass_actors':[],
            'conditions':{'ref_name':{'include':['~ALL'],'exclude':sorted(q.EXACT_TAGS)}},'rules':[{'type':'creation'}]}


def observe(args, get):
    import publisher as p
    root=p.BASE+'/rulesets'; inv=get(root+'?per_page=100')
    rows={r['id']:get(root+'/'+str(r['id'])) for r in inv}
    need(len(inv)==len(rows),'duplicate ruleset inventory')
    old={p.BRANCH_RULE,*p.TAG_RULES}
    need(old<=set(rows) and len(rows) in (4,5),'unexpected ruleset inventory')
    hold=rows[q.CREATION_HOLD]
    need(hold['target']=='tag' and hold['enforcement']=='active' and hold['bypass_actors']==[]
         and hold['conditions']['ref_name']['include']==['~ALL'] and {x['type'] for x in hold['rules']}=={'creation'},'creation hold drift')
    excluded=set(hold['conditions']['ref_name']['exclude'])
    need(excluded in (set(),q.EXACT_TAGS),'creation hold scope drift')
    extra=set(rows)-old
    if not extra:
        need(not excluded,'unsafe incomplete exact-rule enrollment')
        p.check_rules(get)
        return rows,None,False
    ident=extra.pop(); row=rows[ident]; wanted=exact_rule(args.app_id)
    need(all(row[k]==wanted[k] for k in ('name','target','enforcement','bypass_actors','rules'))
         and set(row['conditions']['ref_name']['include'])==q.EXACT_TAGS and row['conditions']['ref_name']['exclude']==[], 'extra ruleset mismatch')
    # Fully check actual unchanged protections, including an enrollment that
    # stopped safely after creating the new rule but before narrowing the hold.
    en=make_enrollment(args,rows,ident,get)
    q.check_rules(get,en,admin=True,allow_initial_hold=not excluded)
    return rows,ident,bool(excluded)


def make_enrollment(args,rows,ident,get):
    import publisher as p
    env=get(p.BASE+'/environments/'+p.ENVIRONMENT)
    return {'controller':args.controller,'maintainer_id':p.OWNER,'app_id':args.app_id,
            'installation_id':args.installation_id,'exact_rule_id':ident,
            'input_repository':args.input_repository,'input_package_id':args.input_package_id,
            'rule_updated_at':{str(k):v['updated_at'] for k,v in rows.items()},
            'environment_updated_at':env['updated_at'],
            'observed_at':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')}


def main():
    import publisher as p
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--controller',required=True);parser.add_argument('--app-id',type=int,required=True)
    parser.add_argument('--installation-id',type=int,required=True);parser.add_argument('--input-repository',required=True)
    parser.add_argument('--input-package-id',type=int,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    need(not os.environ.get('GITHUB_ACTIONS') and p.hex_value(args.controller,40),'administrator readback must be local')
    need(all(x>0 for x in (args.app_id,args.installation_id,args.input_package_id)) and q.w.REPO.fullmatch(args.input_repository),'invalid enrollment input')
    need(not args.output.exists() and not args.output.is_symlink() and args.output.parent.is_dir() and not args.output.resolve().is_relative_to(Path(__file__).resolve().parents[2]),'output must be new and outside checkout')
    get=p.admin_api
    user=get('user');need(user['id']==p.OWNER and user['login']=='fdm91','wrong maintainer identity')
    p.check_remote(get,args.controller);p.check_checkout(args.controller);p.check_ci(get,args.controller)
    p.check_environment(get);p.check_holds(get,args.controller)
    rows,ident,complete=observe(args,get)
    if not args.apply:
        print(json.dumps({'status':'READ_ONLY_ENROLLMENT_PLAN','already_enrolled':complete,'create_exact_rule':ident is None,
                          'narrow_global_creation_hold':not complete,'exact_refs':sorted(q.EXACT_TAGS),
                          'branch_or_immutability_changes':False,'public_release':'BLOCKED'},sort_keys=True));return
    expected='ENROLL WRITER '+args.controller
    need(input('To authorize the exact tag-creation rule only, enter '+expected+': ').strip()==expected,'enrollment not authorized')
    p.check_remote(get,args.controller);p.check_holds(get,args.controller)
    current,ci,cc=observe(args,get);need(current==rows and ci==ident and cc==complete,'rules changed during confirmation')
    if ident is None:
        created=write_api('POST',p.BASE+'/rulesets',exact_rule(args.app_id));ident=created['id']
        rows,verified,complete=observe(args,get);need(verified==ident and not complete,'new exact-rule readback failed')
    if not complete:
        original=rows[q.CREATION_HOLD]
        current,verified,complete=observe(args,get);need(current==rows and verified==ident and not complete,'rule drift before narrowing')
        # The new exact hold is active before the old rule excludes these refs.
        # An interrupted first step still blocks creation of every tag.
        write_api('PUT',p.BASE+'/rulesets/'+str(q.CREATION_HOLD),global_hold(original))
    rows,verified,complete=observe(args,get);need(verified==ident and complete,'enrollment readback failed')
    p.check_environment(get);p.check_remote(get,args.controller);p.check_holds(get,args.controller)
    en=make_enrollment(args,rows,ident,get);q.check_rules(get,en,admin=True);q.check_environment(get,en,admin=True)
    raw=json.dumps(en,sort_keys=True,separators=(',',':')).encode()
    fd=os.open(args.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as out:out.write(raw);out.flush();os.fsync(out.fileno())
    print(json.dumps({'status':'PASS_ADMIN_ENROLLMENT_ONLY','enrollment_sha256':p.sha(raw),'public_release':'BLOCKED'},sort_keys=True))


if __name__=='__main__':
    try:main()
    except Exception:
        print(json.dumps({'status':'BLOCKED','reason':'administrator enrollment stopped; reread rules before recovery'}))
        raise SystemExit(1) from None
