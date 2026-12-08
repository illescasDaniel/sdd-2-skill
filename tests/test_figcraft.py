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
import zipfile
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
        elif msg["params"]["name"] == "make":
            result = {"content": [{"type": "text", "text": json.dumps({"id": 42})}]}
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
        self.assertEqual([(r['frame'], r['node']) for r in rows], [(n, '') for n, _ in FRAMES])
        self.assertEqual(rows[2]['scenario'], 'S2 (F1)')
        path, line = fc.design_file(lines, Path('/p/sdd/csv-export.md'))
        self.assertEqual(path, Path('/p/sdd/design/csv-export.figcraft'))
        self.assertTrue(line.startswith('**Design file:**'))

    def test_glance_table_without_scenario_column_is_not_the_frame_table(self):
        lines = ['| Frame (design file) | State | What the user sees |', '|---|---|---|', '| `A` | x | y |', '',
                 '| Frame | Node | Scenario |', '|---|---|---|', '| `B` | 7 | S1 |']
        self.assertEqual([r['frame'] for r in fc.frame_table(lines)], ['B'])


def figcraft_zip(path, document, branch=None, base=None, head=None, images=()):
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('document.json', document)
        for name in images:
            z.writestr('images/' + name, b'png ' + name.encode())
        if branch:
            z.writestr('branches/index.json', json.dumps({'branches': [branch]}))
            z.writestr('branches/%s/base.json' % branch['id'], base)
            z.writestr('branches/%s/head.json' % branch['id'], head)


