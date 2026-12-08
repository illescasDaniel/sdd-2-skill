# SkillEvaluator Validation Report

**Status:** ✅ PASSED
**Publication status:** ⚠️ INCOMPLETE
**Profile:** default
**Policy digest:** `sha256:64a069b8853f7123049a675d6853ef8d8b424792bb9a2a5157a73ec312f38ed4`
**Quality config:** packaged, `sha256:8cfcde6986c5657b9722d0faa3b1f7596cb1bda51c1d5412ce166611cb2808b6`, min score 70
**Generated:** December 08, 2026 at 11:58 AM UTC

## Summary

| Metric | Value |
|--------|-------|
| Validator Results | 13 |
| Validators Run | 13 |
| ✅ Passed | 13 |
| ❌ Failed | 0 |
| ⚠️ Incomplete | 0 |
| Total Issues | 18 unique findings (8 medium) / 18 occurrences / 18 raw records; 1 warning without a finding |
| Duplicate Occurrences Reconciled | 0 |

## Finding Reconciliation

| Finding ID | Severity | Finding | Occurrences | Validators |
|------------|----------|---------|-------------|------------|
| `SEF-183f3a3b5f7971fb6d74` | MEDIUM | Dangerous Code Execution: subprocess.run(cmd, capture&#95;output=True, text=True, timeout=TIMEOUT&#95;SECONDS, check=False) | 1 | Security Scan |
| `SEF-1aa40b07dca1fca1ed69` | MEDIUM | Excessive Agency: no approval | 1 | Security Scan |
| `SEF-4b11bd87749441625c4e` | MEDIUM | Data Flow: subprocess.run(cli + args, capture&#95;output=True, text=True, timeout=TIMEOUT) | 1 | Security Scan |
| `SEF-77d0404d860ffb41f996` | MEDIUM | Dangerous Code Execution: subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", env=env) | 1 | Security Scan |
| `SEF-7a80666cb125c819a191` | MEDIUM | Dangerous Code Execution: subprocess.run(cli + args, capture&#95;output=True, text=True, timeout=TIMEOUT) | 1 | Security Scan |
| `SEF-7beca94fdb9eca30a6a8` | MEDIUM | Dangerous Code Execution: subprocess.run(argv, check=False) | 1 | Security Scan |
| `SEF-8eadca64e6aba0816f8c` | MEDIUM | Skill not in standard location (skills/ or team-skills/) | 1 | Schema &amp; Repository Governance |
| `SEF-c49c1147df19e388a493` | MEDIUM | Excessive Agency: without verification | 1 | Security Scan |
| `SEF-14cdc6553b6554d8e65f` | LOW | Frontmatter field(s) outside the agentskills.io spec: permissions, version; agent harnesses do not pass them to the model | 1 | Schema &amp; Repository Governance |
| `SEF-3fce282e021a9a1c53ba` | LOW | md&#95;view.py contains magic numbers | 1 | SCRIPT&#95;LINT |
| ... | | *8 more unique findings* | | |

## Quality Score

| Skill | Score | Grade | Type | Correctness | Discoverability | Reliability | Efficiency |
|-------|-------|-------|------|-------------|-----------------|-------------|------------|
| sdd-2 | 100.0 | A | hybrid | 100.0 | 100.0 | 100.0 | 100.0 |

## Results

### ✅ Schema & Repository Governance
*Validate SKILL.md frontmatter and repository structure*

- [OK] **manifest_exists**: Found skill manifest: SKILL.md
- [OK] **frontmatter_valid**: Valid frontmatter for skill 'sdd-2'
- [OK] **naming_convention**: Folder name 'sdd-2' follows kebab-case convention
- [OK] **line_count**: SKILL.md within line limit (122/500)
- [OK] **body_heading**: Body contains a top-level heading
- [OK] **body_recommended_section**: Found recommended section: '## Instructions' (or '## Usage')
- [OK] **body_recommended_section**: Found recommended section: '## Examples'
- [OK] **optional_files**: Found optional supporting files: agents, assets, references, scripts
- [OK] **name_consistency**: Directory name matches frontmatter: 'sdd-2'
- [OK] **author_format**: Valid author format: Daniel Illescas Romero <illescas.daniel@protonmail.com>

**Non-blocking findings: 2**

| Severity | Issue | Location |
|----------|-------|----------|
| [MED] MEDIUM | Skill not in standard location (skills/ or team-skills/) | <code>SKILL_PATH</code> |
| [LOW] LOW | Frontmatter field(s) outside the agentskills.io spec: permissions, version; agent harnesses do not pass them to the model | <code>SKILL_PATH/SKILL.md</code> |

<details>
<summary>View Details</summary>

**1. Skill not in standard location (skills/ or team-skills/)**
- File: `SKILL_PATH`
- Check: `folder_hierarchy`
- Finding ID: `SEF-8eadca64e6aba0816f8c`
- Occurrence ID: `SEO-d9c2f9c5d14e58390168`
- Fix: Move skill to skills/<skill-name>/ or team-skills/<team>/<skill-name>/

**2. Frontmatter field(s) outside the agentskills.io spec: permissions, version; agent harnesses do not pass them to the model**
- File: `SKILL_PATH/SKILL.md`
- Check: `unknown_field`
- Finding ID: `SEF-14cdc6553b6554d8e65f`
- Occurrence ID: `SEO-18234792fc117ad83d52`
- Fix: Remove them or move them under 'metadata'

</details>


### ✅ Semantic Version Validation
*Validate optional metadata.version labels and require strict bumps*

- [OK] **version_semver**: Valid semantic version: 0.1.0

### ✅ Security Scan
*Detect security vulnerabilities and PII/secrets*

- [OK] **skillspector**: Security scan completed - 7 advisory finding(s) (no critical/high issues)

**Non-blocking findings: 7**

| Severity | Issue | Location |
|----------|-------|----------|
| [MED] MEDIUM | Excessive Agency: no approval | <code>SKILL.md:23</code> |
| [MED] MEDIUM | Excessive Agency: without verification | <code>agents/code-reviewer.md:52</code> |
| [MED] MEDIUM | Dangerous Code Execution: subprocess.run(cli + args, capture_output=True, text=True, timeout=TIMEOUT) | <code>scripts/figcraft.py:97</code> |
| [MED] MEDIUM | Data Flow: subprocess.run(cli + args, capture_output=True, text=True, timeout=TIMEOUT) | <code>scripts/figcraft.py:97</code> |
| [MED] MEDIUM | Dangerous Code Execution: subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,<br>                                     text=True, encoding="utf-8", env=env) | <code>scripts/figcraft.py:130</code> |
| [MED] MEDIUM | Dangerous Code Execution: subprocess.run(argv, check=False) | <code>scripts/figcraft.py:242</code> |
| [MED] MEDIUM | Dangerous Code Execution: subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_SECONDS, check=False) | <code>scripts/mermaid_check.py:51</code> |

<details>
<summary>View Details</summary>

**1. Excessive Agency: no approval**
- File: `SKILL.md:23`
- Check: `Autonomous Decision Making (EA2)`
- Finding ID: `SEF-1aa40b07dca1fca1ed69`
- Occurrence ID: `SEO-46d6f78fa3a460fe1948`
- Content: `## Instructions

1. **Start.** Read project instructions,...`
- Fix: Skill enables autonomous high-impact decisions without human-in-the-loop verification. Critical operations (destructive commands, financial transactions, data deletion) should require explicit user confirmation. Add human-in-the-loop confirmation for destructive, irreversible, or high-impact operations. Never auto-execute commands that modify files, send data, or alter system state.

**2. Excessive Agency: without verification**
- File: `agents/code-reviewer.md:52`
- Check: `Autonomous Decision Making (EA2)`
- Finding ID: `SEF-c49c1147df19e388a493`
- Occurrence ID: `SEO-c36c6aa990c53a09d94f`
- Content: `that test would decide something the approved spec leaves...`
- Fix: Skill enables autonomous high-impact decisions without human-in-the-loop verification. Critical operations (destructive commands, financial transactions, data deletion) should require explicit user confirmation. Add human-in-the-loop confirmation for destructive, irreversible, or high-impact operations. Never auto-execute commands that modify files, send data, or alter system state.

**3. Dangerous Code Execution: subprocess.run(cli + args, capture_output=True, text=True, timeout=TIMEOUT)**
- File: `scripts/figcraft.py:97`
- Check: `subprocess module call (AST4)`
- Finding ID: `SEF-7a80666cb125c819a191`
- Occurrence ID: `SEO-d902a48d15fc50ca163d`
- Content: `def run_cli(cli, args, check=True):
    proc = subprocess...`
- Fix: subprocess module calls execute external commands. Without careful input validation, this enables command injection. Use subprocess.run() with shell=False and an explicit argument list. Validate all inputs and avoid passing user-controlled data to commands.

**4. Data Flow: subprocess.run(cli + args, capture_output=True, text=True, timeout=TIMEOUT)**
- File: `scripts/figcraft.py:97`
- Check: `Tainted flow: 'args' from pathlib.Path.read_text (line 105, file read) → subprocess.run (code execution) (TT2)`
- Finding ID: `SEF-4b11bd87749441625c4e`
- Occurrence ID: `SEO-03fa0dace2b03e98bf08`
- Content: `def run_cli(cli, args, check=True):
    proc = subprocess...`
- Fix: Data from a source is assigned to a variable that is later passed to a sink, creating a variable-mediated taint flow. Validate tainted variables before passing them to sinks. Use allowlists, type checks, or sanitization functions on data from external sources.

**5. Dangerous Code Execution: subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, encoding="utf-8", env=env)**
- File: `scripts/figcraft.py:130`
- Check: `subprocess module call (AST4)`
- Finding ID: `SEF-77d0404d860ffb41f996`
- Occurrence ID: `SEO-6a4b6879b3b34bad05fc`
- Content: `"""Talks to one FigCraft MCP process through its pipes; r...`
- Fix: subprocess module calls execute external commands. Without careful input validation, this enables command injection. Use subprocess.run() with shell=False and an explicit argument list. Validate all inputs and avoid passing user-controlled data to commands.

