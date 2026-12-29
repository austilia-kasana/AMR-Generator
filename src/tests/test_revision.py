from pathlib import Path
import unittest,sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import amr_confirm as ac
from tempfile import TemporaryDirectory

class Binding(unittest.TestCase):
    def setUp(self):
        t=TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p=Path(t.name)
        self.mod=self.p/'mod'
        self.mod.mkdir()
        self.output=self.p/'stage'
        self.output.mkdir()
        self.c=self.p/'config.txt'
        self.c.write_bytes(b'aimove=yes')
        self.game=self.p/'game'
        self.start=self.digest()
    def digest(self):
        inputs=ac.binding(self.p,[self.output],self.c,['mod/a.mod'],self.game,'',{},False)
        return ac.token(ac.plan(self.p,[self.output]),inputs)
    def test_settings(self):
        self.c.write_bytes(b'aimove=no')
        self.assertNotEqual(self.start,self.digest())
    def test_launch(self):
        (self.p/'dlc_load.json').write_bytes(b'{}')
        self.assertNotEqual(self.start,self.digest())
    def test_descriptor(self):
        (self.mod/'a.mod').write_bytes(b'name=x')
        self.assertNotEqual(self.start,self.digest())
    def test_game(self):
        self.game=self.p/'different'
        self.assertNotEqual(self.start,self.digest())
    def test_artifact(self):
        (self.output/'AMR_本次来源.txt').write_bytes(b'timestamp')
        self.assertEqual(self.start,self.digest())
        (self.output/'content').write_bytes(b'script')
        self.assertNotEqual(self.start,self.digest())
    def test_previous(self):
        (self.mod/'stage.mod').write_bytes(b'old')
        self.assertNotEqual(self.start,self.digest())

class LegacyConfig(unittest.TestCase):
    def parse(self, text):
        import runpy
        from unittest.mock import patch
        with TemporaryDirectory() as td:
            cfg=Path(td)/'config.txt'
            cfg.write_text(text,encoding='utf-8-sig')
            with patch('amr_env._cfg_path', return_value=str(cfg)):
                return runpy.run_path(str(Path(__file__).resolve().parents[1]/'amr_config.py'))

    def test_empty_and_off(self):
        for v in ('','""','"  "','no','"OFF"','keep','false'):
            with self.subTest(v=v):
                r=self.parse(f'buildcost={v}\nbuildtime={v}')
                self.assertEqual((r['MAKE_BUILDCOST'],r['MAKE_BUILDTIME']),('0','0'))

    def test_percent(self):
        for v,expected in [('90 %','90'),('"90 %"','90'),('".5 %"','0.5'),('100.','100'),('0','0')]:
            with self.subTest(v=v):
                r=self.parse(f'buildcost={v}\nbuildtime={v} # comment')
                self.assertEqual((r['MAKE_BUILDCOST'],r['MAKE_BUILDTIME']),(expected,expected))

    def test_hiddenbonus(self):
        for v,expected in [('agp','agp'),('ADD_GREAT_PROJECT','agp'),('keep','yes'),('yes','yes'),('no','no')]:
            with self.subTest(v=v):
                self.assertEqual(self.parse(f'hiddenbonus="{v}"')['MAKE_HIDDENBONUS'],expected)
        with self.assertRaisesRegex(ValueError,'hiddenbonus'):
            self.parse('hiddenbonus="abc"')

    def test_bad_pct(self):
        for key in ('buildcost','buildtime'):
            for v in ('abc','NaN','"Inf"','-Infinity','-1','100.0000000000000001','101 %','%','90%%'):
                with self.subTest(key=key,v=v), self.assertRaisesRegex(ValueError,key):
                    self.parse(f'{key}={v}')
