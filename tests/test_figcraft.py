"""Checks for scripts/figcraft.py (stdlib unittest only).

Unit tests use a fake figcraft-cli written to a temporary folder, so they run anywhere. The integration tests at the
end drive the real FigCraft CLI headless and are skipped when it is not installed.
"""
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'sdd-2'
EXAMPLE = ROOT / 'examples' / 'csv-export'
TEMPLATE = SKILL / 'assets' / 'feature.md'

spec = importlib.util.spec_from_file_location('figcraft', SKILL / 'scripts' / 'figcraft.py')
assert spec is not None and spec.loader is not None
fc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fc)

FRAMES = [("Report / default", 2), ("Report / exporting", 41), ("Report / too many rows", 82),
          ("Report / default / 320", 123), ("Report / too many rows / 320", 150)]
LABELS = {"Report / default": "S1", "Report / exporting": "S1", "Report / too many rows": "S2, F1",
          "Report / default / 320": "S1", "Report / too many rows / 320": "S2, F1"}

# A stand-in for figcraft-cli: info, run (annotation.list, design.audit), export, --version and a tiny MCP server.
FAKE_CLI = r'''#!/usr/bin/env python3
import json, os, sys
state = json.load(open(os.environ["FAKE_FIGCRAFT_STATE"]))
args = sys.argv[1:]
if args == ["--version"]:
    print("figcraft-cli 0.0-fake"); sys.exit(0)
cmd = args[0]
if cmd == "info":
    frames = [{"id": i, "name": n, "type": "FRAME", "width": 100.0, "height": 50.0} for n, i in state["frames"]]
    print(json.dumps({"pages": [{"name": "csv-export", "frames": frames}]})); sys.exit(0)
if cmd == "run":
    script = json.load(open(args[args.index("--no-system-fonts") + 1]))
    for n, step in enumerate(script):
        if step["command"] == "annotation.list":
            result = {"annotations": [{"name": k, "label": v} for k, v in state["labels"].items()]}
        else:
            result = state["audit"]
        print(json.dumps({"command": step["command"], "ok": True, "result": result, "step": n}))
    sys.exit(0)
if cmd == "export":
    open(args[args.index("--out") + 1], "wb").write(b"\x89PNG fake " + args[args.index("--node") + 1].encode())
    sys.exit(0)
if cmd == "mcp":
    for line in sys.stdin:
        msg = json.loads(line)
        if "id" not in msg:
            continue
        if msg["method"] == "initialize":
            result = {"capabilities": {}, "argv": args}
        elif msg["params"]["name"] == "screenshot":
            result = {"content": [{"type": "image", "data": "iVBORw0KGgo=", "mimeType": "image/png"}]}
        elif msg["params"]["name"] == "broken":
            result = {"content": [{"type": "text", "text": "no such layer"}], "isError": True}
        else:
            result = {"content": [{"type": "text", "text": json.dumps({"argv": args, "args": msg["params"]["arguments"]})}]}
        print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}), flush=True)
    sys.exit(0)
sys.exit(2)
'''