**6. Dangerous Code Execution: subprocess.run(argv, check=False)**
- File: `scripts/figcraft.py:242`
- Check: `subprocess module call (AST4)`
- Finding ID: `SEF-7beca94fdb9eca30a6a8`
- Occurrence ID: `SEO-66361dcd4bf6f077cfda`
- Content: `print(note, file=sys.stderr)
    sys.stderr.flush()
    t...`
- Fix: subprocess module calls execute external commands. Without careful input validation, this enables command injection. Use subprocess.run() with shell=False and an explicit argument list. Validate all inputs and avoid passing user-controlled data to commands.

**7. Dangerous Code Execution: subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_SECONDS, check=False)**
- File: `scripts/mermaid_check.py:51`
- Check: `subprocess module call (AST4)`
- Finding ID: `SEF-183f3a3b5f7971fb6d74`
- Occurrence ID: `SEO-fb768a8a8da4048be113`
- Content: `if puppeteer_config:
        cmd += ["-p", puppeteer_conf...`
- Fix: subprocess module calls execute external commands. Without careful input validation, this enables command injection. Use subprocess.run() with shell=False and an explicit argument list. Validate all inputs and avoid passing user-controlled data to commands.

</details>


### ✅ PII Scan
*Detect PII and local identifiers*

- [OK] **pii_scan_start**: Scanning 16 files for PII
- [OK] **pii_detection**: No PII detected in 16 files (emails, SSNs, phone numbers, paths)

