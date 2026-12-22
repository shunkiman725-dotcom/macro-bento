"""dev/src.html と dev/sw.js から、公開用の index.html と sw.js を作る。使い方: python3 dev/build.py"""
import re,hashlib,json,datetime,pathlib
D=pathlib.Path(__file__).parent;O=D.parent
s=(D/'src.html').read_text();sw=(D/'sw.js').read_text();c=json.loads((D/'config.json').read_text())
c.setdefault('ai','')
if c['ai']:assert re.fullmatch(r'https://[a-z0-9-]+(\.[a-z0-9-]+)?\.workers\.dev|http://localhost:\d+',c['ai'])
if c['form']:assert re.fullmatch(r'[\w-]{20,}',c['form']) and re.fullmatch(r'entry\.\d+',c['entry'])
h=hashlib.sha256((s+sw+json.dumps(c)+(O/'foods.json').read_text()+(O/'zxing.js').read_text()+(O/'manifest.webmanifest').read_text()+pathlib.Path(__file__).read_text()).encode()+b''.join((O/f'icon-{n}.png').read_bytes() for n in(180,192,512))).hexdigest()[:6]
v=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y.%m.%d')+'-'+h
s=re.sub(r'<link rel="stylesheet" href="https://fonts[^>]*>\n','',s);s=re.sub(r'<meta name="claude:search".*?>\n','',s)
s=s.replace('content="width=device-width,initial-scale=1"','content="width=device-width,initial-scale=1,viewport-fit=cover"',1)
fb=f"window.FB_FORM={json.dumps({k:c[k] for k in('form','entry')})};" if c['form'] else ''
ai=f"window.AI_URL={json.dumps(c['ai'])};" if c['ai'] else ''
head=f'''<meta http-equiv="Content-Security-Policy" content="default-src 'self';script-src 'self' 'unsafe-inline';style-src 'self' 'unsafe-inline';img-src 'self' blob: data:;media-src 'self' blob:;connect-src 'self'{' https://docs.google.com' if fb else ''}{' '+c['ai'] if ai else ''};base-uri 'none';form-action 'none'">
<meta name="description" content="食事と体重を記録し、毎週の目標を自動で調整する栄養管理アプリ。記録はスマホの中だけに保存します。">
<meta name="robots" content="noindex"><meta name="referrer" content="no-referrer"><meta name="theme-color" content="#b3261e">
<link rel="manifest" href="manifest.webmanifest"><link rel="icon" href="icon-192.png"><link rel="apple-touch-icon" href="icon-180.png">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="マクロ弁当">
<script>window.STANDALONE=true;window.APP_VERSION='{v}';{fb}{ai}</script>
<style>html main{{padding-bottom:calc(110px + env(safe-area-inset-bottom,0px))}}html .hero{{padding-top:calc(12px + env(safe-area-inset-top,0px))}}html .db{{padding-bottom:calc(40px + env(safe-area-inset-bottom,0px))}}html #toast{{bottom:calc(86px + env(safe-area-inset-bottom,0px))}}</style>
</head>'''
assert s.count('</head>')==1;s=s.replace('</head>',head);assert 'https://fonts' not in s
(O/'index.html').write_text(s);(O/'sw.js').write_text(sw.replace('__V__',v));print(v)
