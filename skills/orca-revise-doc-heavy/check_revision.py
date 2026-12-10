#!/usr/bin/env python3
"""Check by script what a script can check between an original document and its candidate.

Usage: check_revision.py ORIGINAL CANDIDATE [--change-map FILE] [--source FILE ...]
                         [--decisions REGEX] [--links-from DIR] [--diff-out FILE] [--all]

Read-only on both documents. It prints one section per check and ends with a count:

  form      encoding, line endings and final newline are those of the original
  hunks     every hunk of the diff is accounted for in the change map (needs --change-map)
  markers   no transition or narration wording on a line the candidate adds or changes,
            outside the decisions section
  links     link and image targets: lost, added, and local ones that do not resolve
  numbers   numbers: lost and added
  names     identifiers (code spans, CONSTANT-STYLE and snake_case names): lost and added
  tables    every table row is as wide as its header

--change-map FILE  the writer's change map. A lost or added item that it names is reported as
                   declared, not as a finding. A hunk is accounted for when the map quotes one
                   of its changed lines, or names the heading it sits under.
--source FILE      a source of an enrichment or integration (repeatable). An added item found
                   in a source is reported as carried, not as a finding.
--decisions REGEX  heading of the section where decisions may be recorded (default: decision).
                   Markers are not searched there.
--links-from DIR   folder that relative links are resolved from (default: the original's folder,
                   where the candidate ends up).
--diff-out FILE    also write the unified diff there (the skill's candidate.diff).
--all              also list what is only noted: markers on untouched lines, declared items.

Exit code: 0 no finding, 1 at least one finding, 2 wrong usage. A finding is a place to read,
not a verdict: the script cannot tell whether a change keeps the meaning.
Python 3 standard library only.
"""
import argparse
import difflib
import os
import re
import sys

MARKERS = [
    'now', 'no longer', 'previously', 'instead of', 'replaces', 'replaced', 'replacing', 'updated',
    'changed from', 'changed to', 'for now', 'formerly', 'originally', 'used to', 'as discussed',
    'as agreed', 'we decided', 'was decided', 'earlier version',
    'anymore', 'any more', 'so far', 'at first', 'in the end', 'turned out',
]
MARKER = re.compile(r'(?<![\w-])(?:' + '|'.join(re.escape(m) for m in MARKERS) + r')(?![\w-])', re.I)
HEADING = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')
FENCE = re.compile(r'^\s*(```|~~~)')
LINK = re.compile(r'!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)')
URL = re.compile(r'(?<![(<\w])https?://[^\s)>\]"\'`]+')
NUMBER = re.compile(r'(?<![\w.])\d+(?:[.,:/]\d+)*(?:\s?%)?(?![\w])')
CODE = re.compile(r'`([^`\n]+)`')
NAME = re.compile(r'\b(?:[A-Z][A-Z0-9]*(?:[-_][A-Z0-9]+)+|[A-Z]{1,5}-?\d+|[a-z][a-z0-9]*(?:_[a-z0-9]+)+)\b')

findings = 0


def read(path):
    data = open(path, 'rb').read()
    try:
        return data, data.decode('utf-8')
    except UnicodeDecodeError:
        sys.exit(f'{path}: not UTF-8; this script reads UTF-8 text only')


def section(title):
    print(f'\n== {title}')


def finding(text):
    global findings
    findings += 1
    print('  FINDING  ' + text)


def note(text):
    print('  note     ' + text)


def norm(text):
    text = re.sub(r'[*_`|>#]+', ' ', text)
    text = re.sub(r'^\s*(?:[-+]|\d+[.)])\s+', '', text)
    return re.sub(r'\s+', ' ', text).strip().lower()


def quoted_in(line, haystack):
    """True when a recognisable piece of `line` appears in `haystack` (both normalized)."""
    line = norm(line)
    if len(line) < 12:
        return False
    if len(line) <= 60:
        return line in haystack
    middle = len(line) // 2
    return any(piece in haystack for piece in (line[:40], line[middle - 20:middle + 20], line[-40:]))


def headings(lines):
    """For each line index, the text of the closest heading above it."""
    current, out, fenced = '', [], False
    for line in lines:
        if FENCE.match(line):
            fenced = not fenced
        match = None if fenced else HEADING.match(line)
        if match:
            current = match.group(2)
        out.append(current)
    return out


def items(text):
    links = set(LINK.findall(text)) | set(URL.findall(text))
    stripped = LINK.sub(' ', URL.sub(' ', text))
    numbers = {re.sub(r'\s', '', n) for n in NUMBER.findall(stripped)}
    names = {c.strip() for c in CODE.findall(text)} | set(NAME.findall(CODE.sub(' ', stripped)))
    return {'links': links, 'numbers': numbers, 'names': names}


def compare(kind, original, candidate, change_map, sources, show_all):
    section(kind)
    lost = sorted(original[kind] - candidate[kind])
    added = sorted(candidate[kind] - original[kind])
    for item in lost:
        if change_map is not None and item.lower() in change_map:
            if show_all: note(f'lost, declared in the change map: {item}')
        else:
            finding(f'lost: {item}')
    for item in added:
        if any(item in source for source in sources):
            if show_all: note(f'added, carried from a source: {item}')
        elif change_map is not None and item.lower() in change_map:
            if show_all: note(f'added, declared in the change map: {item}')
        else:
            finding(f'added: {item}')
    print(f'  {len(original[kind])} in the original, {len(candidate[kind])} in the candidate, '
          f'{len(lost)} lost, {len(added)} added')


