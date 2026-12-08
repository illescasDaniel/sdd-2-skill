"""Seeded faults: break the approved example page one way at a time and check that the checks refuse it.

A check that passes a clean page proves little; these tests prove that `md_view.py --check` and
`figcraft.py check` fail on the faults they exist to catch. Each case starts from a fresh copy of
examples/csv-export/sdd, which passes both checks unmodified.
"""

import contextlib
import importlib.util
import io
import re
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'skills' / 'sdd-2' / 'scripts'
EXAMPLE = ROOT / 'examples' / 'csv-export' / 'sdd'
sys.path.insert(0, str(SCRIPTS))


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + '.py'))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


md = load('md_view')
fc = load('figcraft')


def in_tab(tab, old, new):
    """Replace text inside one '## Tab' section only."""
    def mutate(text):
        start = text.index('\n## %s' % tab)
        end = text.find('\n## ', start + 1)
        end = len(text) if end < 0 else end
        section = text[start:end]
        assert old in section, (tab, old)
        return text[:start] + section.replace(old, new) + text[end:]
    return mutate


def drop_lines(pattern):
    def mutate(text):
        kept = [line for line in text.split('\n') if not re.match(pattern, line)]
        assert len(kept) < len(text.split('\n')), pattern
        return '\n'.join(kept)
    return mutate


def replace(old, new):
    def mutate(text):
        assert old in text, old
        return text.replace(old, new)
    return mutate


# (name, mutation of the page text, expected error)
PAGE_FAULTS = [
    ('scenario missing from Spec', drop_lines(r'^(\| S2 \(F1\) \||- \*\*S2 \(F1\)\.\*\*)'),
     'mirror: scenario S2 is used in Design but not defined in Spec'),
    ('failure missing from Spec', in_tab('Spec', 'F1', 'F7'),
     'mirror: failure F1 is in Design but not in Spec'),
    ('open question at approval', replace('#### Open questions\n', '#### Open questions\n\n**Q2.** Zip large files?\n'),
     'Design is approved but an open question remains'),
    ('Spec not approved with Design', in_tab('Spec', '> status: approved', '> status: awaiting approval'),
     "Design is approved but Spec is 'awaiting approval'"),
    ('no approval row', drop_lines(r'^\| Proposal \| 2026-'),
     'Design is approved but the Approvals tab has no row for it'),
    ('unknown value left in an approved tab', in_tab('Spec', 'at most 50 000 rows', 'at most {{row limit}} rows'),
     'Spec: unknown value {{row limit}} in an approved tab'),
    ('TODO in an approved tab', in_tab('Architecture', '#### Interfaces and ownership\n', '#### Interfaces and ownership\n\nTODO\n'),
     'Architecture is approved but still has TODO/TBD text'),
    ('exports not embedded', drop_lines(r'^!\[.*\]\(assets/csv-export/design/'),
     'Design is approved but embeds no exported frame'),
    ('remote image', replace('#### Current system\n', '#### Current system\n\n![logo](https://example.com/logo.png)\n'),
     'a remote asset loads from the network'),
]


class CopiedExample:
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='seeded-'))
        shutil.copytree(EXAMPLE, self.tmp / 'sdd')
        self.page = self.tmp / 'sdd' / 'csv-export.md'
        self.clean = self.page.read_text(encoding='utf-8')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)



class SeededFaultTests(CopiedExample, unittest.TestCase):
    def lint(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = md.check(self.page, self.page.read_text(encoding='utf-8'))
        return rc, out.getvalue()

    def test_the_unbroken_example_passes(self):
        rc, out = self.lint()
        self.assertEqual(rc, 0, out)
        self.assertIn('0 error(s), 0 warning(s)', out)

    def test_each_page_fault_fails_the_lint(self):
        for name, mutate, expected in PAGE_FAULTS:
            with self.subTest(name):
                self.page.write_text(mutate(self.clean), encoding='utf-8')
                rc, out = self.lint()
                self.assertEqual(rc, 1, out)
                self.assertIn('error: ' + expected, out)


def real_cli():
    try:
        return fc.cli_command()
    except fc.NotFound:
        return None


@unittest.skipUnless(real_cli(), 'FigCraft CLI not installed (set FIGCRAFT_CLI or put figcraft-cli on PATH)')
class SeededDesignFaultTests(CopiedExample, unittest.TestCase):
    """The same idea for `figcraft.py check`: the page against the proposal file and the approved exports."""

    def design_check(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = fc.main(['check', str(self.page)])
        return rc, out.getvalue() + err.getvalue()

    def exports(self):
        return self.tmp / 'sdd' / 'assets' / 'csv-export' / 'design'

    def test_the_unbroken_example_passes_the_design_check(self):
        rc, out = self.design_check()
        self.assertEqual(rc, 0, out)
        self.assertIn('0 error(s), 0 warning(s)', out)

    def test_each_design_fault_fails_the_check(self):
        def png_edited():
            png = self.exports() / 'report-exporting.png'
            png.write_bytes(png.read_bytes() + b'\0')

        def design_edited():
            with zipfile.ZipFile(self.tmp / 'sdd' / 'design' / 'csv-export.figcraft', 'a') as design:
                design.writestr('notes.txt', 'edited after approval')

        faults = [
            ('frame renamed on the page', replace('| `Report / exporting` | new |', '| `Report / exported` | new |'), None,
             "frame 'Report / exported' is in the page but not in csv-export.figcraft"),
            ('frame without a scenario', replace('| `Report / exporting` | new | 1280 px | S1 |',
                                                 '| `Report / exporting` | new | 1280 px | |'), None,
             "frame 'Report / exporting' has no scenario"),
            ('export deleted', None, lambda: (self.exports() / 'report-exporting.png').unlink(),
             "Design is approved but frame 'Report / exporting' has no export"),
            ('export edited after approval', None, png_edited,
             'export report-exporting.png changed after approval'),
            ('design edited after approval', None, design_edited,
             'the design file changed after the approved export'),
            ('manifest deleted', None, lambda: (self.exports() / 'manifest.json').unlink(),
             'manifest.json is missing'),
        ]
        for name, mutate, act, expected in faults:
            with self.subTest(name):
                shutil.rmtree(self.tmp / 'sdd')
                shutil.copytree(EXAMPLE, self.tmp / 'sdd')
                if mutate:
                    self.page.write_text(mutate(self.clean), encoding='utf-8')
                if act:
                    act()
                rc, out = self.design_check()
                self.assertEqual(rc, 1, out)
                self.assertIn(expected, out)


if __name__ == '__main__':
    unittest.main()