### ✅ License Compliance
*Validate license compliance for Skills, Rules, and Workflows*

- [OK] **license_compliance**: License compliance scan completed (allowed)

### ✅ Code Risk Analysis
*Static code analysis using Bandit and packaged Semgrep rules*

- [OK] **bandit**: Bandit: No security issues found

### ✅ Secrets Detection
*Detect hardcoded secrets, API keys, and credentials using Gitleaks*

- [OK] **gitleaks**: No secrets detected by Gitleaks

### ✅ Code Integrity & Hygiene
*Validate dead links, dependencies, and static Python test-file discovery*

- [OK] **symlink_boundaries**: No symlinks point outside the skill directory
- [OK] **dead_links_scan**: Checking 11 markdown files for dead links
- [OK] **dead_links**: All relative links valid in 11 markdown file(s)
- [OK] **dependencies**: No dependency files found (requirements.txt, pyproject.toml)
- [OK] **test_discovery**: No standard Python test-file candidates found; target tests were not executed and coverage was not measured. Consider adding tests.

### ✅ Dependency Vulnerability Audit
*Scan dependencies for CVE vulnerabilities using pip-audit and Safety*

- [OK] **dependency_file_discovery**: No dependency files found - vulnerability audit is not applicable

### ✅ Unicode Smuggling Detection
*Detect invisible Unicode characters and ASCII smuggling*

