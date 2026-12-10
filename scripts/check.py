#!/usr/bin/env python3
"""Validate every skill in skills/ against mstack's portability rules.

Usage: check.py [--quiet]
Exit code 0 when every rule holds, 1 otherwise. Python 3 standard library only.
The rules are explained in docs/authoring.md.
"""
import ast
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SKILLS = os.path.join(ROOT, 'skills')
NOTES_HEADING = '## Harness notes'

# Rules for the text of a SKILL.md (frontmatter and body) outside « Harness notes »,
# and for the other Markdown files of a skill. Each entry: (what it is, regex).
BODY_RULES = [
    ('a harness tool name',
     re.compile(r'\b(?:Bash|Read|Write|Edit|MultiEdit|Grep|Glob|Task|Agent|Skill|Workflow|WebFetch|WebSearch|NotebookEdit|Shell)\s+tool\b')),
    ('a harness tool name',
     re.compile(r'\b(?:TodoWrite|AskUserQuestion|AskQuestion|ExitPlanMode|EnterPlanMode|apply_patch|scriptPath|subagent_type|run_in_background)\b|mcp__')),
    ('a model name',
     re.compile(r'\b(?:haiku|sonnet|opus|fable|mythos|luna|terra|sol|grok|gpt-?\d[\w.-]*|o[1-9](?:-mini)?|gemini[- ]\d[\w.-]*|claude-[a-z0-9][a-z0-9.-]*)\b', re.I)),
    ('a harness name',
     re.compile(r'\b(?:Claude Code|Codex|Cursor|Gemini|Antigravity|OpenCode|Copilot|Windsurf)\b|CLAUDE\.md|GEMINI\.md')),
    ('a home path',
     re.compile(r'(?:^|[\s`"\'(=:])~/|\$HOME\b|\$\{HOME\}|/Users/|/home/[a-z]|[A-Za-z]:\\Users', re.M)),
]

# Rules for scripts inside a skill.
SCRIPT_RULES = [
    ('a hard-coded home path', re.compile(r'/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+|[A-Za-z]:\\\\?Users')),
]

# Rules for every file of the repo: nothing secret, personal or machine-specific.
SECRET_RULES = [
    ('a token', re.compile(r'gh[opsu]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|\bsk-[A-Za-z0-9_-]{16,}|\bxox[abp]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY')),
    ('a value that looks like a secret', re.compile(r'(?i)\b(?:api[_-]?key|secret|passw(?:or)?d|token|cookie)\b["\']?\s*[:=]\s*["\']?[A-Za-z0-9/+_.-]{20,}')),
    ('an email address', re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}')),
    ('a machine-specific path', re.compile(r'/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/|[A-Za-z]:\\+Users\\+[A-Za-z0-9._-]+|/orca/workspaces/[A-Za-z0-9._-]+|/private/tmp/[a-z]+-\d+|/var/folders/[a-z0-9_]{2}/')),
    ('an id from a real run', re.compile(r'\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b|\b(?:task|ctx|msg|term|dispatch)_[0-9a-f]{8,}\b')),
    ('an IP address', re.compile(r'(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])')),
    ('a phone number', re.compile(r'(?<![\w+])\+\d{1,3}(?:[ .-]?\d){8,12}(?!\d)')),
    ('an authoring signature', re.compile(r'(?i)co-authored-by:|generated with \[|noreply@anthropic')),
]
ALLOWED = {'git@github.com', '127.0.0.1', '0.0.0.0'}
SECRET_SCAN_SKIP = {'scripts/check.py'}  # holds the patterns themselves
# Words that must not appear but cannot be listed in a public repo (a name, an employer,
# a private project): one per line in this file, which is not versioned.
DENYLIST_FILE = '.privacy-denylist'

# The template of docs/authoring.md: the `##` sections of a SKILL.md, in order.
SECTIONS = ['## When to use', '## Inputs', '## Steps', '## Output', '## Failure handling', '## Reference', NOTES_HEADING]
REQUIRED = ['## When to use', '## Steps', '## Output', '## Failure handling']

# The glossary lives in docs/authoring.md. A skill uses its terms and does not define them.
GLOSSARY_RULES = [
    ('« level 1 » or « level 2 »: write « L1 harness », and name Orca',
     re.compile(r'\blevel[ -][12]\b', re.I)),
    ('a definition of a glossary term (it is defined once, in docs/authoring.md)',
     re.compile(r'\b(?:an? |the )?\*{0,2}L[12] harness\*{0,2} (?:is|means)\b|\bis the L[12] harness\b|'
                r'\bThis skill runs from any\b|\bdoes not prescribe a model\b', re.I)),
]
L2 = re.compile(r'\bL2\b')
# A skill without the orca- prefix works without Orca: its body does not name Orca or run the
# `orca` command. The names of sibling skills (`orca-report`) are not Orca. What Orca adds
# goes in « Harness notes ».
ORCA_RULES = [
    ('Orca named in the body of a skill without the orca- prefix (move it to « Harness notes », or give the skill the prefix)',
     re.compile(r'\bOrca\b|`orca[ `]|\bORCA_[A-Z]')),
]