class ProposalTests(unittest.TestCase):
    """The proposal file format (a design plus one FigCraft branch), checked on hand-made zips."""


    def test_node_find_resolves_to_the_one_exact_name(self):
        names = {2: 'Report / default', 39: 'Report / default / 320'}

        class Session:
            def call(self, tool, args):
                return {'content': [{'type': 'text', 'text': json.dumps({'name': names[args['id']]})}]}
        step = {'tool': 'run_command', 'args': {'command': 'node.find', 'params': {'name': 'Report / default'}}}
        self.assertEqual(fc.exact_match(Session(), step, [2, 39]), 2)
        self.assertEqual(fc.exact_match(Session(), step, [39]), 39)
        step['args']['params']['name'] = 'Report'
        self.assertIsNone(fc.exact_match(Session(), step, [2, 39]))
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='figcraft-proposal-'))
        self.base = json.dumps({"format": "figcraft", "version": 1, "pages": [1],
                                "nodes": {"1": {"id": 1, "type": "page"}, "2": {"id": 2, "name": "Home"}}}).encode()
        head = json.loads(self.base)
        head["nodes"]["8589934593"] = {"id": 8589934593, "name": "Export"}
        self.head = json.dumps(head).encode()
        self.branch = {'id': 'b1', 'name': 'csv-export', 'state': 'active', 'client': 2,
                       'baseImages': [], 'headImages': ['img1']}
        self.proposal = self.tmp / 'sdd' / 'design' / 'csv-export.figcraft'
        self.proposal.parent.mkdir(parents=True)
        figcraft_zip(self.proposal, self.base, self.branch, self.base, self.head, images=['img1'])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_active_branch(self):
        items = fc.read_zip(self.proposal)
        self.assertEqual(fc.active_branch(items)['id'], 'b1')
        self.assertIsNone(fc.active_branch({'document.json': self.base}))
        two = dict(items)
        two['branches/index.json'] = json.dumps({'branches': [self.branch, {**self.branch, 'id': 'b2'}]}).encode()
        with self.assertRaisesRegex(ValueError, '2 active branches'):
            fc.active_branch(two)
        merged = dict(items)
        merged['branches/index.json'] = json.dumps({'branches': [{**self.branch, 'state': 'merged'}]}).encode()
        self.assertIsNone(fc.active_branch(merged))
        del items['branches/b1/head.json']
        with self.assertRaisesRegex(ValueError, 'no head.json'):
            fc.active_branch(items)

    def test_not_a_figcraft_zip(self):
        bad = self.tmp / 'bad.figcraft'
        bad.write_bytes(b'plain')
        with self.assertRaisesRegex(ValueError, 'not a FigCraft 0.20 file'):
            fc.read_zip(bad)

    def test_design_view_reads_the_branch_head_with_its_images(self):
        with fc.design_view(self.proposal) as view:
            self.assertNotEqual(view, self.proposal)
            with zipfile.ZipFile(view) as z:
                self.assertEqual(z.read('document.json'), self.head)
                self.assertIn('images/img1', z.namelist())
            kept = view
        self.assertFalse(kept.exists())
        plain = self.tmp / 'main.figcraft'
        figcraft_zip(plain, self.base)
        with fc.design_view(plain) as view:
            self.assertEqual(view, plain)

    def test_main_side_edits_are_detected_but_saving_noise_is_not(self):
        items = fc.read_zip(self.proposal)
        noisy = json.loads(self.base)
        noisy.update(name='renamed', fonts=[{'family': 'Inter'}])
        items['document.json'] = json.dumps(noisy).encode()
        self.assertFalse(fc.main_side_edited(items, self.branch))
        items['document.json'] = self.head
        self.assertTrue(fc.main_side_edited(items, self.branch))

    def test_client_numbers_keep_node_ids_json_safe(self):
        clients = {fc.client_for('feature-%d' % i, 'b%d' % i) for i in range(500)}
        self.assertTrue(all(2 <= c <= fc.MAX_CLIENT for c in clients))
        self.assertLess((fc.MAX_CLIENT << 32) + 2 ** 32 - 1, 2 ** 53)
        self.assertGreater(len(clients), 490)
        self.assertEqual(fc.client_for('a', 'b'), fc.client_for('a', 'b'))

    def test_changed_frames(self):
        base = {'nodes': {'1': {'id': 1, 'type': 'page', 'children': [2, 5]}, '2': {'id': 2, 'children': [3]},
                          '3': {'id': 3, 'text': 'a'}, '5': {'id': 5, 'children': []}}}
        head = json.loads(json.dumps(base))
        head['nodes']['3']['text'] = 'b'  # a layer inside frame 2 changed
        head['nodes']['1']['children'].append(9)
        head['nodes']['9'] = {'id': 9}  # a new frame
        items = {'branches/b1/base.json': json.dumps(base).encode(), 'branches/b1/head.json': json.dumps(head).encode()}
        self.assertEqual(fc.changed_frames(items, {'id': 'b1'}), {2, 9})

    def test_step_ids(self):
        self.assertEqual(fc.with_ids({'id': '$0', 'ids': ['$1', 'x'], 'n': '$12a'}, {0: 7, 1: 8}),
                         {'id': 7, 'ids': [8, 'x'], 'n': '$12a'})
        with self.assertRaisesRegex(KeyError, 'step 3 returned no id'):
            fc.with_ids({'id': '$3'}, {})

    def test_merge_without_main_design_makes_the_branch_the_main_design(self):
        rc, out, _ = run(['merge', str(self.proposal)])
        self.assertEqual(rc, 0, out)
        main = self.proposal.parent.parent / 'design.figcraft'
        items = fc.read_zip(main)
        self.assertEqual(items['document.json'], self.head)
        self.assertIn('images/img1', items)
        self.assertFalse(any(n.startswith('branches/') for n in items))
        self.assertTrue(json.loads(out.splitlines()[-1])['created'])

    def test_merge_refuses_main_side_edits_and_reports_an_already_merged_proposal(self):
        main = self.proposal.parent.parent / 'design.figcraft'
        figcraft_zip(main, self.head)
        rc, out, _ = run(['merge', str(self.proposal)])
        self.assertEqual(rc, 0)
        self.assertIn('looks merged', out)
        edited = self.tmp / 'edited.figcraft'
        figcraft_zip(edited, self.head, self.branch, self.base, self.head)
        rc, _, err = run(['merge', str(edited), '--main', str(main)])
        self.assertEqual(rc, 1)
        self.assertIn('main side', err)

    def test_merge_refuses_colliding_node_ids(self):
        main = self.proposal.parent.parent / 'design.figcraft'
        other = json.loads(self.base)
        other['nodes']['8589934593'] = {'id': 8589934593, 'name': 'Other'}
        other['nodes']['3'] = {'id': 3, 'name': 'Third'}
        head = json.loads(self.head)
        head['nodes']['9'] = {'id': 9, 'name': 'New'}
        clash = self.tmp / 'clash.figcraft'
        figcraft_zip(clash, self.base, self.branch, self.base, json.dumps(head).encode())
        figcraft_zip(main, json.dumps(other).encode())
        rc, _, err = run(['merge', str(clash), '--main', str(main)])
        self.assertEqual(rc, 1)
        self.assertIn('node ids 8589934593', err)

    def test_merge_and_propose_usage(self):
        self.assertEqual(run(['merge', str(self.proposal), '--resolve', 'nope'])[0], 0)  # no main: no conflicts
        main = self.proposal.parent.parent / 'design.figcraft'
        figcraft_zip(main, self.base)
        self.assertEqual(run(['merge', str(self.proposal), '--resolve', 'k=left'])[0], 2)
        self.assertEqual(run(['propose', 'Not A Slug', '--sdd', str(self.tmp / 'sdd')])[0], 2)
        self.assertEqual(run(['propose', 'csv-export', '--sdd', str(self.tmp / 'sdd')])[0], 1)  # exists
        plain = self.tmp / 'plain.figcraft'
        figcraft_zip(plain, self.base)
        self.assertEqual(run(['merge', str(plain)])[0], 1)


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
        for skill in (SKILL, SKILL.parent / 'minis'):
            text = (skill / 'SKILL.md').read_text()
            with self.subTest(skill=skill.name):
                self.assertEqual(re.findall(r'^\s*version: "([^"]+)"', text, re.M), [plugin['version']])
                description = re.search(r"^description: '([^']+)'", text, re.M).group(1)
                self.assertLessEqual(len(description), 200)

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
        # The Node column is optional; add one so the node check runs.
        text = self.page.read_text(encoding='utf-8')
        text = text.replace('| Frame | Change | Viewport | Scenario |\n|---|---|---|---|',
                            '| Frame | Node | Viewport | Scenario |\n|---|---|---|---|')
        text = text.replace('| `Report / default` | changed: Export CSV button |', '| `Report / default` | 2 |')
        self.page.write_text(text, encoding='utf-8')
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 1)
        self.assertIn("frame 'Report / exporting' is in the page but not in csv-export.figcraft", out)
        self.assertIn("frame 'Report / default' has node 99 in the design file, the page says 2", out)
        self.assertIn("warning: frame 'Report / empty' is in csv-export.figcraft but not in the page", out)

    def test_check_flags_rows_without_scenario_and_annotation_drift(self):
        text = self.page.read_text(encoding='utf-8').replace('| `Report / exporting` | new | 1280 px | S1 |',
                                                             '| `Report / exporting` | new | 1280 px | |')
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

    def test_mini_page_gets_the_same_design_checks(self):
        """A sdd-kind: mini page (skills/minis) names its proposal and frame table like a full page, so the design
        checks that keep sdd/design.figcraft current apply to it unchanged, before and after approval."""
        self.state['frames'] = [('Share / default', 2), ('Share / copied', 41), ('Share / copy failed', 82)]
        self.state['labels'] = {'Share / default': 'S1', 'Share / copied': 'S1', 'Share / copy failed': 'S2, F1'}
        self.save_state()
        design = self.sdd / 'design' / 'copy-share-link.figcraft'
        design.write_bytes(b'mini design v1')
        page = self.sdd / 'copy-share-link.md'
        page.write_text((SKILL.parent / 'minis' / 'assets' / 'change.md').read_text(encoding='utf-8'), encoding='utf-8')
        rc, out, _ = run(['check', str(page)])
        self.assertEqual(rc, 0, out)
        self.assertIn('0 error(s), 0 warning(s)', out)
        self.state['labels']['Share / copied'] = 'S9'
        self.save_state()
        rc, out, _ = run(['check', str(page)])
        self.assertNotEqual(out.count('S9'), 0, out)
        self.state['labels']['Share / copied'] = 'S1'
        self.save_state()
        page.write_text(page.read_text(encoding='utf-8').replace('> status: awaiting approval', '> status: approved'),
                        encoding='utf-8')
        rc, out, _ = run(['check', str(page)])
        self.assertEqual(rc, 1)
        self.assertIn('manifest.json is missing', out)
        run(['export', str(design), '--out', str(self.sdd / 'assets' / 'copy-share-link' / 'design')])
        rc, out, _ = run(['check', str(page)])
        self.assertEqual(rc, 0, out)
        design.write_bytes(b'mini design v2, edited during the build')
        rc, out, _ = run(['check', str(page)])
        self.assertEqual(rc, 1)
        self.assertIn('the design file changed after the approved export', out)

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

    def test_call_branch_opens_the_proposal_branch_and_fills_step_ids(self):
        proposal = self.sdd / 'design' / 'p.figcraft'
        base = json.dumps({'nodes': {}, 'pages': []}).encode()
        figcraft_zip(proposal, base, {'id': 'b9', 'name': 'p', 'state': 'active'}, base, base)
        steps = self.tmp / 'steps.json'
        steps.write_text(json.dumps([{'tool': 'make'}, {'tool': 'annotate', 'args': {'id': '$0'}},
                                     {'tool': 'annotate', 'args': {'id': '$5'}}]), encoding='utf-8')
        rc, out, _ = run(['call', str(steps), '--root', str(self.sdd), '--branch', str(proposal), '--keep-going'])
        lines = [json.loads(l) for l in out.splitlines()]
        self.assertEqual([l['step'] for l in lines], [-2, -1, 0, 1, 2])
        self.assertEqual(json.loads(lines[0]['text'])['args'], {'path': str(proposal.resolve())})
        self.assertEqual(json.loads(lines[1]['text'])['args'], {'command': 'branch.open', 'params': {'id': 'b9'}})
        self.assertEqual(json.loads(lines[3]['text'])['args'], {'id': 42})
        self.assertFalse(lines[4]['ok'])
        self.assertIn('step 5 returned no id', lines[4]['text'])
        self.assertEqual(rc, 1)
        plain = self.sdd / 'design' / 'plain.figcraft'
        figcraft_zip(plain, base)
        self.assertEqual(run(['call', str(steps), '--root', str(self.sdd), '--branch', str(plain)])[0], 2)

    def test_check_reads_the_proposal_branch_and_flags_main_side_edits(self):
        design = self.sdd / 'design' / 'csv-export.figcraft'
        base = json.dumps({'nodes': {}, 'pages': []}).encode()
        head = json.dumps({'nodes': {'5': {'id': 5}}, 'pages': []}).encode()
        branch = {'id': 'b1', 'name': 'csv-export', 'state': 'active'}
        figcraft_zip(design, base, branch, base, head)
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 0, out)
        figcraft_zip(design, head, branch, base, head)
        rc, out, _ = run(['check', str(self.page)])
        self.assertEqual(rc, 1)
        self.assertIn("edits landed on the main design side, not on branch 'csv-export'", out)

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
    """End to end with the installed FigCraft: build the example's main design, propose the feature on a branch,
    export it, check the page, then merge proposals into the main design."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix='figcraft-real-'))
        cls.sdd = cls.tmp / 'sdd'
        (cls.sdd / 'design').mkdir(parents=True)
        cls.design = cls.sdd / 'design' / 'csv-export.figcraft'
        cls.main = cls.sdd / 'design.figcraft'
        with cls.cwd(cls.tmp):  # the steps use paths relative to where the server runs
            cls.app = run(['call', str(EXAMPLE / 'app-steps.json'), '--root', str(cls.sdd)])
            cls.proposed = run(['propose', 'csv-export', '--sdd', str(cls.sdd)])
            cls.rc, cls.out, cls.err = run(['call', str(EXAMPLE / 'design-steps.json'), '--root', str(cls.sdd),
                                            '--branch', str(cls.design)])

    @staticmethod
    @contextlib.contextmanager
    def cwd(path):
        old = os.getcwd()
        os.chdir(path)
        try:
            yield
        finally:
            os.chdir(old)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def steps(self, name, steps):
        path = self.tmp / name
        path.write_text(json.dumps(steps), encoding='utf-8')
        return str(path)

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

    def test_merge_into_main_and_resolve_a_conflict(self):
        self.assertEqual(self.app[0], 0, self.app[1][-1000:])
        self.assertEqual(self.proposed[0], 0, self.proposed[2])
        work = self.tmp / 'merge'
        shutil.copytree(self.sdd, work / 'sdd')
        main, design = work / 'sdd' / 'design.figcraft', work / 'sdd' / 'design' / 'csv-export.figcraft'
        before = main.read_bytes()
        rc, out, err = run(['merge', str(design), '--dry-run'])
        self.assertEqual(rc, 0, out + err)
        self.assertIn("proposal: added frame 'Report / exporting'", out)
        self.assertEqual(main.read_bytes(), before)
        rc, out, err = run(['merge', str(design)])
        self.assertEqual(rc, 0, out + err)
        self.assertNotIn('branches/index.json', zipfile.ZipFile(main).namelist())
        rc, out, err = run(['merge', str(design)])
        self.assertEqual(rc, 0, err)
        self.assertIn('looks merged', out + err)
        # Two features proposed from the merged main both retitle the report: the second merge conflicts.
        title = {'tool': 'run_command', 'args': {'command': 'node.find', 'params': {'name': 'Title', 'root': '$0'}}}
        frame = {'tool': 'run_command', 'args': {'command': 'node.find',
                                                 'params': {'name': 'Report / default', 'type': 'frame'}}}
        with self.cwd(work):
            for feature, text in (('rename', 'Sales'), ('help-page', 'Sales report and help')):
                rc, _, err = run(['propose', feature])
                self.assertEqual(rc, 0, err)
                retitle = {'tool': 'run_command', 'args': {'command': 'node.set', 'params': {
                    'ids': ['$1'], 'props': {'characters': text}}}}
                save = {'tool': 'save_file', 'args': {'path': 'sdd/design/%s.figcraft' % feature}}
                note = {'tool': 'create_node', 'args': {'type': 'frame', 'name': 'Note / ' + feature,
                                                        'x': 0, 'y': 3000, 'width': 200, 'height': 100}}
                rc, out, err = run(['call', self.steps(feature + '.json', [frame, title, retitle, note, save]),
                                    '--root', 'sdd', '--branch', 'sdd/design/%s.figcraft' % feature])
                self.assertEqual(rc, 0, out + err)
        rc, out, err = run(['merge', str(work / 'sdd' / 'design' / 'rename.figcraft')])
        self.assertEqual(rc, 0, out + err)
        help_page = str(work / 'sdd' / 'design' / 'help-page.figcraft')
        rc, out, err = run(['merge', help_page])
        self.assertEqual(rc, 1, out + err)
        self.assertIn('Ask the user which side wins', out + err)
        key = re.search(r'(\d+/\w+)', out[out.index('conflict'):]).group(1)
        rc, out, err = run(['merge', help_page, '--resolve', key + '=branch'])
        self.assertEqual(rc, 0, out + err)
        # The resolved side won, and every merged feature's other changes are still in the main design.
        find = lambda **params: {'tool': 'run_command', 'args': {'command': 'node.find', 'params': params}}
        probe = [{'tool': 'open_file', 'args': {'path': 'sdd/design.figcraft'}},
                 find(name='Title', text='Sales report and help'), find(name='Note / rename'),
                 find(name='Note / help-page'), find(name='Report / exporting', type='frame'),
                 find(name='Button / Export CSV')]
        with self.cwd(work):
            rc, out, err = run(['call', self.steps('probe.json', probe), '--root', 'sdd'])
        self.assertEqual(rc, 0, out + err)
        totals = [json.loads(json.loads(line)['text'])['total'] for line in out.splitlines()[1:]]
        self.assertEqual(totals, [1, 1, 1, 1, 5])

    def test_proposal_ignores_findings_the_main_design_already_had(self):
        work = self.tmp / 'legacy'
        (work / 'sdd').mkdir(parents=True)
        app = json.loads((EXAMPLE / 'app-steps.json').read_text(encoding='utf-8'))
        app = [step for step in app if step['args'].get('command') != 'design.fix']
        app.insert(2, {'tool': 'create_node', 'args': {
            'type': 'frame', 'name': 'Legacy / settings', 'x': 0, 'y': 2000, 'width': 400, 'height': 300,
            'props': {'layout': 'vertical', 'padding': 13, 'gap': 7, 'fill': '#FFFFFF'},
            'children': [{'type': 'text', 'name': 'Label', 'text': 'Old settings',
                          'props': {'fontFamily': 'Inter', 'fontSize': 13, 'fill': '#999999'}}]}})
        with self.cwd(work):
            self.assertEqual(run(['call', self.steps('legacy-app.json', app), '--root', 'sdd'])[0], 0)
            self.assertEqual(run(['propose', 'csv-export'])[0], 0)
            rc, out, err = run(['call', str(EXAMPLE / 'design-steps.json'), '--root', 'sdd',
                                '--branch', 'sdd/design/csv-export.figcraft'])
            self.assertEqual(rc, 0, out + err)
        design = work / 'sdd' / 'design' / 'csv-export.figcraft'
        self.assertNotIn('Legacy / settings', self.frame_names(design))
        self.assertIn('Report / default', self.frame_names(design))
        rc, out, _ = run(['audit', str(design), '--fail-on', 'low'])
        self.assertEqual(rc, 0, out)
        rc, out, _ = run(['audit', str(design), '--all'])
        self.assertEqual(rc, 1, out)
        self.assertIn('Legacy / settings', out)

    def frame_names(self, design):
        items = fc.read_zip(design)
        branch = fc.active_branch(items, design)
        nodes = json.loads(items['branches/%s/head.json' % branch['id']])['nodes']
        nodes = nodes.values() if isinstance(nodes, dict) else nodes
        return {n.get('name') for n in nodes if int(n['id']) in fc.changed_frames(items, branch)}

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