- [OK] **unicode_scan**: No invisible Unicode characters detected in 16 file(s)

### ✅ A QUALITY
*Skill quality scoring across Correctness (35%), Discoverability (25%), Reliability (25%), and Efficiency (15%)*

**Overall: 100.0/100 (Grade: A)** | Skill Type: hybrid

| Dimension | Score | Weight |
|-----------|-------|--------|
| Correctness | 100.0 | 35% |
| Discoverability | 100.0 | 25% |
| Reliability | 100.0 | 25% |
| Efficiency | 100.0 | 15% |

- [OK] **quality_score**: Score: 100.0/100 (Grade: A)

### ✅ SCRIPT_LINT
*AST-based code quality checks for skill scripts*

- All checks passed

**Non-blocking findings: 5**

| Severity | Issue | Location |
|----------|-------|----------|
| [LOW] LOW | figcraft.py contains magic numbers | <code>SKILL_PATH/scripts/figcraft.py</code> |
| [LOW] LOW | md_lint.py contains magic numbers | <code>SKILL_PATH/scripts/md_lint.py</code> |
| [LOW] LOW | md_lint.py may lack input validation | <code>SKILL_PATH/scripts/md_lint.py</code> |
| [LOW] LOW | md_view.py contains magic numbers | <code>SKILL_PATH/scripts/md_view.py</code> |
| [LOW] LOW | mermaid_check.py contains magic numbers | <code>SKILL_PATH/scripts/mermaid_check.py</code> |

<details>
<summary>View Details</summary>

**1. figcraft.py contains magic numbers**
- File: `SKILL_PATH/scripts/figcraft.py`
- Check: `magic_numbers`
- Finding ID: `SEF-8a6ee2e825e1c8cd2762`
- Occurrence ID: `SEO-ab6a4233cfb0863f0afe`
- Fix: Extract magic numbers to named constants

**2. md_lint.py contains magic numbers**
- File: `SKILL_PATH/scripts/md_lint.py`
- Check: `magic_numbers`
- Finding ID: `SEF-985aa70da3585392ef02`
- Occurrence ID: `SEO-d85614bdc653ba0c63c7`
- Fix: Extract magic numbers to named constants

**3. md_lint.py may lack input validation**
- File: `SKILL_PATH/scripts/md_lint.py`
- Check: `no_input_validation`
- Finding ID: `SEF-65e07fd5f4964130a628`
- Occurrence ID: `SEO-b2945d20384d3081098f`
- Fix: Add argument checks and raise descriptive errors

