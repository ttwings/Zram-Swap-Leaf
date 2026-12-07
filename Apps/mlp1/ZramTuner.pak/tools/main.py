import argparse
import json
import sys
import traceback

from backend import Backend, ZramError


def main():
    p = argparse.ArgumentParser()
    p.add_argument('action', nargs='?', default='ui', choices=['ui','status','enable','disable','service','check','apply'])
    p.add_argument('size', nargs='?', type=int)
    p.add_argument('algo', nargs='?')
    args = p.parse_args()
    b = Backend()
    if args.action == 'ui':
        from ui import App
        return App(b).run()
    if args.action == 'service':
        b.service()
    elif args.action == 'status':
        status = b.status()
        try:
            status['service'] = b.ctl('status')
        except ZramError as e:
            status['service_error'] = str(e)
        status['config'] = b.config()
        print(json.dumps(status,ensure_ascii=False,indent=2))
    elif args.action == 'check':
        b.ensure()
        cfg = b.config()
        print('配置检查通过；实际算法：'+b.pick_algo(cfg,b.status()))
        print(json.dumps(cfg,ensure_ascii=False))
    elif args.action in ('enable','apply'):
        cfg = b.config()
        if args.size is not None:
            cfg['SIZE_MB']=args.size
        if args.algo is not None:
            cfg['ALGO']=args.algo
        if args.action == 'apply':
            b.app_apply(cfg)
        else:
            b.enable(cfg)
    elif args.action == 'disable':
        b.disable()
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        print('Zram Swap: '+str(e), file=sys.stderr,flush=True)
        traceback.print_exc()
        sys.exit(1)
