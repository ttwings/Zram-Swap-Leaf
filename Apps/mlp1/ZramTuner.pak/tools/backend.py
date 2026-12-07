"""Zram controller for Leaf/mlp1. No shell evaluation of user configuration."""
import contextlib
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import socket
import struct
import subprocess
import time

SERVICE_ID = 'org.custom.zramtuner'
MIB = 1024 * 1024


class ZramError(Exception):
    pass


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp-' + str(os.getpid()))
    try:
        with tmp.open('w', encoding='utf-8', newline='\n') as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(str(tmp), str(path))
    finally:
        with contextlib.suppress(FileNotFoundError):
            tmp.unlink()


class Backend:
    def __init__(self):
        self.sys = Path('/sys/block/zram0')
        self.proc = Path('/proc')
        self.dev = '/dev/zram0'
        self.userdata = Path(os.environ.get('USERDATA_PATH', '/mnt/sdcard/.userdata/mlp1'))
        self.conf = Path(os.environ.get('ZRAM_CONF', str(self.userdata/'zram.conf')))
        self.state = self.userdata/'zram-tuner'
        self.previous = Path('/tmp/zram-tuner.prev_swappiness')
        self.lock = Path('/tmp/zram-tuner.lock')
        self.socket = os.environ.get('UMRK_DAEMON_SOCKET', '/tmp/jawaka-runtime/jawakad.sock')
        self._priority_available = None

    @contextlib.contextmanager
    def locked(self):
        with self.lock.open('a') as f:
            deadline = time.monotonic() + 35
            while True:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise ZramError('另一个操作仍在进行，请稍后重试')
                    time.sleep(0.1)
            try:
                yield
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    def config(self):
        cfg = dict(SIZE_MB=512, ALGO='auto', SWAPPINESS=100, PRIORITY=100)
        fallback = Path(__file__).resolve().parents[1]/'zram.conf'
        source = self.conf if self.conf.is_file() else fallback
        if source.is_file():
            for line in source.read_text(encoding='utf-8').splitlines():
                m = re.match(r'^\s*(SIZE_MB|ALGO|SWAPPINESS|PRIORITY)\s*=\s*([^#\n]+)', line)
                if m:
                    key, value = m.groups()
                    value = value.strip().strip('"\'')
                    try:
                        cfg[key] = value if key == 'ALGO' else int(value)
                    except ValueError:
                        raise ZramError('配置参数无效：' + key)
        self.validate(cfg)
        return cfg

    def validate(self, cfg):
        for key, low, high in [('SIZE_MB', 64, 2048), ('SWAPPINESS', 0, 200), ('PRIORITY', 0, 32767)]:
            value = cfg.get(key)
            if type(value) is not int or not low <= value <= high:
                raise ZramError('%s 必须为 %d–%d' % (key, low, high))
        if not isinstance(cfg.get('ALGO'), str) or not re.fullmatch(r'[a-z0-9-]+', cfg['ALGO']):
            raise ZramError('压缩算法无效')

    def save(self, cfg):
        self.validate(cfg)
        # Keep a user-editable file compatible with the original pak.
        atomic_write(self.conf, '# Zram Swap 0.2\n' + ''.join('%s=%s\n' % (k, cfg[k]) for k in ['SIZE_MB','ALGO','SWAPPINESS','PRIORITY']))

    def read(self, path, default=''):
        try:
            return path.read_text().strip()
        except OSError:
            return default

    def memory(self):
        result = {}
        for line in self.read(self.proc/'meminfo').splitlines():
            key, _, value = line.partition(':')
            if value.strip():
                result[key] = int(value.split()[0]) * 1024
        return result

    def status(self):
        swap = None
        for line in self.read(self.proc/'swaps').splitlines()[1:]:
            fields = line.split()
            if len(fields) >= 5 and fields[0] == self.dev:
                swap = fields
                break
        algos = self.read(self.sys/'comp_algorithm').split()
        stats = [int(x) for x in self.read(self.sys/'mm_stat', '0 0 0').split()]
        stats += [0] * 3
        return dict(supported=(self.sys/'disksize').exists(), active=swap is not None,
                    size=int(self.read(self.sys/'disksize', '0')),
                    used=int(swap[3])*1024 if swap else 0,
                    priority=int(swap[4]) if swap else 100,
                    algo=next((a.strip('[]') for a in algos if a.startswith('[')), ''),
                    algorithms=[a.strip('[]') for a in algos],
                    original=stats[0], compressed=stats[1], physical=stats[2],
                    swappiness=int(self.read(self.proc/'sys/vm/swappiness', '60')),
                    memory=self.memory())

    def ctl(self, op):
        request = dict(v=1, id='zram-%s-%s' % (os.getpid(),time.monotonic_ns()), op=op, service_id=SERVICE_ID)
        data = json.dumps(request).encode()
        def receive(s, size):
            data = b''
            while len(data) < size:
                chunk = s.recv(size-len(data))
                if not chunk:
                    raise ZramError('Leaf 服务连接已断开')
                data += chunk
            return data
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.settimeout(3)
                s.connect(self.socket)
                s.sendall(struct.pack('!I',len(data)) + data)
                length = struct.unpack('!I', receive(s,4))[0]
                if not 0 < length <= 65536:
                    raise ZramError('Leaf 服务响应无效')
                result = json.loads(receive(s,length))
        except (OSError, ValueError) as e:
            raise ZramError('无法连接 Leaf 服务管理器：' + str(e))
        if result.get('id') != request['id'] or result.get('v') != 1:
            raise ZramError('Leaf 服务响应不匹配')
        if 'error' in result:
            raise ZramError(result['error'].get('message', '服务请求失败'))
        return result

    def run(self, args):
        try:
            result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise ZramError('执行失败：' + str(e))
        if result.returncode:
            raise ZramError('%s 失败：%s' % (args[0], result.stdout.decode(errors='replace').strip()[:180]))

    def write(self, path, value):
        try:
            path.write_text(str(value)+'\n')
        except OSError as e:
            raise ZramError('无法设置 %s：%s' % (path.name,e.strerror))

    def ensure(self):
        if not (self.sys/'disksize').exists():
            self.run(['modprobe','zram'])
        if not (self.sys/'disksize').exists():
            raise ZramError('当前内核不支持 zram')

    def pick_algo(self, cfg, status):
        algo = cfg['ALGO']
        if algo == 'auto':
            algo = next((x for x in ['lz4','lzo-rle','lzo','zstd','deflate','842'] if x in status['algorithms']), '')
        if algo not in status['algorithms']:
            raise ZramError('内核不支持该算法，可选：'+' / '.join(status['algorithms']))
        return algo

    def preflight(self, status):
        # swapoff must fit decompressed pages plus reserve into available RAM.
        if status['active'] and status['used']:
            available = status['memory'].get('MemAvailable', 0)
            if available < status['used'] + 64*MIB:
                raise ZramError('可用内存不足以安全调整，请先退出游戏再试')

    def note(self, ok, message):
        print(time.strftime('%Y-%m-%d %H:%M:%S'), message, flush=True)
        with contextlib.suppress(OSError):
            atomic_write(self.state/'last-result.json', json.dumps(dict(ok=ok,message=message,time=time.time()),ensure_ascii=False)+'\n')

    def _activate(self, size, algo, swappiness, priority):
        self.write(self.sys/'reset', 1)
        self.write(self.sys/'comp_algorithm', algo)
        self.write(self.sys/'disksize', size)
        self.run(['mkswap',self.dev])
        self.run(['swapon','-p',str(priority),self.dev] if priority >= 0 and self.priority_available() else ['swapon',self.dev])
        self.write(self.proc/'sys/vm/swappiness', swappiness)

    def priority_available(self):
        if self._priority_available is None:
            # This firmware's BusyBox swapon is built without -p support.
            try:
                help_text=subprocess.run(['swapon','--help'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=3).stdout.decode(errors='replace')
                self._priority_available=bool(re.search(r'--priority|\s-p(?:[,\s]|$)',help_text))
            except (OSError,subprocess.TimeoutExpired):
                self._priority_available=False
        return self._priority_available

    def enable(self, cfg=None, persist=False):
        cfg = self.config() if cfg is None else dict(cfg)
        self.validate(cfg)
        with self.locked():
            self.ensure()
            before = self.status()
            algo = self.pick_algo(cfg,before)
            size = cfg['SIZE_MB']*MIB
            same = before['active'] and before['size'] == size and before['algo'] == algo and (not self.priority_available() or before['priority'] == cfg['PRIORITY'])
            if same:
                old = before['swappiness']
                try:
                    self.write(self.proc/'sys/vm/swappiness', cfg['SWAPPINESS'])
                    if persist:
                        self.save(cfg)
                except Exception:
                    self.write(self.proc/'sys/vm/swappiness',old)
                    raise
                return self.status()
            self.preflight(before)
            old_previous = self.read(self.previous)
            # Remember the pre-service setting once, not at every resize.
            if not self.previous.exists():
                atomic_write(self.previous,str(before['swappiness'])+'\n')
            try:
                if before['active']:
                    self.run(['swapoff',self.dev])
                self._activate(size,algo,cfg['SWAPPINESS'],cfg['PRIORITY'])
                after = self.status()
                if not after['active'] or after['size'] != size or after['algo'] != algo:
                    raise ZramError('内核未应用请求的容量或算法')
                if persist:
                    self.save(cfg)
            except Exception as error:
                rollback_error = None
                try:
                    now = self.status()
                    # A failed swapoff leaves the old active device untouched.
                    if before['active'] and now['active'] and now['size']==before['size'] and now['algo']==before['algo']:
                        self.write(self.proc/'sys/vm/swappiness',before['swappiness'])
                    else:
                        if now['active']:
                            self.run(['swapoff',self.dev])
                        if before['active']:
                            self._activate(before['size'],before['algo'],before['swappiness'],before['priority'])
                        else:
                            self.write(self.sys/'reset',1)
                            self.write(self.proc/'sys/vm/swappiness',before['swappiness'])
                    if old_previous:
                        atomic_write(self.previous,old_previous+'\n')
                    else:
                        self.previous.unlink(missing_ok=True)
                except Exception as e:
                    rollback_error = e
                message = str(error) + ('；恢复原状态失败：'+str(rollback_error) if rollback_error else '；原配置已保留')
                self.note(False,message)
                raise ZramError(message)
            self.note(True,'已启用 %d MB / %s' % (cfg['SIZE_MB'],algo))
            return after

    def disable(self, stop_service=False):
        with self.locked():
            before = self.status()
            self.preflight(before)
            if before['active']:
                self.run(['swapoff',self.dev])
            if self.status()['active']:
                raise ZramError('关闭失败，zram 仍在使用中')
            if before['supported']:
                self.write(self.sys/'reset',1)
            old = self.read(self.previous)
            if old.isdigit() and 0 <= int(old) <= 200:
                self.write(self.proc/'sys/vm/swappiness',old)
                self.previous.unlink(missing_ok=True)
            self.note(True,'已关闭 zram')
            if stop_service:
                self.ctl(stop_service if isinstance(stop_service,str) else 'stop')

    def wait_service(self, running, timeout=12):
        deadline = time.monotonic()+timeout
        while time.monotonic()<deadline:
            service = self.ctl('status')
            if running and service['effective_state']=='running' and self.status()['active']:
                return
            if not running and service['effective_state'] in ('stopped','disabled'):
                return
            if service['effective_state'] in ('failed','unavailable','stale-generation'):
                raise ZramError('服务状态异常：'+service['effective_state'])
            time.sleep(0.2)
        raise ZramError('服务切换超时，请刷新查看实际状态')

    def app_toggle(self):
        status = self.status()
        service = self.ctl('status')
        if status['active']:
            # Finish swapoff while the UI can report failure; only then stop supervisor.
            self.disable(stop_service=True)
            self.wait_service(False)
        else:
            self.ctl('run')
            self.wait_service(True)

    def app_apply(self, cfg):
        service = self.ctl('status')
        if service['effective_state'] in ('running','starting'):
            self.enable(cfg,persist=True)
        elif self.status()['active']:
            raise ZramError('zram 正在由其他进程管理，请先关闭后再应用')
        else:
            with self.locked():
                self.ensure()
                self.pick_algo(cfg,self.status())
                self.save(cfg)
            self.note(True,'配置已保存，下次开启时生效')

    def app_auto(self):
        if self.ctl('status').get('desired_enabled'):
            self.disable(stop_service='disable')
            self.wait_service(False)
        else:
            self.ctl('enable')
            if not self.ctl('status').get('desired_enabled'):
                raise ZramError('Leaf 未保存开机自启设置')

    def service(self):
        stopping = [False]
        def stop(*_):
            stopping[0] = True
        for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGHUP):
            signal.signal(sig,stop)
        self.enable()
        try:
            while not stopping[0]:
                time.sleep(1)
                if stopping[0]:
                    break
                with self.locked():
                    if stopping[0]:
                        break
                    if not self.status()['active']:
                        raise ZramError('zram 已意外停止，请检查服务日志')
        finally:
            if stopping[0]:
                self.disable()