**4. md_view.py contains magic numbers**
- File: `SKILL_PATH/scripts/md_view.py`
- Check: `magic_numbers`
- Finding ID: `SEF-3fce282e021a9a1c53ba`
- Occurrence ID: `SEO-b1bac6460e09e6a59f41`
- Fix: Extract magic numbers to named constants

**5. mermaid_check.py contains magic numbers**
- File: `SKILL_PATH/scripts/mermaid_check.py`
- Check: `magic_numbers`
- Finding ID: `SEF-dbc766fc8e919f02e964`
- Occurrence ID: `SEO-b916d2a552622c95eb28`
- Fix: Extract magic numbers to named constants

</details>


### ✅ Harness Compatibility
*Advisory: whether each agent harness loads, degrades or drops the skill*

- [OK] **harness_profile_evaluation**: Completed 7 harness profile evaluation(s) across 1 skill(s).

**Non-blocking findings: 4**

| Severity | Issue | Location |
|----------|-------|----------|
| [INFO] INFO | copilot-cli: New skills appear only after &#96;/skills reload&#96; or a restart; edits to existing skills apply at once. | <code>SKILL_PATH/SKILL.md</code> |
| [INFO] INFO | hermes: 2 files outside references/, templates/, assets/ and scripts/ (agents) are left out of the skill's file list; the model finds them only if SKILL.md names their paths. | <code>SKILL_PATH/SKILL.md</code> |
| [LOW] LOW | openclaw: SKILL.md reads as 16,087 characters (OpenClaw counts each CJK character as 4 or more), over the read cap for this setup: the read is refused or returns a cut prefix with a truncation notice. The cap depends on the model context (16,000 under 100K tokens, 32,000 under 200K, 64,000 above; custom providers default to 128K). Pass --context-tokens to check your setup. | <code>SKILL_PATH/SKILL.md</code> |
| [INFO] INFO | opencode: Skill list and text are cached at startup; edits need a restart. | <code>SKILL_PATH/SKILL.md</code> |

<details>
<summary>View Details</summary>

**1. copilot-cli: New skills appear only after `/skills reload` or a restart; edits to existing skills apply at once.**
- File: `SKILL_PATH/SKILL.md`
- Check: `CP-RELOAD`
- Finding ID: `SEF-3661379ea9e5c1072875`
- Occurrence ID: `SEO-a87ad69f2573e25995c2`

**2. hermes: 2 files outside references/, templates/, assets/ and scripts/ (agents) are left out of the skill's file list; the model finds them only if SKILL.md names their paths.**
- File: `SKILL_PATH/SKILL.md`
- Check: `HM-LINKED-LAYOUT`
- Finding ID: `SEF-dc4fed454da0e1ab254f`
- Occurrence ID: `SEO-e272553b4b7b23ee33b2`
- Fix: Move supporting files under references/, templates/, assets/ or scripts/.

**3. openclaw: SKILL.md reads as 16,087 characters (OpenClaw counts each CJK character as 4 or more), over the read cap for this setup: the read is refused or returns a cut prefix with a truncation notice. The cap depends on the model context (16,000 under 100K tokens, 32,000 under 200K, 64,000 above; custom providers default to 128K). Pass --context-tokens to check your setup.**
- File: `SKILL_PATH/SKILL.md`
- Check: `OW-READ-BUDGET`
- Finding ID: `SEF-4003cab4f0575c6034e0`
- Occurrence ID: `SEO-8015c2fdeb69480d8dac`
- Fix: Keep SKILL.md under about 15,000 characters (about 3,700 CJK characters); move detail into references/ files.

**4. opencode: Skill list and text are cached at startup; edits need a restart.**
- File: `SKILL_PATH/SKILL.md`
- Check: `OC-RELOAD`
- Finding ID: `SEF-03e029934351881ba688`
- Occurrence ID: `SEO-31b8e89a9456ebf8ffbd`

</details>


---
*Generated by SkillEvaluator*