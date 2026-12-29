"""Structural regressions. Fixtures are synthetic and contain no mod assets."""
import tempfile
import unittest
from pathlib import Path

import amr_testenv
from amr_blocks import brace_close, depth_profile, find_blocks, is_monument, strip_comment_braces
from amr_check import top_blocks, sub_block
from amr_saves import take_block


class ProjectBlocks(unittest.TestCase):
    def test_root_only(self):
        text = '  a = {\ntype=monument\non_upgraded={\nregion={\nregion={}\n}\n}\n} b={type=canal}'
        self.assertEqual([name for name, *_ in find_blocks(text)], ['a', 'b'])
        blocks = top_blocks(text)
        self.assertEqual([is_monument(block) for _, block in blocks], [True, False])
        self.assertIsNone(sub_block(blocks[0][1], 'region'))
        self.assertTrue(sub_block(blocks[0][1], 'on_upgraded').startswith('{\nregion'))

    def test_own_type_only(self):
        self.assertFalse(is_monument('{\nlimit={\ntype = monument\n}\ntype = canal\n}'))
        self.assertFalse(is_monument('{\n# type = monument\ntext="type=monument"\n}'))
        self.assertTrue(is_monument('{ type #x\n = monument #y\n}'))

    def test_bom_offsets_and_same_line(self):
        for bom in ('\ufeff', '\xef\xbb\xbf', ''):
            text = bom + 'one.a # }\r\n = \r\n{ nested={} } 2-b={}'
            keys = find_blocks(text)
            self.assertEqual([t[0] for t in keys], ['one.a', '2-b'])
            self.assertEqual(keys[0][1], len(bom))
            self.assertLess(keys[0][3], keys[1][1])
            for key, start, bo, bc in keys:
                self.assertTrue(text.startswith(key, start))
                self.assertEqual(text[bo] + text[bc], '{}')
                self.assertEqual(brace_close(text, bo), bc)

    def test_quoted_braces_and_escapes(self):
        text = 's = "fake={}" a={ name="abc \\" # }\nfake={ \\\\" # }}\n} # {'
        self.assertEqual([k for k, *_ in find_blocks(text)], ['a'])
        self.assertEqual(depth_profile(text), (0, 0))
        self.assertEqual(strip_comment_braces(text), (text.replace('# }}', '# ))').replace('# {', '# ('), 3))

    def test_unbalanced_source(self):
        self.assertEqual(find_blocks('bad={ x={} # }')[0][-1], -1)
        self.assertEqual(depth_profile('}a={'), (0, -1))
        with self.assertRaises(ValueError):
            find_blocks('a={} } b={')

    def test_rescue_preserves_header_without_neighbour(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, 'projects.txt')
            path.write_bytes(b'prev={} name =\n{ type=monument }\n')
            self.assertEqual(take_block(path, 'name'), 'name =\n{ type=monument }\n')