def run(argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = fc.main(argv)
    return rc, out.getvalue(), err.getvalue()


class PureTests(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(fc.slug('Report / too many rows / 320'), 'report-too-many-rows-320')
        self.assertEqual(fc.slug('  Ünïcode -- Frame  '), 'n-code-frame')
        self.assertEqual(fc.slug('///'), 'frame')

    def test_template_frame_table_and_design_file(self):
        status, lines = fc.design_section(TEMPLATE.read_text(encoding='utf-8'))
        self.assertEqual(status, 'awaiting approval')
        rows = fc.frame_table(lines)
        self.assertEqual([(r['frame'], r['node']) for r in rows], [(n, str(i)) for n, i in FRAMES])
        self.assertEqual(rows[2]['scenario'], 'S2 (F1)')
        path, line = fc.design_file(lines, Path('/p/sdd/csv-export.md'))
        self.assertEqual(path, Path('/p/sdd/design/csv-export.figcraft'))
        self.assertTrue(line.startswith('**Design file:**'))

    def test_glance_table_without_scenario_column_is_not_the_frame_table(self):
        lines = ['| Frame (design file) | State | What the user sees |', '|---|---|---|', '| `A` | x | y |', '',
                 '| Frame | Node | Scenario |', '|---|---|---|', '| `B` | 7 | S1 |']
        self.assertEqual([r['frame'] for r in fc.frame_table(lines)], ['B'])


class LocateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='figcraft-locate-'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def env(self, **extra):
        return {'PATH': str(self.tmp / 'bin'), 'HOME': str(self.tmp / 'home'), **extra}

    def test_explicit_appimage_runs_its_cli(self):
        image = self.tmp / 'FigCraft-1.0.AppImage'
        image.write_text('')
        self.assertEqual(fc.cli_command(self.env(FIGCRAFT_CLI=str(image))), [str(image), 'cli'])

    def test_explicit_binary_and_missing_file(self):
        binary = self.tmp / 'figcraft-cli'
        binary.write_text('')
        self.assertEqual(fc.cli_command(self.env(FIGCRAFT_CLI=str(binary))), [str(binary)])
        with self.assertRaises(fc.NotFound):
            fc.cli_command(self.env(FIGCRAFT_CLI=str(self.tmp / 'nope')))

    def test_path_then_home_applications(self):
        (self.tmp / 'home' / 'Applications').mkdir(parents=True)
        image = self.tmp / 'home' / 'Applications' / 'figcraft-0.20.0-linux-x86_64.AppImage'
        image.write_text('')
        self.assertEqual(fc.cli_command(self.env()), [str(image), 'cli'])
        (self.tmp / 'bin').mkdir()
        on_path = self.tmp / 'bin' / 'figcraft-cli'
        on_path.write_text('#!/bin/sh\n')
        on_path.chmod(0o755)
        self.assertEqual(fc.cli_command(self.env()), [str(on_path)])

    def test_nothing_found(self):
        with self.assertRaises(fc.NotFound):
            fc.cli_command(self.env())


class ServeTests(unittest.TestCase):
    """The plugin's MCP command: confined to <project>/sdd, or read-only on the project before sdd/ exists."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='figcraft-serve-'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_project_with_sdd_is_the_only_root(self):
        (self.tmp / 'sdd').mkdir()
        argv, note = fc.serve_argv(['figcraft-cli'], {'CLAUDE_PROJECT_DIR': str(self.tmp), 'HOME': str(self.tmp)})
        root = str((self.tmp / 'sdd').resolve())
        self.assertIsNone(note)
        self.assertEqual(argv, ['figcraft-cli', 'mcp', '--headless', '--no-system-fonts',
                                '--automation-read-root', root, '--automation-write-root', root])

    def test_project_without_sdd_writes_only_to_scratch(self):
        data = self.tmp / 'data'
        argv, note = fc.serve_argv(['figcraft-cli'], {'CLAUDE_PROJECT_DIR': str(self.tmp / 'proj'),
                                                      'CLAUDE_PLUGIN_DATA': str(data)})
        scratch = str(data / 'figcraft-scratch')
        self.assertTrue(Path(scratch).is_dir())
        self.assertEqual(argv[argv.index('--automation-write-root') + 1], scratch)
        self.assertIn(str((self.tmp / 'proj').resolve()), argv)
        self.assertFalse((self.tmp / 'proj' / 'sdd').exists())
        self.assertIn('reconnect this MCP server', note)

    def test_unset_plugin_option_is_ignored(self):
        env = {'FIGCRAFT_CLI': '${user_config.figcraft_cli}', 'PATH': str(self.tmp), 'HOME': str(self.tmp)}
        with self.assertRaises(fc.NotFound) as caught:
            fc.cli_command(env)
        self.assertNotIn('user_config', str(caught.exception))


class PluginTests(unittest.TestCase):
    """The repository is a Claude Code plugin and a one-plugin marketplace."""

    def test_manifests(self):
        plugin = json.loads((ROOT / '.claude-plugin' / 'plugin.json').read_text())
        market = json.loads((ROOT / '.claude-plugin' / 'marketplace.json').read_text())
        self.assertEqual(plugin['name'], 'sdd-2')
        self.assertEqual(market['plugins'][0], {**market['plugins'][0], 'name': 'sdd-2', 'source': './'})
        version = re.search(r'^version: "([^"]+)"', (SKILL / 'SKILL.md').read_text(), re.M).group(1)
        self.assertEqual(plugin['version'], version)

    def test_mcp_server_runs_the_bundled_script(self):
        server = json.loads((ROOT / '.mcp.json').read_text())['mcpServers']['figcraft']
        script = server['args'][0].replace('${CLAUDE_PLUGIN_ROOT}', str(ROOT))
        self.assertTrue(Path(script).is_file())
        self.assertEqual(server['args'][1:], ['serve'])
        self.assertEqual(server['env']['FIGCRAFT_CLI'], '${user_config.figcraft_cli}')


class FakeCliTests(unittest.TestCase):
    """Commands against the fake CLI: the page and design checks, export, audit and the MCP session."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='figcraft-fake-'))
        cli = self.tmp / 'figcraft-cli'
        cli.write_text(FAKE_CLI.replace('/usr/bin/env python3', sys.executable, 1), encoding='utf-8')
        cli.chmod(cli.stat().st_mode | stat.S_IXUSR)
        self.state = {'frames': FRAMES, 'labels': dict(LABELS),
                      'audit': {'score': 90, 'counts': {'high': 1, 'medium': 0, 'low': 1}, 'findings': [
                          {'severity': 'high', 'rule': 'color.contrast', 'path': 'Page / Report', 'message': 'Contrast 3:1', 'fixable': True},
                          {'severity': 'low', 'rule': 'type.weight', 'path': 'Page / Title', 'message': 'Heavy'}]}}
        self.state_file = self.tmp / 'state.json'
        self.save_state()
        self.old_env = dict(os.environ)
        os.environ['FIGCRAFT_CLI'] = str(cli)
        os.environ['FAKE_FIGCRAFT_STATE'] = str(self.state_file)
        self.sdd = self.tmp / 'sdd'
        (self.sdd / 'design').mkdir(parents=True)
        (self.sdd / 'design' / 'csv-export.figcraft').write_bytes(b'design v1')
        self.page = self.sdd / 'csv-export.md'
        self.page.write_text(TEMPLATE.read_text(encoding='utf-8'), encoding='utf-8')

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.old_env)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def save_state(self):
        self.state_file.write_text(json.dumps(self.state), encoding='utf-8')

    def approve(self):
        text = self.page.read_text(encoding='utf-8').replace('> status: awaiting approval', '> status: approved')
        self.page.write_text(text, encoding='utf-8')

    def test_check_passes_on_the_template(self):
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 0, out)
        self.assertIn('0 error(s), 0 warning(s)', out)

    def test_check_reports_missing_and_unlisted_frames_and_wrong_nodes(self):
        self.state['frames'] = [f for f in FRAMES if f[0] != 'Report / exporting'] + [('Report / empty', 200)]
        self.state['frames'][0] = ('Report / default', 99)
        self.save_state()
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 1)
        self.assertIn("frame 'Report / exporting' is in the page but not in csv-export.figcraft", out)
        self.assertIn("frame 'Report / default' has node 99 in the design file, the page says 2", out)
        self.assertIn("warning: frame 'Report / empty' is in csv-export.figcraft but not in the page", out)

    def test_check_flags_rows_without_scenario_and_annotation_drift(self):
        text = self.page.read_text(encoding='utf-8').replace('| `Report / exporting` | 41 | 1280 px | S1 |',
                                                             '| `Report / exporting` | 41 | 1280 px | |')
        self.page.write_text(text, encoding='utf-8')
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 1)
        self.assertIn("frame 'Report / exporting' has no scenario", out)
        self.page.write_text(TEMPLATE.read_text(encoding='utf-8'), encoding='utf-8')
        self.state['labels']['Report / too many rows'] = 'S2'
        self.save_state()
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 0)
        self.assertIn("'Report / too many rows' is annotated S2 in the design file but the page says F1, S2", out)

    def test_check_without_design_file(self):
        (self.sdd / 'design' / 'csv-export.figcraft').unlink()
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 1)
        self.assertIn('not found (paths are relative to the page)', out)

    def test_no_ui_page_has_nothing_to_check(self):
        text = self.page.read_text(encoding='utf-8').replace('**Design file:**', '**UI design:** N/A - CLI only. Was:')
        self.page.write_text(text, encoding='utf-8')
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 0)
        self.assertIn('nothing to check', out)

    def test_export_writes_slugged_pngs_and_manifest(self):
        out_dir = self.sdd / 'assets' / 'csv-export' / 'design'
        rc, out, err = run(['export', str(self.sdd / 'design' / 'csv-export.figcraft'), '--out', str(out_dir)])
        self.assertEqual(rc, 0, err)
        manifest = json.loads((out_dir / 'manifest.json').read_text())
        self.assertEqual([f['file'] for f in manifest['frames']], [fc.slug(n) + '.png' for n, _ in FRAMES])
        self.assertEqual(manifest['design_sha256'], fc.sha256(self.sdd / 'design' / 'csv-export.figcraft'))
        self.assertEqual(manifest['figcraft'], 'figcraft-cli 0.0-fake')

    def test_export_refuses_two_frames_with_one_slug(self):
        self.state['frames'] = [('A / b', 1), ('A b', 2)]
        self.save_state()
        rc, _, err = run(['export', str(self.sdd / 'design' / 'csv-export.figcraft'), '--out', str(self.tmp / 'x')])
        self.assertEqual(rc, 1)
        self.assertIn('both export as a-b.png', err)

    def test_approved_check_needs_exports_and_an_unchanged_design(self):
        self.approve()
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 1)
        self.assertIn('manifest.json is missing', out)
        design = self.sdd / 'design' / 'csv-export.figcraft'
        run(['export', str(design), '--out', str(self.sdd / 'assets' / 'csv-export' / 'design')])
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 0, out)
        self.assertIn('does not record the approved sha256', out)
        self.assertIn('is not embedded in the page', out)
        design.write_bytes(b'design v2, edited during the build')
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 1)
        self.assertIn('the design file changed after the approved export', out)

    def test_audit_fails_on_high_findings_only_by_default(self):
        design = str(self.sdd / 'design' / 'csv-export.figcraft')
        rc, out, _ = run(['audit', design])
        self.assertEqual(rc, 1)
        self.assertIn('error: [high color.contrast] Page / Report: Contrast 3:1 (fixable: run design.fix)', out)
        self.assertIn('warning: [low type.weight]', out)
        self.state['audit']['findings'] = self.state['audit']['findings'][1:]
        self.save_state()
        self.assertEqual(run(['audit', design])[0], 0)
        self.assertEqual(run(['audit', design, '--fail-on', 'low'])[0], 1)

    def test_call_runs_steps_in_one_headless_session(self):
        steps = self.tmp / 'steps.json'
        shot = self.tmp / 'shot.png'
        steps.write_text(json.dumps([{'tool': 'create_node', 'args': {'type': 'frame'}},
                                     {'tool': 'screenshot', 'save': str(shot)},
                                     {'tool': 'broken'}, {'tool': 'never_reached'}]), encoding='utf-8')
        rc, out, _ = run(['call', str(steps), '--root', str(self.sdd)])
        self.assertEqual(rc, 1)
        lines = [json.loads(l) for l in out.splitlines()]
        self.assertEqual([(l['tool'], l['ok']) for l in lines], [('create_node', True), ('screenshot', True), ('broken', False)])
        argv = json.loads(lines[0]['text'])['argv']
        self.assertEqual(argv[:3], ['mcp', '--headless', '--no-system-fonts'])
        root = str(self.sdd.resolve())
        self.assertIn(['--automation-read-root', root, '--automation-write-root', root], [argv[3:7]])
        self.assertEqual(shot.read_bytes()[:4], b'\x89PNG')
        rc, out, _ = run(['call', str(steps), '--root', str(self.sdd), '--keep-going'])
        self.assertEqual(len(out.splitlines()), 4)

    def test_call_attach_is_headed(self):
        steps = self.tmp / 'steps.json'
        steps.write_text(json.dumps([{'tool': 'inspect_ui'}]), encoding='utf-8')
        rc, out, _ = run(['call', str(steps), '--attach', '47800'])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(json.loads(out)['text'])['argv'], ['mcp', '--attach', '47800'])

    def test_call_usage_errors(self):
        steps = self.tmp / 'steps.json'
        steps.write_text('{"tool": "x"}', encoding='utf-8')
        self.assertEqual(run(['call', str(steps), '--root', str(self.sdd)])[0], 2)
        steps.write_text('[]', encoding='utf-8')
        self.assertEqual(run(['call', str(steps)])[0], 2)
        self.assertEqual(run(['call', str(steps), '--root', str(self.tmp / 'missing')])[0], 2)

    def test_compare_without_image_prints_the_viewport(self):
        rc, out, _ = run(['compare', str(self.sdd / 'design' / 'csv-export.figcraft'), '--frame', 'Report / default'])
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith('viewport: 100x50'))
        rc, _, err = run(['compare', str(self.sdd / 'design' / 'csv-export.figcraft'), '--frame', 'Nope'])
        self.assertEqual(rc, 1)
        self.assertIn("no top-level frame named 'Nope'", err)

    def test_mcp_config_prints_a_confined_headless_server(self):
        rc, out, _ = run(['mcp-config', '--root', str(self.sdd)])
        self.assertEqual(rc, 0)
        self.assertTrue(out.startswith('claude mcp add figcraft -- '))
        self.assertIn('mcp --headless --no-system-fonts --automation-read-root', out)
        config = json.loads(run(['mcp-config', '--root', str(self.sdd), '--host', 'json'])[1])
        self.assertIn('--automation-write-root', config['mcpServers']['figcraft']['args'])

    def test_missing_cli_exits_3(self):
        os.environ['FIGCRAFT_CLI'] = str(self.tmp / 'gone')
        rc, _, err = run(['locate'])
        self.assertEqual(rc, 3)
        self.assertIn('is not a file', err)