NAME = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
errors = []


def fail(path, message, line=None):
    where = os.path.relpath(path, ROOT) + (f':{line}' if line else '')
    errors.append(f'{where}: {message}')


def scan(path, text, rules, first_line=1, allowed=()):
    for number, line in enumerate(text.splitlines(), first_line):
        for what, pattern in rules:
            for match in pattern.finditer(line):
                found = match.group(0).strip()
                if found in allowed:
                    continue
                fail(path, f'{what}: « {found} »', number)


def frontmatter(path, text):
    """Return (fields, number of lines taken by the frontmatter) or (None, 0)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != '---':
        fail(path, 'no YAML frontmatter (the file must start with ---)')
        return None, 0
    try:
        end = lines.index('---', 1)
    except ValueError:
        fail(path, 'frontmatter is not closed with ---')
        return None, 0
    fields, key = {}, None
    for line in lines[1:end]:
        match = re.match(r'^([A-Za-z][\w-]*):\s*(.*)$', line)
        if match:
            key = match.group(1)
            fields[key] = match.group(2).strip()
        elif key and line.startswith((' ', '\t')):
            fields[key] = (fields[key] + ' ' + line.strip()).strip()
    for key in fields:
        value = fields[key]
        if value[:1] in ('>', '|'):
            value = value[1:].lstrip('-+ ').strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
            value = value[1:-1]
        fields[key] = value
    return fields, end + 1


def check_skill(folder):
    name = os.path.basename(folder)
    skill = os.path.join(folder, 'SKILL.md')
    if not os.path.isfile(skill):
        fail(folder, 'no SKILL.md')
        return
    text = open(skill, encoding='utf-8').read()
    fields, _ = frontmatter(skill, text)
    if fields is not None:
        if fields.get('name') != name:
            fail(skill, f'frontmatter name « {fields.get("name")} » does not match the folder « {name} »')
        if not NAME.match(name) or len(name) > 64:
            fail(skill, 'name must be lowercase letters, digits and single hyphens, at most 64 characters')
        description = fields.get('description', '')
        if not description:
            fail(skill, 'frontmatter has no description')
        elif len(description) > 1024:
            fail(skill, f'description is {len(description)} characters; the Agent Skills format allows 1024')

    # Everything before « ## Harness notes » must be harness- and model-neutral.
    headings = [(i, line) for i, line in enumerate(text.splitlines()) if line.startswith('## ')]
    notes = [i for i, line in headings if line.strip() == NOTES_HEADING]
    neutral = text
    if len(notes) > 1:
        fail(skill, 'more than one « Harness notes » section')
    if notes:
        if headings[-1][0] != notes[0]:
            fail(skill, '« Harness notes » must be the last section', notes[0] + 1)
        neutral = '\n'.join(text.splitlines()[:notes[0]])
    scan(skill, neutral, BODY_RULES)
    if not name.startswith('orca-'):
        scan(skill, neutral, ORCA_RULES)
    check_template(skill, text, name)

    # Local links must resolve.
    for match in re.finditer(r'\]\(([^)#\s]+)(?:#[^)]*)?\)', text):
        target = match.group(1)
        if re.match(r'^[a-z][a-z0-9+.-]*:', target):
            continue
        if not os.path.exists(os.path.join(folder, target)):
            fail(skill, f'link to a missing file: {target}')

    for base, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d != '__pycache__']
        for file in files:
            path = os.path.join(base, file)
            if path == skill or file == '.DS_Store':
                continue
            try:
                content = open(path, encoding='utf-8').read()
            except UnicodeDecodeError:
                continue
            if file.endswith('.md'):
                scan(path, content, BODY_RULES + GLOSSARY_RULES + ([] if name.startswith('orca-') else ORCA_RULES))
            else:
                scan(path, content, SCRIPT_RULES)
            first = content.split('\n', 1)[0]
            if file.endswith('.py'):
                try:
                    ast.parse(content, path)
                except SyntaxError as error:
                    fail(path, f'Python syntax error: {error.msg}', error.lineno)
            if file.endswith('.sh'):
                if first.startswith('#!') and 'sh' in first and not re.search(r'(?:/|\s)sh\s*$', first):
                    fail(path, f'shell scripts use POSIX sh, not « {first} »', 1)
                result = subprocess.run(['sh', '-n', path], capture_output=True, text=True)
                if result.returncode:
                    fail(path, 'sh -n: ' + result.stderr.strip())


def check_template(skill, text, name):
    """The parts of the template, the glossary rules, and Orca named in an orca- skill."""
    lines = text.splitlines()
    _, start = frontmatter_span(lines)
    body = lines[start:]
    fenced, plain = False, []
    for offset, line in enumerate(body):
        if line.lstrip().startswith(('```', '~~~')):
            fenced = not fenced
            continue
        if not fenced:
            plain.append((start + offset + 1, line))
    titles = [(number, line) for number, line in plain if line.startswith('# ')]
    if len(titles) != 1:
        fail(skill, f'one « # » title is expected, {len(titles)} found')
    else:
        after = [(number, line) for number, line in plain if number > titles[0][0] and line.strip()]
        first = after[0][1] if after else ''
        if not first or first.startswith(('#', '-', '*', '|', '>', 'Usage:')) or re.match(r'^\d+\.', first):
            fail(skill, 'the title must be followed by a one-line purpose', titles[0][0])
    found = [(number, line.strip()) for number, line in plain if line.startswith('## ')]
    for number, heading in found:
        if heading not in SECTIONS:
            fail(skill, f'unknown section « {heading} »; the template allows: {", ".join(h[3:] for h in SECTIONS)}', number)
    known = [heading for _, heading in found if heading in SECTIONS]
    if known != sorted(set(known), key=SECTIONS.index):
        fail(skill, 'sections are repeated or out of order; the order is: ' + ', '.join(h[3:] for h in SECTIONS))
    for heading in REQUIRED:
        if heading not in known:
            fail(skill, f'missing section « {heading} »')
    for number, line in enumerate(lines, 1):
        for what, pattern in GLOSSARY_RULES:
            if pattern.search(line):
                fail(skill, what, number)
        if L2.search(line) and 'Orca' not in line:
            fail(skill, '« L2 » on a line that does not name Orca', number)
    if name.startswith('orca-') and not re.search(r'\bOrca\b', '\n'.join(body)):
        fail(skill, 'an orca- skill must name Orca in its text')


def frontmatter_span(lines):
    if lines and lines[0].strip() == '---' and '---' in lines[1:]:
        return 0, lines.index('---', 1) + 1
    return 0, 0


def tracked_files():
    result = subprocess.run(['git', '-C', ROOT, 'ls-files', '-co', '--exclude-standard'],
                            capture_output=True, text=True)
    if result.returncode:
        return [os.path.relpath(os.path.join(b, f), ROOT)
                for b, d, fs in os.walk(ROOT) if '.git' not in b.split(os.sep) for f in fs]
    return [line for line in result.stdout.splitlines() if line]


def denylist():
    try:
        lines = open(os.path.join(ROOT, DENYLIST_FILE), encoding='utf-8').read().splitlines()
    except OSError:
        return []
    return [line.strip().lower() for line in lines if line.strip() and not line.startswith('#')]


def check_secrets():
    denied = denylist()
    for relative in tracked_files():
        if relative == DENYLIST_FILE:
            continue
        if relative in SECRET_SCAN_SKIP:
            continue
        path = os.path.join(ROOT, relative)
        try:
            content = open(path, encoding='utf-8').read()
        except (UnicodeDecodeError, OSError):
            continue
        scan(path, content, SECRET_RULES, allowed=ALLOWED)
        for number, line in enumerate(content.splitlines(), 1):
            low = line.lower()
            for index, word in enumerate(denied, 1):
                if word in low:
                    fail(path, f'word {index} of {DENYLIST_FILE}', number)


def check_manifests():
    """Plugin manifests are valid JSON, named mstack, and agree on the version."""
    import json
    versions = {}
    for relative in ('plugin.json', '.claude-plugin/plugin.json', '.cursor-plugin/plugin.json',
                     '.claude-plugin/marketplace.json'):
        path = os.path.join(ROOT, relative)
        if not os.path.isfile(path):
            continue
        try:
            data = json.load(open(path, encoding='utf-8'))
        except ValueError as error:
            fail(path, f'invalid JSON: {error}')
            continue
        if data.get('name') != 'mstack':
            fail(path, 'name must be « mstack »')
        if 'version' in data:
            versions[relative] = data['version']
    if len(set(versions.values())) > 1:
        fail(os.path.join(ROOT, 'plugin.json'), f'manifests disagree on the version: {versions}')


def main(argv):
    quiet = '--quiet' in argv
    folders = sorted(os.path.join(SKILLS, d) for d in os.listdir(SKILLS)
                     if os.path.isdir(os.path.join(SKILLS, d)) and not d.startswith('.'))
    if not folders:
        fail(SKILLS, 'no skills found')
    for folder in folders:
        check_skill(folder)
    check_manifests()
    check_secrets()
    if errors:
        for error in errors:
            print(error)
        print(f'\ncheck failed: {len(errors)} problem(s) in {len(folders)} skill(s)')
        return 1
    if not quiet:
        for folder in folders:
            print('ok  ' + os.path.basename(folder))
    print(f'check passed: {len(folders)} skills')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
