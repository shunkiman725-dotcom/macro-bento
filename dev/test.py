"""公開版の通しテスト。必要: playwright, pillow, python-barcode, ffmpeg, Chrome"""
import pathlib,re,os,shutil,subprocess,time,json,http.server,threading,functools
from playwright.sync_api import sync_playwright
from PIL import Image
CHROME=os.environ.get('CHROME','/usr/bin/google-chrome')
ROOT=str(pathlib.Path(__file__).parent.parent)
if not os.path.exists('/tmp/bar.mjpeg'):
    import barcode;from barcode.writer import ImageWriter
    barcode.get('ean13','490123456789',writer=ImageWriter()).save('/tmp/bar');subprocess.run('ffmpeg -v error -y -loop 1 -i /tmp/bar.png -vf scale=700:-1,pad=1280:720:(ow-iw)/2:(oh-ih)/2:white,format=yuvj420p -t 1 -r 10 /tmp/bar.mjpeg'.split(),check=True)
shutil.rmtree('/tmp/site',ignore_errors=True);ig=shutil.ignore_patterns('.git');shutil.copytree(ROOT,'/tmp/site/bento',ignore=ig);shutil.copytree(ROOT,'/tmp/site/fb',ignore=ig);shutil.copytree(ROOT,'/tmp/site/ai',ignore=ig)
for d,c in(('bento',{'form':'','entry':''}),('fb',{'form':'TESTFORM_1234567890abcd','entry':'entry.111'}),('ai',{'form':'','entry':'','ai':'http://localhost:8299'})):
    open(f'/tmp/site/{d}/dev/config.json','w').write(json.dumps(c));subprocess.run(['python3',f'/tmp/site/{d}/dev/build.py'],check=True,stdout=subprocess.DEVNULL)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('localhost',8200),functools.partial(H,directory='/tmp/site'));threading.Thread(target=srv.serve_forever,daemon=True).start()
