import contextlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest

if sys.platform == 'win32':
    sys.modules['fcntl']=types.SimpleNamespace(flock=lambda *_:None,LOCK_EX=1,LOCK_NB=2,LOCK_UN=8)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Apps/mlp1/ZramTuner.pak/tools'))
from backend import Backend,ZramError,MIB


class Fake(Backend):
    def __init__(self,path):
        super().__init__()
        self.userdata=Path(path);self.conf=self.userdata/'zram.conf';self.state=self.userdata/'state'
        self.previous=self.userdata/'previous';self.lock=self.userdata/'lock'
        self.sys=self.userdata/'sys';self.sys.mkdir();(self.sys/'disksize').touch()
        self.proc=self.userdata/'proc'
        self.current=dict(supported=True,active=True,size=512*MIB,used=30*MIB,priority=-2,algo='lzo-rle',algorithms=['lzo','lzo-rle','zstd'],original=30*MIB,compressed=18*MIB,physical=19*MIB,swappiness=100,memory=dict(MemAvailable=700*MIB))
        self.ops=[];self.fail=None;self.fail_save=False
        self.previous.write_text('60\n')
        self.save(dict(SIZE_MB=512,ALGO='auto',SWAPPINESS=100,PRIORITY=100))

    @contextlib.contextmanager
    def locked(self):yield
    def status(self):return dict(self.current)
    def ensure(self):pass
    def priority_available(self):return True
    def run(self,args):
        self.ops.append(tuple(args))
        if args[0]==self.fail:
            self.fail=None
            raise ZramError('injected '+args[0]+' failure')
        if args[0]=='swapoff':self.current['active']=False
        if args[0]=='swapon':
            self.current['active']=True
            self.current['priority']=int(args[2]) if '-p' in args else -2
    def write(self,path,value):
        self.ops.append((path.name,value))
        if path.name=='reset':self.current.update(size=0,used=0)
        elif path.name=='comp_algorithm':self.current['algo']=value
        elif path.name=='disksize':self.current['size']=int(value)
        elif path.name=='swappiness':self.current['swappiness']=int(value)
    def save(self,cfg):
        if self.fail_save:raise OSError('disk full')
        return super().save(cfg)


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.b=Fake(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def cfg(self,size=768):return dict(SIZE_MB=size,ALGO='auto',SWAPPINESS=80,PRIORITY=100)

    def test_same_config_preserves_swap_pages(self):
        self.b.current['priority']=100
        self.b.enable(self.cfg(512),persist=True)
        self.assertFalse(any(x[0]=='swapoff' for x in self.b.ops))
        self.assertEqual(self.b.status()['used'],30*MIB)
        self.assertEqual(self.b.previous.read_text().strip(),'60')

    def test_low_memory_rejects_without_mutating_device_or_config(self):
        before=self.b.conf.read_bytes()
        self.b.current['memory']['MemAvailable']=80*MIB
        with self.assertRaisesRegex(ZramError,'内存不足'):self.b.enable(self.cfg(),persist=True)
        self.assertEqual(self.b.conf.read_bytes(),before)
        self.assertEqual(self.b.ops,[])
        self.assertTrue(self.b.status()['active'])

    def test_swapoff_failure_keeps_original_swap(self):
        self.b.fail='swapoff';before=self.b.conf.read_bytes()
        with self.assertRaisesRegex(ZramError,'原配置已保留'):self.b.enable(self.cfg(),persist=True)
        self.assertEqual(self.b.status()['size'],512*MIB)
        self.assertTrue(self.b.status()['active'])
        self.assertFalse(any(x[0]=='reset' for x in self.b.ops))
        self.assertEqual(self.b.conf.read_bytes(),before)

    def test_activation_failure_restores_negative_original_priority(self):
        self.b.fail='mkswap';before=self.b.conf.read_bytes()
        with self.assertRaisesRegex(ZramError,'原配置已保留'):self.b.enable(self.cfg(),persist=True)
        st=self.b.status()
        self.assertEqual((st['active'],st['size'],st['algo'],st['priority'],st['swappiness']),(True,512*MIB,'lzo-rle',-2,100))
        self.assertEqual(self.b.conf.read_bytes(),before)
        self.assertEqual(self.b.previous.read_text().strip(),'60')

    def test_save_failure_rolls_back_live_settings(self):
        self.b.fail_save=True
        with self.assertRaisesRegex(ZramError,'原配置已保留'):self.b.enable(self.cfg(),persist=True)
        self.assertEqual(self.b.status()['size'],512*MIB)
        self.assertTrue(self.b.status()['active'])
        self.assertEqual(self.b.config()['SIZE_MB'],512)

    def test_successful_resize_then_disable_restores_pre_service_swappiness(self):
        self.b.enable(self.cfg(),persist=True)
        self.assertEqual(self.b.status()['size'],768*MIB)
        self.assertEqual(self.b.config()['SIZE_MB'],768)
        self.assertEqual(self.b.previous.read_text().strip(),'60')
        self.b.disable()
        self.assertFalse(self.b.status()['active'])
        self.assertEqual(self.b.status()['swappiness'],60)
        self.assertFalse(self.b.previous.exists())

    def test_disable_failure_does_not_reset_or_report_disabled(self):
        self.b.fail='swapoff'
        with self.assertRaises(ZramError):self.b.disable()
        self.assertTrue(self.b.status()['active'])
        self.assertFalse(any(x[0]=='reset' for x in self.b.ops))
        self.assertEqual(self.b.previous.read_text().strip(),'60')

    def test_invalid_config_not_evaluated(self):
        self.b.conf.write_text('SIZE_MB=$(touch /tmp/never-run)\n')
        with self.assertRaises(ZramError):self.b.config()
        with self.assertRaises(ZramError):self.b.enable(dict(SIZE_MB=-1,ALGO='auto',SWAPPINESS=100,PRIORITY=100))

    def test_busybox_without_priority_never_resets_matching_active_swap(self):
        self.b.priority_available=lambda:False
        self.b.enable(self.cfg(512),persist=True)
        self.assertFalse(any(x[0]=='swapoff' for x in self.b.ops))
        self.assertEqual(self.b.current['used'],30*MIB)
        self.b.enable(self.cfg(768),persist=True)
        self.assertEqual(self.b.current['size'],768*MIB)
        self.assertIn(('swapon','/dev/zram0'),self.b.ops)

    def test_enabling_autostart_does_not_start_current_session(self):
        calls=[];state={'desired_enabled':False,'effective_state':'disabled'}
        def ctl(op):
            calls.append(op)
            if op=='enable':state['desired_enabled']=True
            return dict(state)
        self.b.ctl=ctl
        self.b.app_auto()
        self.assertEqual(calls,['status','enable','status'])
        self.assertEqual(state['effective_state'],'disabled')


if __name__=='__main__':unittest.main()
