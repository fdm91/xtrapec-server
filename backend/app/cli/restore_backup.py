"""Explicit offline isolated recovery; no connection to the configured live URL."""
import argparse, json, os, tempfile
from pathlib import Path
from app.services.backup_restore import restore_into, validate_target
from app.services.backup_targets import spool


def main():
    p=argparse.ArgumentParser();p.add_argument('--archive',required=True);p.add_argument('--target-url-env',default='XTRAPEC_RESTORE_DATABASE_URL');p.add_argument('--mail-root',required=True);p.add_argument('--groups',nargs='+');p.add_argument('--confirm-isolated',required=True,choices=['ISOLATED-OFFLINE-CLONE']);args=p.parse_args()
    engine,root=validate_target(os.environ[args.target_url_env],args.mail_root)
    try:
        with tempfile.TemporaryDirectory(prefix='xtrapec-restore-',dir=spool()) as work:
            result=restore_into(engine,Path(args.archive),root,work,args.groups)
        print(json.dumps(result,ensure_ascii=False))
    finally:engine.dispose()

if __name__=='__main__':main()