U='http://localhost:8200/bento/';ok=[]
def ck(n,c,i=''):ok.append(bool(c));print('OK ' if c else 'NG ',n,i)
with sync_playwright() as pw:
    ctx=pw.chromium.launch_persistent_context('/tmp/prof'+str(time.time()),executable_path=CHROME,headless=True,viewport={'width':375,'height':800},permissions=['camera','clipboard-read','clipboard-write'],accept_downloads=True,args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--use-file-for-fake-video-capture=/tmp/bar.mjpeg'])
    er=[];ext=[]
    def new():
        p=ctx.new_page();p.set_default_timeout(6000);p.on('pageerror',lambda e:er.append(str(e)[:300]));p.on('console',lambda m:m.type=='error' and er.append(m.text[:300]));p.on('request',lambda r:(not r.url.startswith(('http://localhost:8200','blob:','data:'))) and ext.append(r.url));return p
    p=new();s=lambda n:p.screenshot(path=f'/tmp/a_{n}.png')
    p.goto(U);p.wait_for_selector('#ob');p.wait_for_timeout(800);s('ob');ck('初回にアイコン追加の案内','ホーム画面' in p.inner_text('#ob'))
    for k,v in dict(by='2003',h='172',w='74',gw='70').items():p.fill('#p_'+k,v)
    p.click('[data-a=saveProf]');p.wait_for_selector('.box');s('home')
    p.click('#addb');ck('AI欄は出さない',p.locator('[data-a=view]').count()==3);p.fill('#q','さけ 焼き');p.wait_for_timeout(400);ck('成分表の検索',p.locator('[data-a=food]').count()>=3);p.click('[data-a=food] >> nth=0');p.click('[data-a=addFood]');p.wait_for_timeout(200)
    p.click('#addb');p.click('[data-v=bar]');s('bar0');p.click('[data-a=camGo]');p.wait_for_selector('[data-a=bcMan]',timeout=15000);ck('カメラをかざして読み取り','4901234567894' in p.inner_text('#av'));ck('カメラは止まる',p.evaluate('document.querySelectorAll("video").length')==0);s('miss')
    p.click('[data-a=bcMan]');p.fill('#m_n','テストバー');p.fill('#m_k','200');p.fill('#m_p','20');p.fill('#m_g','45');p.click('[data-a=man]');p.wait_for_timeout(300)
    p.click('#addb');p.click('[data-v=bar]');p.click('[data-a=camGo]');p.wait_for_selector('#pv',timeout=15000);ck('2回目はバーコードだけで出る',p.inner_text('#dt')=='テストバー' and '200 kcal' in p.inner_text('#pv'),p.inner_text('#pv').split('\n')[0]);p.click('[data-a=addFood]');p.wait_for_timeout(200)
    p.click('[data-a=sug]');ck('提案画面にAIの文言なし','AI' not in p.inner_text('#dbd'));s('sug');p.click('[data-a=close]')
    for t in('nut','trend','goal'):
        p.click(f'nav [data-v={t}]');p.wait_for_timeout(100);ck(f'{t}にAIの文言なし','AI' not in p.inner_text('main'))
    p.evaluate("scrollTo(0,99999)");p.wait_for_timeout(100);s('goal')
    with p.expect_download() as d:p.click('[data-a=bak]')
    d.value.save_as('/tmp/bk.json');j=json.load(open('/tmp/bk.json'));ck('バックアップの書き出し',len(j['days'])==1 and len(j['foods'])==1 and j['prof'],d.value.suggested_filename)
    with p.expect_download() as d:p.click('[data-a=csv]')
    ck('CSV保存',d.value.suggested_filename.endswith('.csv'))
    n=lambda:p.locator('main .ent[data-a=edit]').count()
    p.click('nav [data-v=today]');a=n();p.reload();p.wait_for_selector('.box');ck('開き直しても残る',n()==a==3,a)
    p.wait_for_timeout(1000);p.wait_for_timeout(500);ctx.set_offline(True);srv_ok=True;p.reload();p.wait_for_selector('.box');ck('圏外でも開ける',n()==3);p.click('#addb');p.fill('#q','さけ 焼き');p.wait_for_timeout(300);p.click('[data-a=food] >> nth=0');p.click('[data-a=addFood]');p.wait_for_timeout(200);ck('圏外でも記録',n()==4);ctx.set_offline(False)
    # 更新
    for f in('index.html','sw.js'):
        q=f'/tmp/site/bento/{f}';t=open(q).read();v=re.search(r"2026\.\d\d\.\d\d-\w{6}",t).group(0);t=t.replace(v,'2027.01.01-newver');t=t.replace('>1問だけ','>1問だけ');open(q,'w').write(t)
    p.click('#addb');p.evaluate("navigator.serviceWorker.getRegistration().then(r=>r.update())");p.wait_for_timeout(2500);ck('入力中は勝手に読み直さない',p.evaluate('APP_VERSION')!='2027.01.01-newver' and p.is_visible('#q'));p.click('[data-a=close]');p.wait_for_timeout(3500);p.wait_for_selector('.box');ck('新しい版が自動で反映',p.evaluate('APP_VERSION')=='2027.01.01-newver',p.evaluate('APP_VERSION'));ck('更新しても記録が残る',n()==4)
    # 引き継ぎ
    p.click('nav [data-v=goal]');p.click('[data-a=wipe]');p.click('[data-a=wipeGo]');p.wait_for_selector('#ob');ck('すべて消す',1);p.click('[data-a=rst]');p.set_input_files('#rs_f',{'name':'x.json','mimeType':'application/json','buffer':b'{"a":1}'});p.wait_for_timeout(150);ck('違うファイルを断る','ではない' in p.inner_text('#rs_e'));p.set_input_files('#rs_f','/tmp/bk.json');p.wait_for_selector('.cP b');p.wait_for_timeout(200);ck('バックアップから復元',n()==3)
    j['days']={'2026-12-20':{'d':'2026-12-20','e':{'z':{'n':'<img src=x onerror=window.__x=1>','g':'"><img src=x onerror=window.__x=1>','kcal':'<b>','p':1,'f':1,'c':1,'m':1}}}};p.click('nav [data-v=goal]');p.click('[data-a=rst]');p.fill('#rs_t',json.dumps(j));p.click('[data-a=rstGo]');p.wait_for_timeout(200);p.click('nav [data-v=today]');[p.click('[data-a=day][data-v="-1"]') for _ in range(3)];p.wait_for_timeout(100);x=p.locator('main .ent[data-a=edit]');x.first.click() if x.count() else None;ck('細工されたファイルでも安全',not p.evaluate('window.__x'));p.keyboard.press('Escape')
    # 声
    p.click('nav [data-v=goal]');p.click('main [data-a=fb]');s('fb');p.fill('#fb_t','よい');p.click('[data-a=fbCopy]');p.wait_for_timeout(100);ck('声のコピー','よい' in p.evaluate('navigator.clipboard.readText()'))
    ck('外部への通信なし',not ext,ext[:3]);ck('エラーなし',not er,er[:4])
    m=ctx.new_cdp_session(p).send('Page.getAppManifest');ck('アプリの設定ファイル',not m['errors'],m['errors']);i=ctx.new_cdp_session(p).send('Page.getInstallabilityErrors');print('  インストール条件',i)
    for w in(320,720):
        p.set_viewport_size({'width':w,'height':800});p.evaluate("document.querySelector('#dlg').open&&document.querySelector('[data-a=close]').click()")
        for t in('today','goal'):p.click(f'nav [data-v={t}]');ck(f'横はみ出しなし{w}{t}',p.evaluate('document.documentElement.scrollWidth')==w)
    ctx.close()
    b=pw.chromium.launch(executable_path=CHROME)
    for n_,ua in(('iphone','Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605.1.15 Version/26.0 Mobile/15E148 Safari/604.1'),('line','Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari Line/15.0')):
        q=b.new_context(user_agent=ua,viewport={'width':375,'height':800}).new_page();q.goto(U);q.wait_for_selector('#ob');q.wait_for_timeout(300);q.screenshot(path=f'/tmp/a_{n_}.png');print('  ',n_,q.inner_text('#ob .note').replace('\n',' ')[:150])
    b.close()

# 声の送信
from urllib.parse import parse_qs
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=CHROME);c=b.new_context(viewport={'width':375,'height':800});p=c.new_page();p.set_default_timeout(6000);got=[];er=[];down=[False]
    def h(r):
        if down[0]:return r.abort()
        got.append((r.request.url,parse_qs(r.request.post_data or '')));r.fulfill(status=200,body='ok')
    c.route('https://docs.google.com/**',h);p.on('pageerror',lambda e:er.append(str(e)));p.on('console',lambda m:'Content Security' in m.text and er.append(m.text))
    p.goto('http://localhost:8200/fb/');p.wait_for_selector('#ob')
    for k,v in dict(by='2003',h='172',w='74').items():p.fill('#p_'+k,v)
    p.click('[data-a=saveProf]');p.wait_for_selector('.cP b');ck('開いただけでは何も送らない',not got)
    p.click('main [data-a=fb]');p.screenshot(path='/tmp/a_send.png');ck('AIが読むことを説明','AI' in p.inner_text('#dbd') and p.locator('[data-a=fbCopy]').count()==0)
    p.click('[data-a=fk] >> nth=0');p.fill('#fb_t','朝食に&=30秒\nかかる');p.click('[data-a=fbSend]');p.wait_for_timeout(400);t=got[0][1]['entry.111'][0] if got else '';ck('そのまま受付に届く',len(got)==1 and '朝食に&=30秒\nかかる' in t and '[記録に時間がかかる]' in t and got[0][0].endswith('/TESTFORM_1234567890abcd/formResponse'),t);ck('体重などは含まない','74' not in t.split('ID:')[0] and '172' not in t)
    down[0]=True;p.fill('#fb_t','圏外の声');p.click('[data-a=fbSend]');p.wait_for_timeout(400);ck('送れないときは取っておく','送信待ち' in p.inner_text('#dbd'));down[0]=False;p.reload();p.wait_for_selector('.cP b');p.wait_for_timeout(500);ck('次に開くと自動で送る',len(got)==2 and '圏外の声' in str(got[1]));p.reload();p.wait_for_timeout(600);ck('二重に送らない',len(got)==2);ck('エラーなし(声)',not er,er[:2]);b.close()
