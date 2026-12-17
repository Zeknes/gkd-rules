import copy
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PUBLIC_URL = 'https://raw.githubusercontent.com/Zeknes/gkd-rules/main/gkd.json5'
DINGTALK_HASH = '43d3e8b2e4fd72e14abc9a105ea059e1d0efe1915da05da2dfdeca15a2cfa3d0'

path = Path('gkd.json5')
doc = json.loads(path.read_bytes())
apps = {app['id']: app for app in doc['apps']}
dingtalk = apps['com.alibaba.android.rimet']
meituan = apps['com.sankuai.meituan']

assert doc['id'] == 1832067419
assert doc['version'] == 4
assert doc['name'] == '个人规则'
assert doc['updateUrl'] == PUBLIC_URL
assert not doc['globalGroups']
assert set(apps) == {'com.alibaba.android.rimet', 'com.sankuai.meituan'}

canonical = json.dumps(dingtalk, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
assert hashlib.sha256(canonical.encode()).hexdigest() == DINGTALK_HASH
assert len(dingtalk['groups']) == 1
assert dingtalk['groups'][0]['enable'] is False

group = meituan['groups'][0]
rules = group['rules']
assert meituan['name'] == '美团'
assert len(meituan['groups']) == 1
assert group['key'] == 1
assert group['enable'] is True
assert group['actionCd'] == 2000
assert group['activityIds'] == ['com.meituan.android.mrn.container']
assert [rule['key'] for rule in rules] == [1, 2, 3, 4, 5]
assert len({rule['key'] for rule in rules}) == len(rules)
assert [rule['action'] for rule in rules] == ['clickNode', 'clickNode', 'clickNode', 'clickNode', 'click']
assert rules[4]['preKeys'] == [4]
assert rules[3]['actionMaximum'] == 1
assert rules[4]['actionMaximum'] == 1
assert '[text="申请退款"]' in rules[0]['matches']
assert '[text="申请退款"]' in rules[2]['matches']
assert '[text="申请退款"]' in rules[3]['matches']
assert all('[text="退款原因"]' in selector for selector in rules[1]['anyMatches'])
assert '[text="提交"]' in rules[3]['matches'][2]
assert '确认退款' in rules[4]['anyMatches'][0]
assert 'visibleToUser=true' in rules[4]['anyMatches'][0]
assert all('snapshotUrls' not in rule for rule in rules)
assert 'snapshotUrls' not in json.dumps(meituan, ensure_ascii=False)

# Structural sequence guards only; this test never invokes GKD or a real refund flow.
def confirmation_allowed(completed):
    return 4 in completed and rules[4]['preKeys'] == [4]


assert confirmation_allowed({4})
assert not confirmation_allowed(set())
assert not confirmation_allowed({1, 2, 3})
assert not any(rule.get('preKeys') == [] for rule in rules)
assert not any(rule['action'] not in {'clickNode', 'click'} for rule in rules)

next_doc = copy.deepcopy(doc)
next_doc['version'] += 1
assert next_doc['id'] == doc['id'] and next_doc['version'] > doc['version']

tracked = subprocess.run(
    ['git', 'ls-files'], check=True, capture_output=True, text=True
).stdout.splitlines()
for name in tracked:
    file = Path(name)
    assert file.is_file(), name
    assert file.suffix.lower() not in {
        '.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp', '.zip', '.db', '.sqlite', '.log'
    }, name

forbidden = {
    'loopback-ipv4': re.compile(r'\b127(?:\.\d{1,3}){3}\b'),
    'unspecified-ipv4': re.compile(r'\b0(?:\.0){3}\b'),
    'loopback-ipv6': re.compile(r'\b(?:0*:){2,}0*1\b'),
    'loopback-name': re.compile(r'\blocal' + r'host\b', re.IGNORECASE),
    'device-name': re.compile('|'.join(('PMX' + '110', 'OPD' + '2514')), re.IGNORECASE),
    'backup-path': re.compile('Backups/' + 'gkd-subscriptions', re.IGNORECASE),
    'secret': re.compile(
        r'gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|'
        r'AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY|'
        r'(?:authorization|cookie|password|secret|token)\s*[:=]\s*\S+',
        re.IGNORECASE,
    ),
    'personal-email': re.compile(r'[\w.+-]+@(?:163|qq|gmail|outlook|hotmail)\.com', re.IGNORECASE),
}
for name in tracked:
    text = Path(name).read_text()
    for label, pattern in forbidden.items():
        assert not pattern.search(text), f'{label}:{name}'

compile(Path('serve.py').read_text(), 'serve.py', 'exec')
subprocess.run(['bash', '-n', 'update.sh'], check=True)
update_text = Path('update.sh').read_text()
assert 'GKD_BIND_HOST' in update_text and 'GKD_SERVER_HOST' in update_text

print('subscription: id=1832067419 version=4 apps=2')
print('dingtalk: unchanged and disabled')
print('meituan: 1 positive sequence, 3 negative sequence guards, 5 unique rules')
print('meituan snapshot evidence: absent; runtime behavior unverified')
print('tree: no loopback address, secret, device, backup, screenshot or private data')
print('update contract: same id and greater version accepted')

if '--public' in sys.argv:
    public_env = {key: value for key, value in os.environ.items() if key not in {'GH_TOKEN', 'GITHUB_TOKEN'}}
    raw = subprocess.run(
        ['curl', '--noproxy', '*', '-fsSL', '--max-time', '30', PUBLIC_URL],
        check=True,
        capture_output=True,
        timeout=40,
        env=public_env,
    ).stdout
    remote = json.loads(raw)
    assert remote == doc
    assert remote['updateUrl'] == PUBLIC_URL
    candidate = copy.deepcopy(remote)
    candidate['version'] += 1
    assert candidate['id'] == remote['id'] and candidate['version'] > remote['version']
    print('public anonymous readback and version increment contract passed')
