"""Offline checks for the experimental Markdown feature renderer, lint and Mermaid helper (stdlib unittest only)."""
import base64
import contextlib
import importlib.util
import io
import os
import re
import shutil
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'sdd-2'
MD_VIEW = SKILL / 'scripts' / 'md_view.py'
MERMAID_CHECK = SKILL / 'scripts' / 'mermaid_check.py'
TEMPLATE = SKILL / 'assets' / 'feature.md'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sys.path.insert(0, str(SKILL / 'scripts'))  # md_view imports its renderer from the same folder
import md_lint as lint  # noqa: E402
import md_render as render  # noqa: E402
md = load('md_view', MD_VIEW)
mermaid_check = load('mermaid_check', MERMAID_CHECK)


def make_project(tmp: Path, md_text: Optional[str] = None) -> Path:
    """A sdd/ folder with the template (or given text) as csv-export.md."""
    sdd = tmp / 'sdd'
    (sdd / 'assets' / 'csv-export' / 'design').mkdir(parents=True, exist_ok=True)
    (sdd / 'assets' / 'csv-export' / 'design' / 'report-default.png').write_bytes(b'\x89PNG\r\n\x1a\nfake')
    page = sdd / 'csv-export.md'
    page.write_text(md_text if md_text is not None else TEMPLATE.read_text(encoding='utf-8'), encoding='utf-8')
    return page


GATE = '**Gate:** Reply **approved** to start the unattended build'


def approved_template() -> str:
    """The template as it looks after the one approval: all three proposal tabs approved, nothing open, one approval row."""
    text = TEMPLATE.read_text(encoding='utf-8')
    text = text.replace('> status: awaiting approval', '> status: approved')
    text = text.replace('**Q1.** Include hidden columns? Options: visible only (recommended) or all columns.', 'None.')
    text = text.replace('#### Current system', '![Report / default](assets/csv-export/design/report-default.png)\n\n#### Current system')
    return text.replace('| (none yet) | | | |', '| Proposal | 2026-12-07 | Design, Spec, Architecture | "approved" |')


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = md.main(argv)
        except SystemExit as exc:  # pragma: no cover - argparse-style exits are not used
            rc = exc.code
    return rc, out.getvalue(), err.getvalue()


class LintTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='md-view-test-'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def check(self, text=None):
        page = make_project(self.tmp, text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = md.check(page, page.read_text(encoding='utf-8'))
        return rc, out.getvalue()

    def test_template_passes_with_its_assets(self):
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertIn('0 error(s)', out)

    def test_missing_gate_is_an_error(self):
        text = TEMPLATE.read_text(encoding='utf-8').replace(GATE, 'Reply approved to start the unattended build')
        rc, out = self.check(text)
        self.assertEqual(rc, 1)
        self.assertIn('exactly one', out)

    def test_only_design_and_verify_carry_a_gate(self):
        text = TEMPLATE.read_text(encoding='utf-8')
        two = text.replace('Test approach: unit tests', '**Gate:** one.\n\n**Gate:** two.\n\nTest approach: unit tests', 1)
        rc, out = self.check(two)
        self.assertEqual(rc, 1)
        self.assertIn('Architecture: the At a glance has 2', out)
        rc, out = self.check(text.replace('Test approach: unit tests', '**Gate:** one.\n\nTest approach: unit tests', 1))
        self.assertEqual(rc, 0, out)

    def test_missing_tab_is_an_error(self):
        text = TEMPLATE.read_text(encoding='utf-8').split('## Build')[0]
        rc, out = self.check(text)
        self.assertEqual(rc, 1)
        self.assertIn('required tab Build is missing', out)

    def test_missing_status_and_remote_image_are_errors(self):
        text = TEMPLATE.read_text(encoding='utf-8').replace('> status: awaiting approval', '')
        text += '\n![remote](https://example.com/x.png)\n'
        rc, out = self.check(text)
        self.assertEqual(rc, 1)
        self.assertIn('no status line', out)
        self.assertIn('remote asset', out)

    def test_missing_local_image_is_an_error(self):
        text = TEMPLATE.read_text(encoding='utf-8') + '\n![gone](assets/csv-export/missing.png)\n'
        rc, out = self.check(text)
        self.assertEqual(rc, 1)
        self.assertIn('missing.png not found', out)

    def test_script_is_an_error_but_inside_code_is_not(self):
        text = TEMPLATE.read_text(encoding='utf-8')
        rc, _ = self.check(text + '\n<script>alert(1)</script>\n')
        self.assertEqual(rc, 1)
        rc, out = self.check(text + '\n```html\n<script>alert(1)</script>\n```\n')
        self.assertEqual(rc, 0, out)


class RenderTests(unittest.TestCase):
    def test_lists_nest_and_tables_render(self):
        html = render.md_to_html(['- one', '  - nested', '- two', '', '| A | B |', '|---|---|', '| 1 | 2 |'])
        self.assertIn('<ul><li>one<ul><li>nested</li></ul></li><li>two</li></ul>', html)
        self.assertIn('<th>A</th>', html)
        self.assertIn('<td>2</td>', html)

    def test_text_is_escaped_but_allowed_inline_tags_pass(self):
        html = render.md_to_html(['a <b>bold</b> & <script>x</script> `code <tag>` **strong**'])
        self.assertIn('<b>bold</b>', html)
        self.assertIn('&amp;', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('<code>code &lt;tag&gt;</code>', html)
        self.assertIn('<strong>strong</strong>', html)

    def test_raw_svg_block_passes_through(self):
        svg = ['<svg class="dg" viewBox="0 0 10 10"><rect class="n" x="0" y="0" width="5" height="5"/></svg>']
        self.assertIn(svg[0], render.md_to_html(svg))

    def test_gate_paragraph_gets_its_class(self):
        self.assertIn('class="note gate"', render.md_to_html(['**Gate:** Reply **approved**.']))

    def test_markdown_view_replaces_visuals_and_keeps_details_text(self):
        lines = ['Intro.', '', '<svg viewBox="0 0 1 1"></svg>', '', '<details class="questions" open>',
                 '<summary>Open questions</summary>', '', '**Q1.** Scope?', '', '</details>']
        text = "\n".join(render.strip_raw_html(lines))
        self.assertIn('Visual: open the page', text)
        self.assertIn('Open questions', text)
        self.assertIn('**Q1.** Scope?', text)
        self.assertNotIn('<svg', text)


class AssetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='md-asset-test-'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_local_png_is_embedded_as_data_uri(self):
        png = self.tmp / 'a.png'
        png.write_bytes(b'\x89PNG\r\n\x1a\nfake')
        out = render.embed_assets('<img alt="x" src="a.png">', self.tmp)
        expected = base64.b64encode(png.read_bytes()).decode('ascii')
        self.assertIn('src="data:image/png;base64,%s"' % expected, out)

    def test_remote_and_data_sources_are_left_alone(self):
        html = '<img src="https://example.com/a.png"><img src="data:image/png;base64,AAAA">'
        self.assertEqual(render.embed_assets(html, self.tmp), html)

    def test_missing_image_raises(self):
        with self.assertRaises(ValueError):
            render.embed_assets('<img src="nope.png">', self.tmp)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='md-cli-test-'))
        self.page = make_project(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_html_fragment_has_glance_details_and_source(self):
        rc, out, _ = run_cli([str(self.page), 'design'])
        self.assertEqual(rc, 0)
        self.assertIn('<style>', out)
        self.assertIn('<section class="glance">', out)
        self.assertIn('<details class="report">', out)
        self.assertIn('chip wait', out)

    def test_over_limit_html_is_glance_only_with_a_warning(self):
        text = self.page.read_text(encoding='utf-8')
        self.assertIn('### Detailed report', text)
        self.page.write_text(text.replace('### Detailed report', '### Detailed report\n\n' + 'word ' * 4000 + '\n', 1),
                             encoding='utf-8')
        rc, out, err = run_cli([str(self.page), 'design'])
        self.assertEqual(rc, 0)
        self.assertIn('<section class="glance">', out)
        self.assertNotIn('<details class="report">', out)
        self.assertLessEqual(len(out.encode('utf-8')), 12000)
        self.assertIn('emitted the glance only', err)

    def test_md_format_is_glance_only(self):
        rc, out, err = run_cli([str(self.page), 'design', '--format', 'md'])
        self.assertEqual(rc, 0)
        self.assertIn('only for a host with no HTML renderer at all', err)
        self.assertNotIn('only for a host', out)
        self.assertIn('**Design tab: awaiting approval**', out)
        self.assertNotIn('<details', out)
        self.assertIn(GATE, out)
        self.assertNotIn('<svg', out)

    def test_out_writes_a_file(self):
        target = self.tmp / 'out.html'
        rc, out, err = run_cli([str(self.page), 'design', '--out', str(target)])
        self.assertEqual(rc, 0)
        self.assertTrue(target.is_file())
        self.assertEqual(out.strip(), str(target.resolve()))
        self.assertIn('mcp__visualize__show_widget', err)
        self.assertIn('writing the file is not rendering', err)

    def test_usage_and_tab_errors(self):
        self.assertEqual(run_cli([])[0], 2)
        rc, _, err = run_cli([str(self.page), 'nonsense'])
        self.assertEqual(rc, 1)
        self.assertIn('unknown tab', err)


class DiagramTests(unittest.TestCase):
    def test_mermaid_fence_renders_as_labelled_source(self):
        html = render.md_to_html(['```mermaid', 'flowchart TD', '  A[<b>x</b>] --> B', '```'])
        self.assertIn('<figure class="mermaid-src">', html)
        self.assertIn('flowchart TD', html)
        self.assertIn('&lt;b&gt;x&lt;/b&gt;', html)  # source is escaped, never executed as markup

    def test_mermaid_script_only_when_a_diagram_is_present(self):
        tab = {'status': 'awaiting approval', 'glance': ['```mermaid', 'flowchart TD', '  A --> B', '```'], 'report': None}
        out = render.html_fragment('T', 'p.md', 'design', tab, Path('.'))
        self.assertEqual(out.count('<script type="module">'), 1)
        self.assertIn('esm.sh/mermaid@11', out)
        self.assertIn('securityLevel: "strict"', out)
        self.assertIn('<pre><code>flowchart TD', out)  # the source stays, so a blocked script still shows it
        plain = render.html_fragment('T', 'p.md', 'design', {'status': 'x', 'glance': ['hello'], 'report': None}, Path('.'))
        self.assertNotIn('<script', plain)

    @unittest.skipUnless(shutil.which('node'), 'Node is not installed')
    def test_mermaid_script_is_valid_javascript(self):
        # a raw newline inside a JS string once slipped in through a Python escape and silently disabled the drawing
        body = render.MERMAID_SCRIPT.split('<script type="module">')[1].split('</script>')[0]
        path = Path(tempfile.mkdtemp(prefix='mermaid-js-')) / 'draw.mjs'
        path.write_text(body, encoding='utf-8')
        done = subprocess.run(['node', '--check', str(path)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_other_fences_stay_plain_code(self):
        html = render.md_to_html(['```python', 'print(1)', '```'])
        self.assertNotIn('mermaid-src', html)
        self.assertIn('<pre><code>print(1)</code></pre>', html)

    def test_blocks_are_found_with_their_line_numbers(self):
        lines = ['a', '```mermaid', 'sequenceDiagram', '```', '```py', 'x', '```', '~~~mermaid', 'erDiagram', '~~~']
        self.assertEqual(render.mermaid_blocks(lines), [(2, 'sequenceDiagram'), (8, 'erDiagram')])

    def test_diagram_type_skips_comments_and_config(self):
        self.assertEqual(render.mermaid_type('%% note\n\nflowchart LR\n A-->B'), 'flowchart')
        self.assertEqual(render.mermaid_type('---\ntitle: T\n---\nstateDiagram-v2\n [*]-->A'), 'stateDiagram-v2')
        self.assertIsNone(render.mermaid_type('hello world'))
        self.assertIsNone(render.mermaid_type('---\ntitle: never closed\nflowchart LR'))


class ProposalLintTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='md-proposal-test-'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def check(self, text):
        page = make_project(self.tmp, text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = md.check(page, page.read_text(encoding='utf-8'))
        return rc, out.getvalue()

    def test_bad_mermaid_blocks_are_errors(self):
        base = TEMPLATE.read_text(encoding='utf-8')
        rc, out = self.check(base + '\n```mermaid\n```\n')
        self.assertEqual(rc, 1)
        self.assertIn('is empty', out)
        rc, out = self.check(base + '\n```mermaid\nnot a diagram\n```\n')
        self.assertEqual(rc, 1)
        self.assertIn('does not start with a diagram type', out)

    def test_design_without_diagram_or_design_file_line_warns(self):
        text = TEMPLATE.read_text(encoding='utf-8')
        text = text.replace('```mermaid', '```text', 1)
        text = text.replace('**Design file:**', 'Design file:')
        rc, out = self.check(text)
        self.assertEqual(rc, 0, out)
        self.assertIn('no diagram', out)
        self.assertIn("no '**Design file:**' line", out)

    def test_ui_design_na_line_satisfies_the_lint(self):
        text = re.sub(r'^\*\*Design file:\*\*.*$', '**UI design:** N/A - no screens change; `<x>`',
                      TEMPLATE.read_text(encoding='utf-8'), count=1, flags=re.MULTILINE)
        self.assertNotIn('**Design file:**', text)
        rc, out = self.check(text)
        self.assertNotIn('Design file', out)

    def test_failure_missing_from_spec_warns_before_approval_and_errors_after(self):
        text = TEMPLATE.read_text(encoding='utf-8').replace('States each path reaches', 'F7 is a new failure. States each path reaches')
        self.assertIn('F7 is a new failure', text)
        rc, out = self.check(text)
        self.assertEqual(rc, 0, out)
        self.assertIn('warning: mirror: failure F7 is in Design but not in Spec', out)
        approved = approved_template().replace('States each path reaches', 'F7 is a new failure. States each path reaches')
        rc, out = self.check(approved)
        self.assertEqual(rc, 1)
        self.assertIn('error: mirror: failure F7', out)

    def test_scenario_used_downstream_must_exist_in_spec(self):
        text = TEMPLATE.read_text(encoding='utf-8').replace('Order: `build_csv` tests', 'Covers S9. Order: `build_csv` tests')
        rc, out = self.check(text)
        self.assertIn('scenario S9 is used in Architecture but not defined in Spec', out)

    def test_approved_template_is_clean(self):
        rc, out = self.check(approved_template())
        self.assertEqual(rc, 0, out)

    def test_approval_with_an_open_question_is_an_error(self):
        text = approved_template().replace('#### Open questions\n\nNone.', '#### Open questions\n\n**Q1.** Include hidden columns?')
        rc, out = self.check(text)
        self.assertEqual(rc, 1)
        self.assertIn('open question remains', out)

    def test_approval_needs_the_exported_frames(self):
        text = approved_template().replace('![Report / default](assets/csv-export/design/report-default.png)', '')
        rc, out = self.check(text)
        self.assertEqual(rc, 1)
        self.assertIn('embeds no exported frame', out)

    def test_design_scenarios_must_exist_in_spec(self):
        text = TEMPLATE.read_text(encoding='utf-8').replace('| `Report / exporting` | new | 1280 px | S1 |',
                                                             '| `Report / exporting` | new | 1280 px | S9 |')
        rc, out = self.check(text)
        self.assertEqual(rc, 0, out)
        self.assertIn('scenario S9 is used in Design but not defined in Spec', out)
        rc, out = self.check(approved_template().replace('| new | 1280 px | S1 |', '| new | 1280 px | S9 |', 1))
        self.assertEqual(rc, 1)

    def test_approval_needs_all_three_tabs_and_a_row(self):
        text = approved_template().replace('## Spec\n\n> status: approved', '## Spec\n\n> status: awaiting approval')
        rc, out = self.check(text)
        self.assertEqual(rc, 1)
        self.assertIn("Spec is 'awaiting approval'", out)
        rc, out = self.check(approved_template().replace('| Proposal | 2026-12-07 | Design, Spec, Architecture | "approved" |', '| (none yet) | | | |'))
        self.assertEqual(rc, 1)
        self.assertIn('no row for it', out)


    def test_only_lines_that_start_with_an_id_define_a_scenario(self):
        spec = '| S1 | Given\n- **S2 (F1, F3).** Given\n#### S4 (F2) Export\n**S5.** x\n| `Report` | S9 (F8) | test'
        self.assertEqual(lint.defined_scenarios(spec), {'S1', 'S2', 'S4', 'S5', 'F1', 'F2', 'F3'})

    def test_vague_spec_words_need_a_measure(self):
        anchor = 'and no file is created |'
        text = TEMPLATE.read_text(encoding='utf-8')
        self.assertIn(anchor, text)
        rc, out = self.check(text.replace(anchor, anchor + '\n\nThe export is fast and scalable.', 1))
        self.assertEqual(rc, 0, out)
        self.assertIn("Spec: 'fast' has no measure", out)
        rc, out = self.check(text.replace(anchor, anchor + '\n\nThe export is fast: under 2 s for 50 000 rows.', 1))
        self.assertNotIn('has no measure', out)
        rc, out = self.check(text.replace(anchor, anchor + '\n\nThe toast says "Export was fast" and `fast_path()` runs.', 1))
        self.assertNotIn('has no measure', out)

    def test_placeholders_block_the_approval(self):
        anchor = 'and no file is created |'
        rc, out = self.check(TEMPLATE.read_text(encoding='utf-8').replace(anchor, anchor + '\n\nThe limit is {{max rows}}.', 1))
        self.assertEqual(rc, 0, out)
        self.assertIn('warning: Spec: unknown value {{max rows}}; settle it', out)
        rc, out = self.check(approved_template().replace(anchor, anchor + '\n\nThe limit is {{max rows}}.', 1))
        self.assertEqual(rc, 1)
        self.assertIn('error: Spec: unknown value {{max rows}} in an approved tab', out)


MINI_TEMPLATE = ROOT / 'skills' / 'minis' / 'assets' / 'change.md'


def approved_mini() -> str:
    """The mini template after its one approval: Design and Spec approved, nothing open, a frame embedded, one row."""
    text = MINI_TEMPLATE.read_text(encoding='utf-8').replace('> status: awaiting approval', '> status: approved')
    text = re.sub(r'\*\*Q1\.\*\*[^\n]*', 'None.', text)
    text = text.replace('Current system:', '![Report / default](assets/csv-export/design/report-default.png)\n\nCurrent system:')
    return text.replace('| (none yet) | | | |', '| Proposal | 2026-12-08 | Design, Spec | "approved" |')


class MiniPageTests(unittest.TestCase):
    """`sdd-kind: mini` pages (the sdd-2:minis skill): Design, Spec, Verify and Approvals, 1 to 7 checks."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='md-mini-test-'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def check(self, text=None):
        page = make_project(self.tmp, MINI_TEMPLATE.read_text(encoding='utf-8') if text is None else text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = md.check(page, page.read_text(encoding='utf-8'))
        return rc, out.getvalue()

    def test_template_is_clean_without_architecture_or_build(self):
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertIn('0 error(s), 0 warning(s)', out)

    def test_approved_template_is_clean(self):
        rc, out = self.check(approved_mini())
        self.assertEqual(rc, 0, out)

    def test_the_same_page_as_full_kind_misses_architecture_and_build(self):
        rc, out = self.check(MINI_TEMPLATE.read_text(encoding='utf-8').replace('sdd-kind: mini\n', ''))
        self.assertEqual(rc, 1)
        self.assertIn('required tab Architecture is missing', out)
        self.assertIn('required tab Build is missing', out)

    def test_mini_still_needs_verify_and_approvals(self):
        text = MINI_TEMPLATE.read_text(encoding='utf-8')
        rc, out = self.check(text[:text.index('## Verify')])
        self.assertEqual(rc, 1)
        self.assertIn('required tab Verify is missing', out)
        self.assertIn('required tab Approvals is missing', out)

    def test_unknown_kind_is_an_error(self):
        rc, out = self.check(MINI_TEMPLATE.read_text(encoding='utf-8').replace('sdd-kind: mini', 'sdd-kind: tiny'))
        self.assertEqual(rc, 1)
        self.assertIn("sdd-kind 'tiny' is not one of full, mini", out)

    def test_size_check_line_warns_before_approval_and_errors_after(self):
        drop = lambda t: re.sub(r'\*\*Size check:\*\*[^\n]*\n', '', t)
        rc, out = self.check(drop(MINI_TEMPLATE.read_text(encoding='utf-8')))
        self.assertEqual(rc, 0, out)
        self.assertIn("warning: mini: the Design At a glance has no '**Size check:** ...' line", out)
        rc, out = self.check(drop(approved_mini()))
        self.assertEqual(rc, 1)
        self.assertIn("error: mini: the Design At a glance has no '**Size check:** ...' line", out)

    def test_more_than_seven_checks_suggests_sdd_2(self):
        extra = ''.join('| S%d | Given x, when y, then z |\n' % i for i in range(4, 10))
        text = MINI_TEMPLATE.read_text(encoding='utf-8').replace('focus stays on the button |\n', 'focus stays on the button |\n' + extra, 1)
        rc, out = self.check(text)
        self.assertEqual(rc, 0, out)
        self.assertIn('Spec defines 9 acceptance checks (more than 7)', out)

    def test_no_checks_is_an_error_once_approved(self):
        text = re.sub(r'^\| S\d[^\n]*\n', '', approved_mini(), flags=re.M)
        text = re.sub(r'\bS\d\b(?: \(F1\))?', '-', text)
        rc, out = self.check(text)
        self.assertEqual(rc, 1)
        self.assertIn('Spec defines no acceptance check', out)

    def test_approval_covers_design_and_spec(self):
        text = approved_mini().replace('## Spec\n\n> status: approved', '## Spec\n\n> status: awaiting approval')
        rc, out = self.check(text)
        self.assertEqual(rc, 1)
        self.assertIn("Spec is 'awaiting approval': the one approval covers Design and Spec", out)

    def test_promoted_page_with_architecture_needs_it_approved(self):
        arch = '## Architecture\n\n> status: awaiting approval\n\n### At a glance\n\nPlan.\n\n### Detailed report\n\nNone.\n\n'
        text = approved_mini().replace('## Verify', arch + '## Verify')
        rc, out = self.check(text)
        self.assertEqual(rc, 1)
        self.assertIn("Architecture is 'awaiting approval'", out)

    def test_proposal_view_has_two_glances_and_one_gate(self):
        page = make_project(self.tmp, MINI_TEMPLATE.read_text(encoding='utf-8'))
        rc, out, _ = run_cli([str(page), 'proposal'])
        self.assertEqual(rc, 0)
        self.assertEqual(out.count('<section class="glance">'), 2)
        self.assertIn('Mini proposal: design and spec', out)
        self.assertNotIn('<span class="tabname">Architecture</span>', out)
        self.assertEqual(out.count('class="note gate"'), 1)
        self.assertLessEqual(len(out.encode('utf-8')), 12000)
        rc, out, _ = run_cli([str(page), 'proposal', '--format', 'md'])
        self.assertEqual(rc, 0)
        self.assertIn('**Mini proposal: design and spec**', out)
        self.assertEqual(out.count('**Gate:**'), 1)


class ProposalViewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='md-proposal-view-test-'))
        self.page = make_project(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_html_view_has_three_glances_and_one_gate_at_the_end(self):
        rc, out, _ = run_cli([str(self.page), 'proposal'])
        self.assertEqual(rc, 0)
        self.assertEqual(out.count('<section class="glance">'), 3)
        for name in ('Design', 'Spec', 'Architecture'):
            self.assertIn('<span class="tabname">%s</span>' % name, out)
        self.assertEqual(out.count('class="note gate"'), 1)
        self.assertGreater(out.index('class="note gate"'), out.rindex('<section class="glance">'))
        self.assertNotIn('<details class="report">', out)
        self.assertIn('mermaid-src', out)
        self.assertEqual(out.count('<script type="module">'), 1)
        self.assertLessEqual(len(out.encode('utf-8')), 12000)

    def test_md_view_has_the_three_glances_and_the_gate(self):
        rc, out, err = run_cli([str(self.page), 'proposal', '--format', 'md'])
        self.assertEqual(rc, 0)
        self.assertIn('only for a host with no HTML renderer at all', err)
        self.assertEqual(out.count('**Gate:**'), 1)
        self.assertIn('## Spec (awaiting approval)', out)
        self.assertIn('```mermaid', out)

    def test_out_writes_a_file_and_reminds_about_the_renderer(self):
        target = self.tmp / 'proposal.html'
        rc, out, err = run_cli([str(self.page), 'proposal', '--out', str(target)])
        self.assertEqual(rc, 0)
        self.assertTrue(target.is_file())
        self.assertIn('writing the file is not rendering', err)

    def test_over_the_cap_fails_and_names_the_way_out(self):
        text = self.page.read_text(encoding='utf-8').replace('### At a glance', '### At a glance\n\n' + 'word ' * 4000 + '\n', 1)
        self.page.write_text(text, encoding='utf-8')
        rc, out, err = run_cli([str(self.page), 'proposal'])
        self.assertEqual(rc, 1)
        self.assertEqual(out, '')
        self.assertIn('render the tabs one at a time', err)

    def test_missing_tab_is_reported(self):
        text = self.page.read_text(encoding='utf-8').replace('## Spec', '## Specification')
        self.page.write_text(text, encoding='utf-8')
        rc, _, err = run_cli([str(self.page), 'proposal'])
        self.assertEqual(rc, 1)
        self.assertIn("## Spec", err)


class MermaidCheckTests(unittest.TestCase):
    """mermaid_check.py against a stand-in mmdc, so the tests need no Node and no browser."""
    FAKE_MMDC = ('#!/usr/bin/env python3\n'
                 'import sys\n'
                 'a = sys.argv\n'
                 'src = open(a[a.index("-i") + 1]).read()\n'
                 'if "BROKEN" in src:\n'
                 '    sys.stderr.write("Parse error on line 2\\n")\n'
                 '    sys.exit(1)\n'
                 'open(a[a.index("-o") + 1], "w").write("<svg/>")\n')

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='mermaid-check-test-'))
        self.page = make_project(self.tmp)
        self.bin = self.tmp / 'bin'
        self.bin.mkdir()
        self.old_path = os.environ['PATH']

    def tearDown(self):
        os.environ['PATH'] = self.old_path
        shutil.rmtree(self.tmp, ignore_errors=True)

    def install_fake(self):
        fake = self.bin / 'mmdc'
        fake.write_text(self.FAKE_MMDC, encoding='utf-8')
        fake.chmod(0o755)
        os.environ['PATH'] = str(self.bin) + os.pathsep + self.old_path

    def run_check(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = mermaid_check.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_missing_mmdc_is_exit_3_with_a_limitation_message(self):
        os.environ['PATH'] = str(self.bin)  # an empty folder: no mmdc anywhere
        rc, _, err = self.run_check([str(self.page)])
        self.assertEqual(rc, 3)
        self.assertIn('NOT checked', err)

    def test_every_block_is_parsed_and_svgs_are_written(self):
        self.install_fake()
        target = self.tmp / 'svg'
        rc, out, _ = self.run_check([str(self.page), '--out-dir', str(target)])
        self.assertEqual(rc, 0, out)
        self.assertIn('2 diagram(s), 0 failed', out)
        self.assertTrue((target / 'csv-export-1.svg').is_file())
        self.assertTrue((target / 'csv-export-2.svg').is_file())

    def test_a_parse_error_names_the_block_and_line(self):
        self.install_fake()
        text = self.page.read_text(encoding='utf-8') + '\n```mermaid\nflowchart TD\n  BROKEN\n```\n'
        self.page.write_text(text, encoding='utf-8')
        rc, out, _ = self.run_check([str(self.page)])
        self.assertEqual(rc, 1)
        self.assertIn('block 3', out)
        self.assertIn('Parse error', out)
        self.assertIn('1 failed', out)

    def test_usage_errors(self):
        self.assertEqual(self.run_check([])[0], 2)
        self.assertEqual(self.run_check([str(self.page), '--out-dir'])[0], 2)
        self.assertEqual(self.run_check([str(self.tmp / 'nope.md')])[0], 1)

    @unittest.skipUnless(shutil.which('mmdc'), 'Mermaid CLI is not installed')
    def test_real_mmdc_parses_the_template(self):
        os.environ['PATH'] = self.old_path
        rc, out, _ = self.run_check([str(self.page)])
        self.assertEqual(rc, 0, out)


class HostRuleTests(unittest.TestCase):
    """A host with an HTML renderer must get the HTML view; the rule must survive any rewording."""
    RULE = ('a host with an HTML renderer (Claude desktop, T3 Code, Codex) always gets the HTML view, never Markdown. '
            'Check ToolSearch and the host instructions before deciding a host has none, call the renderer, and use '
            '`--format md` only on a host with no HTML renderer at all or after the renderer returned an error that '
            'you quote in chat.')

    @staticmethod
    def flat(path):
        return re.sub(r'\s+', ' ', path.read_text(encoding='utf-8'))

    def test_rule_is_in_every_doc_that_covers_rendering(self):
        for rel in ('SKILL.md', 'references/workflow.md', 'references/markdown-page.md'):
            with self.subTest(doc=rel):
                self.assertIn(self.RULE, self.flat(SKILL / rel))

    def test_gate_ends_with_a_render_call(self):
        text = self.flat(SKILL / 'SKILL.md')
        self.assertIn('Writing the `--out` file is not rendering', text)
        self.assertIn('a gate that ends with only a generated file and no render call', text)
        for renderer in ('mcp__visualize__show_widget', 'html_render', 'visualize{"path":"ABSOLUTE_PATH"}'):
            self.assertIn(renderer, text)

    def test_mini_skill_keeps_the_rule_and_its_paths_resolve(self):
        mini = ROOT / 'skills' / 'minis'
        text = self.flat(mini / 'SKILL.md')
        self.assertIn(self.RULE, text)
        self.assertIn('Writing the `--out` file is not rendering'.lower(), text.lower())
        for doc in (mini / 'SKILL.md', mini / 'agents' / 'checker.md'):
            for rel in re.findall(r'<sdd-2>/([\w./-]+\.(?:py|md))', doc.read_text(encoding='utf-8')):
                with self.subTest(doc=doc.name, path=rel):
                    self.assertTrue((SKILL / rel).is_file(), rel)
            for rel in re.findall(r'\]\(([^)#\s]+\.md)\)', doc.read_text(encoding='utf-8')):
                with self.subTest(doc=doc.name, link=rel):
                    self.assertTrue((doc.parent / rel).is_file(), rel)

    def test_markdown_is_never_called_a_fallback(self):
        for path in [*SKILL.rglob('*.md'), *SKILL.rglob('*.py'), ROOT / 'README.md', ROOT / 'docs' / 'guide.md']:
            with self.subTest(path=path.name):
                self.assertNotIn('markdown fallback', self.flat(path).lower())


if __name__ == '__main__':
    unittest.main()