# 写真AI
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=CHROME);c=b.new_context(viewport={'width':375,'height':800});p=c.new_page();p.set_default_timeout(6000);req=[];er=[];st={'left':3,'err':None}
    def h(r):
        q=json.loads(r.request.post_data);req.append(q);H={'Access-Control-Allow-Origin':'*'};f=lambda s,o:r.fulfill(status=s,headers=H,json=o)
        if q['code']!='good-code-1':return f(401,{'error':'code'})
        if q.get('check'):return f(200,{'left':st['left']})
        if st['err']:return f(429,{'error':st['err'],'left':0})
        if not q.get('prev'):st['left']-=1
        f(200,{'items':[{'name':'唐揚げ<b>','g':150,'kcal':460,'p':36,'f':27,'c':20,'salt_g':3,'iron_mg':1}],'questions':[] if q.get('prev') else [{'q':'ご飯の量は？','options':['普通','大盛り']}],'note':'油を含む','left':st['left']})
    c.route('http://localhost:8299/**',h);p.on('pageerror',lambda e:er.append(str(e)));p.on('console',lambda m:'Content Security' in m.text and er.append(m.text))
    p.goto('http://localhost:8200/ai/');p.wait_for_selector('#ob')
    for k,v in dict(by='2003',h='172',w='74').items():p.fill('#p_'+k,v)
    p.click('[data-a=saveProf]');p.wait_for_selector('.cP b');p.click('#addb');p.click('[data-a=view][data-v=ai]');p.screenshot(path='/tmp/a_code.png');ck('コードがないと使えない',p.locator('#ph').count()==0 and 'Anthropic' in p.inner_text('#av'))
    p.fill('#cd','wrong');p.click('[data-a=cdGo]');p.wait_for_timeout(200);ck('違うコードを断る','違うか' in p.inner_text('#av'));p.fill('#cd','good-code-1');p.click('[data-a=cdGo]');p.wait_for_selector('#ph',state='attached');ck('正しいコードで開く','あと3回' in p.inner_text('#av'))
    Image.effect_noise((3000,2000),90).convert('RGB').save('/tmp/big.jpg');p.set_input_files('#ph','/tmp/big.jpg');p.wait_for_selector('.pick img');p.fill('#at','大盛り');n=len(req);p.click('[data-a=askAI]');p.wait_for_selector('[data-a=addAI]');q=req[-1];ck('写真を縮めて送る',q['img'].startswith('/9j/') and len(q['img'])<1500000 and q['text']=='大盛り' and len(req)==n+1,len(q['img']));ck('結果と残り回数','460' in p.inner_text('#av') and 'あと2回' in p.inner_text('#av'));p.screenshot(path='/tmp/a_ai.png')
    p.click('[data-a=ans] >> nth=1');p.click('[data-a=reask]');p.wait_for_timeout(300);ck('答えを反映',req[-1]['ans']=={'ご飯の量は？':'大盛り'} and req[-1]['prev'][0]['kcal']==460);p.click('[data-a=addAI]');p.wait_for_timeout(300);ck('記録できる・無害化','唐揚げ<b>' in p.inner_text('main .ent[data-a=edit]'))
    st['err']='daily';p.click('#addb');p.fill('#q','謎の定食');p.click('[data-a=aiText]');p.wait_for_timeout(300);ck('上限の案内','使い切りました' in p.inner_text('#av'));p.click('[data-a=close]')
    p.reload();p.wait_for_selector('.cP b');p.click('nav [data-v=goal]');ck('送り先を説明','Anthropic' in p.inner_text('main'));p.click('[data-a=cdOff]');p.click('#addb');p.click('[data-a=view][data-v=ai]');ck('コードを消せる',p.locator('#cd').count()==1);ck('エラーなし(写真AI)',not er,er[:2]);b.close()
