"""End-to-end checks. The sample profile never points at a real mod or save."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import amr_testenv
import amr_policy as policy
import amr_release as release
import amr_scan as scan

amr_testenv.prepare()
SAMPLE="""normal = {
    type = monument
    start = 1
    can_be_moved = no
    build_cost = 1000
    time = { months = 120 }
}
"""

class Rules(unittest.TestCase):
    def test_auto(self):
        def why(k,b=''):
            return policy.reason(k,b,policy.PASSES,True,True,set(),set())
        self.assertTrue(why('mod_crystal_portal'))
        self.assertTrue(why('foo','on_built = { add_canal = example }'))
        self.assertFalse(why('brandenburg_gate','# add_canal = x'))
        self.assertFalse(why('sapphire_passport'))
        self.assertEqual(len(policy.PASSES),10)

    def test_priority(self):
        for key in policy.PASSES:
            self.assertTrue(policy.reason(key,'',policy.PASSES,True,True,set(),{key}))
        k='my_tunnel'
        self.assertFalse(policy.reason(k,'',set(),True,True,set(),{k}))
        self.assertTrue(policy.reason(k,'',set(),False,False,{k},{k}))

    def test_conflict_detection(self):
        with tempfile.TemporaryDirectory() as d:
            lua=Path(d,'common/defines/other.lua')
            lua.parent.mkdir(parents=True)
            key='NDefines.NAI.GREAT_PROJECT_DESIRE_CAPITAL_BASE'
            lua.write_text('-- '+key+' = 5\nNDefines.NAI.GREAT_PROJECT_DESIRE_BUILD_NEW_MODIFIER=2')
            self.assertFalse(list(release.list_conflicts([('example',d)],key)))
            lua.write_text(key+' = 10')
            self.assertEqual(len(list(release.list_conflicts([('example',d)],key))),1)

    def test_config_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,'config.txt')
            p.write_text('# header\nmove=ai\nmove=keep\ncustom=42\n',encoding='utf-8-sig')
            policy.save_settings(p,{'move':'raw','aimove':'no'})
            self.assertEqual(p.read_text(encoding='utf-8-sig'),'# header\nmove=raw\ncustom=42\naimove=no\n')
            self.assertEqual(policy.keys('a，b; c、a'),{'a','b','c'})
            with self.assertRaises(ValueError):
                policy.keys('a/{broken}')

    def test_playset(self):
        self.assertNotEqual(scan.playset_slug('EU4大地图'),scan.playset_slug('EU4安本纳尔'))
        self.assertEqual(scan.playset_slug('大地图喵'),'pa7f39d02')
        self.assertNotEqual(scan.playset_slug('generic'),'generic')

    def test_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            name='!AMR_all_monuments_relocatable'
            old=root/'mod'/name
            stage=root/'tmp'/name
            for p in (old,stage):
                p.mkdir(parents=True)
                (p/'AMR_本次来源.txt').touch()
                (p/'descriptor.mod').touch()
                p.with_suffix('.mod').write_text('!AMR')
            (old/'marker').touch()
            rename=os.rename
            def fail(src,dst):
                if src==stage.with_suffix('.mod'):
                    raise PermissionError('locked')
                rename(src,dst)
            with patch.object(os,'rename',fail),self.assertRaises(RuntimeError):
                release.publish(root,[stage])
            self.assertTrue((old/'marker').exists())
            self.assertTrue(old.with_suffix('.mod').exists())

class Integration(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.doc=Path(t.name)
        self.tool=self.doc/'tool'
        src=Path(__file__).resolve().parents[1]
        shutil.copytree(src,self.tool/'src',ignore=shutil.ignore_patterns('tests','__pycache__'))
        self.mods=self.doc/'mod'
        self.mods.mkdir()
        self.gp=self.doc/'game/common/great_projects'
        self.gp.mkdir(parents=True)
        (self.gp/'01_monuments.txt').write_text(SAMPLE)
        self.dlc=self.doc/'dlc_load.json'
        self.dlc.write_text('{"enabled_mods":[]}')
        self.out=self.mods/'!AMR_all_monuments_relocatable'

    def build(self,settings='',args=(),ok=True):
        (self.tool/'config.txt').write_text(f'game={self.doc/"game"}\n'+settings,encoding='utf-8')
        if not args:
            import re
            a=subprocess.run([sys.executable,'-B',str(self.tool/'src/generate.py'),'--preview'],
                         env=dict(os.environ,EU4_DOC_DIR=str(self.doc),PYTHONUTF8='1'),
                         cwd=self.tool,capture_output=True,encoding='utf-8',timeout=30)
            if a.returncode:
                self.assertFalse(ok,a.stderr[-500:])
                return
            m=re.search(r'--confirm-output=[a-f0-9]{64}',a.stdout)
            self.assertIsNotNone(m,a.stdout[-500:])
            args=('--build',m.group())
        r=subprocess.run([sys.executable,'-B',str(self.tool/'src/generate.py'),*args],
                         env=dict(os.environ,EU4_DOC_DIR=str(self.doc),PYTHONUTF8='1'),
                         cwd=self.tool,capture_output=True,encoding='utf-8',timeout=30)
        self.assertEqual(r.returncode==0,ok,(r.stdout+r.stderr)[-900:])

    def test_check(self):
        bak=self.mods/'all_monuments_relocatable_personal_backup'
        bak.mkdir()
        bak.with_suffix('.mod').touch()
        self.build(args=('check','missing.eu4'),ok=False)
        self.assertTrue(bak.exists() and bak.with_suffix('.mod').exists())

    def test_no_packaging(self):
        self.build('package=yes',ok=False)
        self.assertTrue((self.tool/'src/generate.py').exists())
        self.assertFalse(list(self.mods.iterdir()))

    def test_read_only_save(self):
        self.build()
        save=self.doc/'sample.eu4'
        save.write_text('EU4txt\ngreat_projects={\n normal={ province=1 development_tier=1 }\n}\n')
        before={p:p.read_bytes() for p in self.doc.rglob('*') if p.is_file() and self.tool not in p.parents}
        self.build(args=('check',str(save)))
        after={p:p.read_bytes() for p in self.doc.rglob('*') if p.is_file() and self.tool not in p.parents}
        self.assertEqual(before,after)
        self.assertIn('含全部奇观键',(self.tool/'存档体检结果.txt').read_text(encoding='utf-8'))

    def test_preview(self):
        self.build(args=('--preview',))
        self.assertFalse(list(self.mods.iterdir()))

    def test_playset_max_tier(self):
        from amr_decisions import max_tier_decision
        decision=max_tier_decision(['moved_2','Aachen_Cathedral','moved_2'])
        self.assertEqual(decision.count('every_owned_province ='),6)
        for key in ('Aachen_Cathedral','moved_2'):
            self.assertEqual(decision.count('add_great_project_tier = { type = '+key+' '),3)
        self.assertNotIn('province_id',decision)
        self.assertNotIn('hidden_effect',decision)

    def test_disable_max_tier(self):
        self.build('maxtierdec=no')
        for rel in ('decisions','common/decisions'):
            self.assertFalse((self.out/rel/'AMR_max_all_monuments.txt').exists())

    def test_default_and_decisions(self):
        self.build()
        self.assertEqual(list(self.mods.glob('*.mod')),[self.out.with_suffix('.mod')])
        lua=(self.out/'common/defines/zzzz_amr_ai_move.lua').read_text()
        suffixes=('MOVE_FROM_SUBJECT_MODIFIER','CAPITAL_MODIFIER','CAPITAL_BASE','CAPITAL_AREA_MODIFIER')
        self.assertEqual([s for s in lua.splitlines() if s and not s.startswith('--')],
                         ['NDefines.NAI.GREAT_PROJECT_DESIRE_'+k+' = 0' for k in suffixes])
        self.assertTrue(json.loads((self.out/'AMR_manifest.json').read_text(encoding='utf-8'))['ai'])
        self.assertFalse((self.out/'decisions/AMR_upgrade_discount.txt').exists())
        dec=(self.out/'decisions/AMR_max_all_monuments.txt').read_text()
        self.assertEqual(dec.count('add_great_project_tier ='),3)
        self.assertNotIn('add_base_',dec)
        self.assertNotIn('type = any',dec)
        self.assertNotIn('if = {',dec)
        self.assertEqual(dec.count('every_owned_province ='),3)
        for tier, amount in ((0,3),(1,2),(2,1)):
            self.assertIn(
                'every_owned_province = { limit = { '
                f'has_great_project = {{ type = normal tier = {tier} }} '
                f'NOT = {{ has_great_project = {{ type = normal tier = {tier+1} }} }} }} '
                f'add_great_project_tier = {{ type = normal tier = {amount} }} }}',dec)
        self.assertEqual((self.out/'common/decisions/AMR_max_all_monuments.txt').read_text(),dec)
        self.assertNotIn('AMR_max_all_monuments_done',dec)
        self.assertIn('can_be_moved = yes',(self.out/'common/great_projects/01_monuments.txt').read_text())

    def test_aimove_opt_out_after_default(self):
        self.build()
        lua=self.out/'common/defines/zzzz_amr_ai_move.lua'
        self.assertTrue(lua.is_file())
        self.build('aimove=no')
        self.assertFalse(lua.exists())
        self.assertFalse(json.loads((self.out/'AMR_manifest.json').read_text(encoding='utf-8'))['ai'])
        self.assertIn('can_be_moved = yes',(self.out/'common/great_projects/01_monuments.txt').read_text())

    def test_cost(self):
        self.build('buildcost=no\nbuildtime=90')
        text=(self.out/'common/great_projects/01_monuments.txt').read_text()
        self.assertIn('build_cost = 1000',text)
        self.assertIn('months = 12',text)

    def test_auto_and_manual(self):
        (self.gp/'01_monuments.txt').write_text(SAMPLE+SAMPLE.replace('normal','foo_tunnel')+SAMPLE.replace('normal','x_portal'))
        self.build('protect=normal\nexcludeauto=foo_tunnel\naimove=yes')
        manifest=json.loads((self.out/'AMR_manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(set(manifest['protected']),{'normal','x_portal'})
        text=(self.out/'common/great_projects/01_monuments.txt').read_text()
        self.assertEqual(text.count('can_be_moved = no'),2)
        self.assertEqual(text.count('can_be_moved = yes'),1)
        self.assertEqual((self.out/'common/defines/zzzz_amr_ai_move.lua').read_text().count('NDefines.NAI.'),4)

    def test_duplicate_does_not_overwrite(self):
        self.build()
        marker=self.out/'last_success'
        marker.touch()
        (self.gp/'02_monuments.txt').write_text(SAMPLE)
        self.build(ok=False)
        self.assertTrue(marker.exists())
        self.build('deduplicate=yes')
        self.assertEqual(len(list((self.doc/'AMR_backups').rglob('last_success'))),1)
        self.assertEqual((self.out/'common/great_projects/02_monuments.txt').read_text().strip(),'')

    def test_unindented_upgrades_and_cross_file_duplicate(self):
        hook = ''.join('    tier_%d = {\n        on_upgraded = {\nregion = { always = yes }\n        }\n    }\n' % n
                       for n in (1, 2, 3))
        project = '  ' + SAMPLE.rstrip()[:-1] + hook + '}\n'
        original = project.replace('\n', '\r\n').encode('ascii')
        source = self.gp/'00_override.txt'
        source.write_bytes(original)
        self.build(ok=False)
        self.assertFalse(self.out.exists())
        self.build('deduplicate=yes')
        self.assertEqual(source.read_bytes(), original)
        result = (self.out/'common/great_projects'/source.name).read_bytes()
        self.assertIn(hook.replace('\n', '\r\n').encode('ascii'), result)
        self.assertEqual(result.count(b'region ='), 3)
        self.assertEqual(result.count(b'{'), result.count(b'}'))
        self.assertEqual((self.out/'decisions/AMR_max_all_monuments.txt').read_text().count('add_great_project_tier ='), 3)

    def test_same_file_conflict_even_if_shadowed(self):
        (self.gp/'02_other.txt').write_text(SAMPLE + SAMPLE)
        self.build('deduplicate=yes', ok=False)
        self.assertFalse(self.out.exists())

    def test_malformed_source_keeps_previous_output(self):
        self.build()
        marker = self.out/'prior'
        marker.touch()
        for invalid in (SAMPLE + '}', SAMPLE.rstrip()[:-1]):
            (self.gp/'01_monuments.txt').write_text(invalid)
            self.build(ok=False)
            self.assertTrue(marker.exists())

    def test_total_conversion(self):
        gp=self.mods/'world/common/great_projects'
        gp.mkdir(parents=True)
        (gp/'01_monuments.txt').write_text(SAMPLE.replace('normal','other_world'))
        (self.mods/'world.mod').write_text('name="World"\npath="mod/world"\nreplace_path="common/great_projects"\n')
        self.dlc.write_text('{"enabled_mods":["mod/world.mod"]}')
        self.build()
        self.assertFalse((self.out/'common/great_projects/AMR_fill_01_monuments.txt').exists())
        self.assertNotIn('normal',(self.out/'common/great_projects/01_monuments.txt').read_text())
