"""Checks a Mod Atlas information pack (Skyrim-Slot\\ModAtlas-Vorlage\\AUTHORING.md) before it goes into the package.
Call: check_modatlas.py <pack.json>. Exit 1 on the first problem.
"""
import json, re, sys

ID = re.compile(r'^[a-z0-9._-]+$')


def fail(msg):
    print('MOD ATLAS:', msg); sys.exit(1)


raw = open(sys.argv[1], 'rb').read()
if raw.startswith(b'\xef\xbb\xbf'): fail('UTF-8 without BOM expected')
p = json.loads(raw.decode('utf-8'))
if len(raw) > 2 * 1024 * 1024: fail('file over 2 MiB')
for k in ('schema_version', 'id', 'title', 'version', 'articles'):
    if k not in p: fail('pack field missing: ' + k)
if p['schema_version'] != 1: fail('schema_version must be 1')
if not ID.match(p['id']) or p['id'].startswith('example'): fail('bad pack id ' + p['id'])
if not (p.get('requires_plugin') or p.get('requires_file')): fail('requires_plugin or requires_file missing')
arts = p['articles']
if not 0 < len(arts) <= 512: fail('1 to 512 articles')
ids = [a.get('id', '') for a in arts]
if len(set(ids)) != len(ids): fail('duplicate article ids')
subjects = {a.get('subject', p['title']) for a in arts}
for s in subjects:
    n = sum(1 for a in arts if a.get('subject', p['title']) == s and a.get('is_overview'))
    if n != 1: fail(f'subject {s!r}: {n} overview articles, need 1')
for a in arts:
    for k in ('id', 'title', 'text', 'category'):
        if not a.get(k): fail(f'article {a.get("id")}: {k} missing')
    if not ID.match(a['id']): fail('bad article id ' + a['id'])
    if len(a['text'].encode('utf-8')) > 128 * 1024: fail(a['id'] + ': text over 128 KiB')
print(f'mod atlas pack OK: {p["id"]} {p["version"]}, {len(arts)} articles, subjects {sorted(subjects)}')