# 量の選択・栄養の判定・案内（時刻を固定して試す）
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=CHROME)
    def at(when,seed=0,js=''):
        c=b.new_context(viewport={'width':375,'height':800},timezone_id='Asia/Tokyo');p=c.new_page();p.set_default_timeout(6000);p.er=[];p.on('pageerror',lambda e:p.er.append(str(e)));p.clock.install(time=when);p.add_init_script(js or '0');p.goto('http://localhost:8200/bento/');p.wait_for_selector('#ob')
        for k,v in dict(by='2003',h='172',w='74').items():p.fill('#p_'+k,v)
        p.click('[data-a=saveProf]');p.wait_for_selector('.cP b')
        if seed:
            p.evaluate("""n=>new Promise(ok=>{const r=indexedDB.open('macro-bento');r.onsuccess=()=>{const t=r.result.transaction('kv','readwrite'),s=t.objectStore('kv');for(let i=1;i<=n;i++){const d=new Date(Date.now()+9*36e5-i*864e5).toISOString().slice(0,10);s.put({d,e:{a:{n:'ごはん（白米）',g:300,kcal:468,p:7.5,f:.9,c:111,m:1,at:1}}},'days/'+d)}t.oncomplete=ok}})""",seed);p.reload();p.wait_for_selector('.cP b')
        return p
    def add(p,q):p.click('#addb');p.fill('#q',q);p.click('[data-a=food] >> nth=0')
    p=at('2026-12-23T12:00:00+09:00');add(p,'しょうゆラーメン');k=lambda:int(re.search(r'([\d,]+) kcal',p.inner_text('#pv')).group(1).replace(',',''));a=k();p.screenshot(path='/tmp/a_dv.png');p.click('[data-v="p,残す"]');r_=k();p.click('[data-v="z,大盛り"]');big=k();ck('汁と大盛りで変わる',r_<a<big+200 and big>r_+100,(a,r_,big));ck('塩分も減る',float(re.search(r'塩分 ([\d.]+)',p.inner_text('#pv')).group(1))<4)
    p.click('[data-a=addFood]');p.wait_for_timeout(200);ck('選んだ量の名前で残る','しょうゆラーメン（大盛り・汁残す）' in p.inner_text('main .ent[data-a=edit]'));p.click('main .ent[data-a=edit]');ck('あとからも選び直せる',p.get_attribute('[data-v="z,大盛り"]','aria-pressed')=='true');p.click('[data-v="p,全部"]');p.click('[data-a=saveEdit]');p.wait_for_timeout(200);x=p.inner_text('main .ent[data-a=edit]');ck('直した量で保存','汁残す' not in x and str(big) not in x,x.replace('\n',' '))
    add(p,'牛丼');ck('丼に汁の欄は出ない',p.locator('[data-v="z,大盛り"]').count()==1 and p.locator('[data-v="p,残す"]').count()==0);p.click('[data-a=close]');add(p,'バナナ');ck('ふつうの食品には出ない',p.locator('#dv').count()==0);p.click('[data-a=close]')
    ck('初回の体重だけなら言わない','体重もつけて' not in p.inner_text('.bub'))
    p.click('nav [data-v=nut]');n=lambda:p.inner_text('main');ck('栄養は7日平均から',p.get_attribute('[data-a=nr][data-v="7"]','aria-pressed')=='true' and '不足ぎみ' not in n() and '明日から' in n());p.click('main .st>button[data-a=nr]');ck('昼は途中経過だけ','途中経過' in n() and '不足ぎみ' not in n() and '補いやすい' not in n());p.screenshot(path='/tmp/a_nut.png');ck('エラーなし(昼)',not p.er,p.er[:2])
    p=at('2026-12-23T21:30:00+09:00');add(p,'バナナ');p.click('[data-a=addFood]');p.wait_for_timeout(200);p.click('nav [data-v=nut]');p.click('[data-a=nr][data-v="1"]');ck('夜は判定する','不足ぎみ' in n())
    p=at('2026-12-23T12:00:00+09:00',2);p.click('nav [data-v=nut]');ck('2日分では判定しない','3日分たまると' in n() and '不足ぎみ' not in n())
    p=at('2026-12-23T12:00:00+09:00',8);ck('7日分でバックアップの案内','書き出す' in p.inner_text('main') and '8日分' in p.inner_text('main'));p.click('[data-a=hush][data-v=nobak]');p.reload();p.wait_for_selector('.cP b');ck('あとでで消える',p.locator('[data-v=nobak]').count()==0)
    ck('追加の案内は最初は出る',p.locator('main ol').count()==1);p.click('[data-a=hush][data-v=noinst]');p.reload();p.wait_for_selector('.cP b');ck('閉じたら出ない',p.locator('main ol').count()==0);p.click('nav [data-v=goal]');ck('目標には残る',p.locator('main ol').count()>=1);ck('保存の状態を表示','容量' in p.inner_text('main'))
    p.click('nav [data-v=nut]');p.click('[data-a=nr][data-v="7"]');t_=p.locator('main section >> nth=1').inner_text();ck('補いやすい食品に主食を出さない',not re.search('じゃがいも|スパゲッティ|めん',t_),t_.replace('\n',' ')[:90]);ck('エラーなし(案内)',not p.er,p.er[:2])
    p=at('2026-12-23T12:00:00+09:00',0,"window.__pk=0;navigator.storage.persisted=async()=>false;navigator.storage.persist=async()=>{window.__pk++;return true}");p.wait_for_timeout(200);ck('消されにくい設定を頼む',p.evaluate('__pk')>=1);p.click('nav [data-v=goal]');p.wait_for_timeout(200);ck('効いていると表示','消されにくい' in p.inner_text('main'));p.set_viewport_size({'width':320,'height':700});add(p,'しょうゆラーメン');ck('320pxでもはみ出さない',p.evaluate("document.querySelector('#dlg').scrollWidth<=document.querySelector('#dlg').clientWidth"))
    b.close()
print(sum(ok),'/',len(ok))
