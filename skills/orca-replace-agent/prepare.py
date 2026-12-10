#!/usr/bin/env python3
"""Prepare a handover in six chunks using the shared coding-agent transcript normalizer.
Chunks are cut between messages, never inside one; each chunk after the first opens with the
last message of the chunk before it, repeated as context. tail.md starts at a message too.
Usage: prepare.py OUT_DIR TRANSCRIPT_OR_ID [TRANSCRIPT_OR_ID ...]
Accepts every transcript format the normalizer reads (see ../orca-mine-conversation/condense.py),
including normalized role/content JSONL, and every identifier its resolver understands (see
../orca-mine-conversation/resolve.py): an Orca session id, terminal handle or tab id, or an L1
session id. An identifier is used only when the resolver confirms exactly one transcript for it.
Needs the orca-mine-conversation skill installed beside this one.
"""
import importlib.util
import json
from pathlib import Path
import sys

PARTS = 6


def main(out, sources):
    here = Path(__file__)
    helper = next((p for p in (here.parent.parent / 'orca-mine-conversation' / 'condense.py',
                               here.resolve().parent.parent / 'orca-mine-conversation' / 'condense.py') if p.is_file()), None)
    if helper is None:
        sys.exit('orca-mine-conversation/condense.py not found beside this skill; install the orca-mine-conversation skill')
    spec = importlib.util.spec_from_file_location('transcript_condense', helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    units, users = [], []
    paths = module.find_all(sources)
    for index, path in enumerate(paths, 1):
        part, messages = module.condense_units(path, f'T{index}',
            strip_reminders=True, max_user=2500, max_assistant=5000)
        units.extend(part)
        users.extend(messages)
    body = module.join_units(units)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'condensed.md').write_text(body, encoding='utf-8')
    (out / 'user-messages.md').write_text('\n'.join(users), encoding='utf-8')
    # Six files always, because the graph starts six readers. A part is cut between messages,
    # never inside one; a conversation with fewer than six messages leaves the last parts empty.
    texts = module.chunk_texts(units, PARTS)
    for i in range(PARTS):
        text = texts[i] if i < len(texts) else '\n(empty: the conversation has fewer messages than parts)\n'
        (out / f'chunk-{i+1}.md').write_text(f'# Part {i+1} of {PARTS} (chronological)\n' + text, encoding='utf-8')
    (out / 'tail.md').write_text('# Last quarter\n' + module.tail_text(units), encoding='utf-8')
    print(json.dumps({'dir': str(out), 'transcripts': paths, 'condensed_kb': len(body.encode()) // 1024, 'parts_with_content': len(texts)}))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    main(sys.argv[1], sys.argv[2:])