def anchor(title):
    title = re.sub(r'[`*_]', '', title).strip().lower()
    return re.sub(r'\s', '-', re.sub(r'[^\w\s-]', '', title))


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('original')
    parser.add_argument('candidate')
    parser.add_argument('--change-map')
    parser.add_argument('--source', action='append', default=[])
    parser.add_argument('--decisions', default='decision')
    parser.add_argument('--links-from')
    parser.add_argument('--diff-out')
    parser.add_argument('--all', action='store_true')
    args = parser.parse_args(argv)

    raw_old, old = read(args.original)
    raw_new, new = read(args.candidate)
    change_map = norm(read(args.change_map)[1]) if args.change_map else None
    change_map_raw = read(args.change_map)[1].lower() if args.change_map else None
    sources = [read(path)[1] for path in args.source]
    old_lines, new_lines = old.splitlines(), new.splitlines()

    section('form')
    for what, test in (('final newline', lambda data: data.endswith(b'\n')),
                       ('CRLF line endings', lambda data: b'\r\n' in data),
                       ('byte-order mark', lambda data: data.startswith(b'\xef\xbb\xbf'))):
        if test(raw_old) != test(raw_new):
            finding(f'{what}: original {"yes" if test(raw_old) else "no"}, candidate {"yes" if test(raw_new) else "no"}')
    print(f'  original {len(old_lines)} lines, {len(raw_old)} bytes; candidate {len(new_lines)} lines, {len(raw_new)} bytes')

    diff = list(difflib.unified_diff(old_lines, new_lines, args.original, args.candidate, lineterm=''))
    if args.diff_out:
        with open(args.diff_out, 'w', encoding='utf-8') as out:
            out.write('\n'.join(diff) + ('\n' if diff else ''))

    section('hunks')
    new_heads, old_heads = headings(new_lines), headings(old_lines)
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
    groups = list(matcher.get_grouped_opcodes(3))
    added_idx, minus, plus, unaccounted = set(), 0, 0, 0
    for group in groups:
        removed = [line for tag, a, b, _, _ in group if tag != 'equal' for line in old_lines[a:b]]
        added = [line for tag, _, _, c, d in group if tag != 'equal' for line in new_lines[c:d]]
        for tag, _, _, c, d in group:
            if tag != 'equal': added_idx.update(range(c, d))
        minus += len(removed); plus += len(added)
        if change_map is None:
            continue
        if not any(line.strip() for line in removed + added):
            continue  # blank lines only
        first_old, first_new = next((a, c) for tag, a, _, c, _ in group if tag != 'equal')
        heads = {h for h in (new_heads[min(first_new, len(new_heads) - 1)] if new_heads else '',
                             old_heads[min(first_old, len(old_heads) - 1)] if old_heads else '') if h}
        where = f'-{first_old + 1} +{first_new + 1}' + (f' under « {sorted(heads)[0]} »' if heads else '')
        if any(quoted_in(line, change_map) for line in removed + added):
            continue
        if any(norm(h) and norm(h) in change_map for h in heads):
            if args.all: note(f'hunk {where}: the change map names its section but quotes none of its lines')
            continue
        unaccounted += 1
        sample = next((line.strip() for line in added + removed if line.strip()), '')
        finding(f'hunk {where} is not in the change map: {sample[:100]}')
    print(f'  {len(groups)} hunks, {minus} lines removed, {plus} lines added'
          + (f', {unaccounted} hunks not accounted for' if change_map is not None else '; no --change-map, accounting not checked'))

    section('markers')
    decisions = re.compile(args.decisions, re.I)
    old_set, fenced, untouched = set(old_lines), False, 0
    for index, line in enumerate(new_lines):
        if FENCE.match(line):
            fenced = not fenced
            continue
        if fenced or HEADING.match(line) and decisions.search(line) or decisions.search(new_heads[index]):
            continue
        hits = sorted({m.group(0).lower() for m in MARKER.finditer(line)})
        if not hits:
            continue
        if index in added_idx and line not in old_set:
            finding(f'line {index + 1}: {", ".join(hits)}: {line.strip()[:110]}')
        else:
            untouched += 1
            if args.all: note(f'line {index + 1} (as in the original): {", ".join(hits)}: {line.strip()[:90]}')
    print(f'  {untouched} marker(s) on lines the candidate keeps from the original (listed with --all)')

    old_items, new_items = items(old), items(new)
    for kind in ('links', 'numbers', 'names'):
        compare(kind, old_items, new_items, change_map_raw, sources, args.all)

    section('links that do not resolve')
    base = args.links_from or os.path.dirname(os.path.abspath(args.original))
    anchors = {anchor(h) for h in set(new_heads) if h}
    broken = 0
    for target in sorted(new_items['links']):
        if re.match(r'^[a-z][a-z0-9+.-]*:', target, re.I):
            continue
        path, _, fragment = target.partition('#')
        if path:
            ok = os.path.exists(os.path.join(base, path.replace('%20', ' ')))
        else:
            ok = fragment.lower() in anchors
        if not ok:
            broken += 1
            if target in old_items['links']:
                note(f'unresolved in the original too: {target}')
            else:
                finding(f'does not resolve from {base}: {target}')
    print(f'  {broken} unresolved')

    section('tables')
    width, rows, fenced = None, 0, False
    for index, line in enumerate(new_lines):
        if FENCE.match(line):
            fenced = not fenced
        if fenced or not line.strip().startswith('|'):
            width = None
            continue
        cells = len(re.split(r'(?<!\\)\|', line.strip().strip('|')))
        rows += 1
        if width is None:
            width = cells
        elif cells != width and line not in old_set:
            finding(f'line {index + 1}: {cells} cells, the header has {width}: {line.strip()[:90]}')
    print(f'  {rows} table rows read')

    print(f'\n{findings} finding(s)' + (': read each place before the verdict' if findings else ''))
    return 1 if findings else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
