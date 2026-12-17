import json,os,re,subprocess,tempfile,copy,urllib.request,urllib.error,select,sys
from pathlib import Path
p=Path('gkd.json5'); d=json.loads(p.read_bytes()); a,=d['apps'];g,=a['groups'];r,=g['rules'];pkg='com.alibaba.android.rimet';home=pkg+'.biz.LaunchHomeActivity'
PUBLIC_URL='https://raw.githubusercontent.com/Zeknes/gkd-rules/main/gkd.json5'
LOCAL_URL='http://127.0.0.1:49731/gkd.json5'
assert (d['id'],d['version'])==(1832067419,3) and not d['globalGroups'] and g['enable'] is False
assert d['updateUrl']==PUBLIC_URL
assert r['action']=='clickNode' and g['actionMaximum']==1
# Offline model of the exact direct-child selector subset, not Android GKD runtime.
def node(i,c='',click=False,t=''):
 return dict(id=pkg+':id/'+i,cls=c,clickable=click,enabled=True,text=t)
base=[node(i) for i in ('nested_frame_ly_id','drop_down_view_id','header_panel_id')]+[node('container','FrameLayout')]
paths=[base+[node('chatting_card_view','FrameLayout'),node('image','ImageView',True)],base+[node('layout_close','FrameLayout',True),node('icft_close','TextView',False,'\ue9fe')]]
def check(paths,app=pkg,activity=home):
 if a['id']!=app or g['activityIds']!=activity:return False
 for line,path in zip(r['matches'],paths,strict=True):
  for part,n in zip(line.split(' > '),path,strict=True):
   cls=part.lstrip('@').split('[')[0]
   if cls and n['cls']!=cls:return False
   for key,v in re.findall(r'\[(\w+)=([^\]]+)\]',part):
    if n[key]!=json.loads(v):return False
 return True
assert check(paths) and '@FrameLayout[id="'+pkg+':id/layout_close"]' in r['matches'][-1]
assert not check(paths,activity=pkg+'.biz.LaunchHomeForEasyGoActivity')
assert not check(paths,'other') and not check(paths,activity='Chat') and not check(paths,activity='Authorize')
for j,k,v in [(0,0,dict(id='normal_entry')),(0,4,dict(id='other')),(0,5,dict(cls='Button')),(1,4,dict(clickable=False)),(1,5,dict(text='x')),(1,5,dict(id='tab_selected_close_v8')),(1,4,dict(cls='Button'))]:
 x=copy.deepcopy(paths);x[j][k].update(v);assert not check(x)
assert check(copy.deepcopy(paths)) and not g['enable'] # indistinguishable creative
next_doc=copy.deepcopy(d); next_doc['version']=d['version']+1
assert next_doc['id']==d['id'] and next_doc['version']>d['version']
print('structure: 1 positive, 11 negatives, identical creative remains disabled')
print('update contract: same id and greater version accepted')
with tempfile.TemporaryDirectory() as td:
 f=Path(td)/'adb';f.write_text('''#!/bin/sh
echo "$*" >> "$LOG"
case "$*" in
 '-s fixture get-state') echo device;;
 '-s fixture reverse --no-rebind tcp:49731 tcp:49731') exit "${BUSY:-0}";;
 '-s fixture reverse --remove tcp:49731') exit 0;;
 *) exit 9;; esac
''');f.chmod(0o700);log=Path(td)/'log';env=dict(os.environ,PATH=td+':'+os.environ['PATH'],LOG=str(log));cmd=['./update.sh','fixture']
 with subprocess.Popen(cmd,env=env,stdout=subprocess.PIPE) as h:
  try:
   assert select.select([h.stdout],[],[],7)[0] and b'49731' in h.stdout.readline()
   get=urllib.request.build_opener(urllib.request.ProxyHandler({})).open;assert get(LOCAL_URL).read()==p.read_bytes()
   try:get(LOCAL_URL.replace('gkd.json5','README.md'));raise AssertionError
   except urllib.error.HTTPError as e:assert e.code==404
  finally:h.terminate();h.wait(timeout=5)
 assert log.read_text().count('--remove')==1
 assert subprocess.run(cmd,env=dict(env,BUSY='1'),timeout=7).returncode!=0 and log.read_text().count('--remove')==1
 print('HTTP and simulated ADB lifecycle passed')
if '--public' in sys.argv:
 public_env={k:v for k,v in os.environ.items() if k not in {'GH_TOKEN','GITHUB_TOKEN'}}
 raw=subprocess.run(['curl','--noproxy','*','-fsSL','--max-time','30',PUBLIC_URL],check=True,capture_output=True,timeout=40,env=public_env).stdout
 remote=json.loads(raw)
 assert remote==d and remote['updateUrl']==PUBLIC_URL
 candidate=copy.deepcopy(remote); candidate['version']=remote['version']+1
 assert candidate['id']==remote['id'] and candidate['version']>remote['version']
 print('public anonymous readback and version increment contract passed')
