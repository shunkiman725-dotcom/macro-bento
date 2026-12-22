/* 新しい版を置くと VERSION が変わり、開いている人にも自動で届く */
const VERSION='2026.12.23-be063d',C='macro-bento-'+VERSION,FILES=['./','index.html','manifest.webmanifest','foods.json','zxing.js','icon-192.png','icon-512.png','icon-180.png'];
addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))).then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('macro-bento-')&&n!=C).map(n=>caches.delete(n)))).then(()=>clients.claim())));
addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!='GET'||u.origin!=location.origin)return;
 e.respondWith(caches.open(C).then(async c=>(await c.match(e.request.mode=='navigate'?'index.html':e.request,{ignoreSearch:true}))||fetch(e.request)))});
