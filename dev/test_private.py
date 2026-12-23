"""持ち主専用版（Claudeのアーティファクト）で dev/src.html がそのまま動くかのテスト。保存とAIは模擬。使い方: python3 dev/test_private.py"""
import os,pathlib,shutil,threading,functools,http.server
from playwright.sync_api import sync_playwright
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome');R=pathlib.Path(__file__).parent.parent
S=pathlib.Path('/tmp/private');shutil.rmtree(S,ignore_errors=True);S.mkdir();shutil.copy(R/'dev/src.html',S/'index.html');shutil.copy(R/'foods.json',S)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
v=http.server.ThreadingHTTPServer(('localhost',8201),functools.partial(H,directory=str(S)));threading.Thread(target=v.serve_forever,daemon=True).start()
stub='''
window.__db={};const subs=[];const mg=(a,b)=>{const o={...a};for(const k in b)o[k]=b[k]&&typeof b[k]=='object'&&!Array.isArray(b[k])?mg(o[k]||{},b[k]):b[k];return o};
const D=window.__db,snap=p=>({id:p.split('/').pop(),exists:p in D,data:()=>D[p],metadata:{fromCache:false}});
const fire=()=>subs.forEach(f=>f());const doc=p=>{if(p.split('/').length%2)throw TypeError(p);return{get:async()=>snap(p),set:async v=>{D[p]=JSON.parse(JSON.stringify(v));fire()},update:async v=>{if(!(p in D))throw{code:'invalid_argument'};D[p]=mg(D[p],JSON.parse(JSON.stringify(v)));fire()},delete:async()=>{delete D[p];fire()},onSnapshot(n){const f=()=>n(snap(p));subs.push(f);setTimeout(f,5)}}};
const col=p=>{if(!(p.split('/').length%2))throw TypeError(p);const q={where:()=>q,orderBy:()=>q,limit:()=>q,onSnapshot(n){const f=()=>n({docs:Object.keys(D).filter(k=>k.startsWith(p+'/')).map(snap),metadata:{fromCache:false}});subs.push(f);setTimeout(f,5)}};return q};
const sample=async()=>({});sample.limits=async()=>({images:{maxCount:4},webSearch:true});sample.json=async(p,o)=>{window.__last=[p,Object.keys(o)];if(/JAN|栄養成分表示/.test(p))return{found:true,name:'テスト菓子<b>',serving_label:'1袋',serving_g:60,kcal:331,p:3,f:21,c:32,url:'https://example.com/a'};return{items:[{name:'唐揚げ',g:150,kcal:460,p:36,f:27,c:20},{name:'ご飯',g:200,kcal:312,p:5,f:.6,c:74}],questions:/答えを反映/.test(p)?[]:[{q:'ご飯の量は？',options:['小盛り','普通','大盛り']}],note:'揚げ油を含む'}};
window.claude={use:async n=>({db:{doc,collection:col},user:{id:async()=>'u1'},sample,downloads:{save:async a=>window.__csv=a}})[n]??null};
'''
ok=[]
def ck(n,c,i=''):ok.append(bool(c));print('OK ' if c else 'NG ',n,i)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=CHROME);p=b.new_page(viewport={'width':375,'height':800});p.set_default_timeout(6000);er=[];p.on('pageerror',lambda e:er.append(str(e)[:300]));p.route('**/fonts.*/**',lambda r:r.abort());p.add_init_script(stub);p.goto('http://localhost:8201/');p.wait_for_selector('#ob')
    for k,x in dict(by='2003',h='172',w='74').items():p.fill('#p_'+k,x)
    p.click('[data-a=saveProf]');p.wait_for_selector('.cP b');ck('Claude側に保存',p.evaluate("Object.keys(__db).some(k=>k.startsWith('data/users/u1/'))"))
    p.click('#addb');p.click('[data-a=view][data-v=ai]');ck('写真AIは招待コードなしで使える',p.locator('#ph').count()==1 and p.locator('#cd').count()==0);p.fill('#at','唐揚げとご飯');p.click('[data-a=askAI]');p.wait_for_selector('[data-a=addAI]');p.click('[data-a=addAI]');p.wait_for_timeout(300);ck('AIの結果を記録',p.locator('main .ent[data-a=edit]').count()==2)
    p.click('#addb');p.fill('#q','納豆');p.click('[data-a=food] >> nth=0');p.click('[data-a=addFood]');p.wait_for_timeout(200);ck('検索から記録',p.locator('main .ent[data-a=edit]').count()==3)
    p.click('[data-a=sug]');ck('AIの献立提案がある',p.locator('[data-a=sugAI]').count()==1);p.click('[data-a=close]')
    for t in('nut','trend','goal'):p.click(f'nav [data-v={t}]');p.wait_for_timeout(150);ck(t+'が開く',len(p.inner_text('main'))>100 and p.evaluate('document.documentElement.scrollWidth')==375)
    x=p.inner_text('main');ck('独立版だけの案内が出ない','ホーム画面' not in x and 'Safari' not in x);ck('エラーなし',not er,er[:2]);b.close()
print(sum(ok),'/',len(ok))