def real_cli():
    try:
        return fc.cli_command()
    except fc.NotFound:
        return None


@unittest.skipUnless(real_cli(), 'FigCraft CLI not installed (set FIGCRAFT_CLI or put figcraft-cli on PATH)')
class RealFigCraftTests(unittest.TestCase):
    """End to end with the installed FigCraft: build the example design headless, export it, check the page."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix='figcraft-real-'))
        cls.sdd = cls.tmp / 'sdd'
        (cls.sdd / 'design').mkdir(parents=True)
        cwd = os.getcwd()
        os.chdir(cls.tmp)  # the steps use paths relative to where the server runs
        try:
            cls.rc, cls.out, cls.err = run(['call', str(EXAMPLE / 'design-steps.json'), '--root', str(cls.sdd)])
        finally:
            os.chdir(cwd)
        cls.design = cls.sdd / 'design' / 'csv-export.figcraft'

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_build_audit_export_check_compare(self):
        self.assertEqual(self.rc, 0, self.out[-2000:] + self.err)
        self.assertTrue(self.design.is_file())
        rc, out, _ = run(['audit', str(self.design), '--fail-on', 'low'])
        self.assertEqual(rc, 0, out)
        exports = self.sdd / 'assets' / 'csv-export' / 'design'
        rc, _, err = run(['export', str(self.design), '--out', str(exports)])
        self.assertEqual(rc, 0, err)
        names = sorted(p.name for p in exports.glob('*.png'))
        self.assertEqual(names, sorted(fc.slug(n) + '.png' for n, _ in FRAMES))
        # The committed example page, approved, checked against this fresh build and export.
        page_text = (EXAMPLE / 'sdd' / 'csv-export.md').read_text(encoding='utf-8')
        page = self.sdd / 'csv-export.md'
        page.write_text(page_text, encoding='utf-8')
        rc, out, _ = run(['check', str(page)])
        self.assertEqual(rc, 0, out)
        rc, out, _ = run(['compare', str(self.design), '--frame', 'Report / too many rows',
                          '--image', str(exports / 'report-too-many-rows.png')])
        self.assertEqual(rc, 0, out)
        rc, out, _ = run(['compare', str(self.design), '--frame', 'Report / too many rows',
                          '--image', str(exports / 'report-default.png')])
        self.assertEqual(rc, 1, out)
        self.assertIn('Message / row limit', out)

    def test_plugin_serve_speaks_mcp(self):
        env = {**os.environ, 'CLAUDE_PROJECT_DIR': str(self.tmp)}
        session = fc.Session([sys.executable, str(SKILL / 'scripts' / 'figcraft.py'), 'serve'], env=env)
        try:
            tools = [t['name'] for t in session.request('tools/list', {})['tools']]
            saved = session.call('save_file', {'path': str(self.tmp / 'escape.figcraft')})
        finally:
            session.close()
        self.assertIn('create_node', tools)
        self.assertTrue(saved.get('isError'))
        self.assertIn('outside the folders that may be written', fc.split_result(saved)[0])

    def test_sandbox_refuses_writes_outside_the_root(self):
        steps = self.tmp / 'escape.json'
        steps.write_text(json.dumps([{'tool': 'save_file', 'args': {'path': str(self.tmp / 'outside.figcraft')}}]))
        rc, out, _ = run(['call', str(steps), '--root', str(self.sdd)])
        self.assertEqual(rc, 1)
        self.assertIn('outside the folders that may be written', out)


if __name__ == '__main__':
    unittest.main()
