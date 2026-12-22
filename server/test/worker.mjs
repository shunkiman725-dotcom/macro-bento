import {Miniflare,Response} from 'miniflare';import fs from 'fs';
let mode='ok',sent=[];const O='https://shunkiman725-dotcom.github.io';
const good={items:[{name:'唐揚げ',g:150,kcal:460,p:36,f:27,c:20,salt_g:3}],questions:[{q:'ご飯の量は？',options:['普通','大盛り']}],note:'x'};
const mf=new Miniflare({modules:true,script:fs.readFileSync(new URL('../src/index.js',import.meta.url),'utf8'),compatibilityDate:'2025-09-01',d1Databases:['DB'],bindings:{ORIGIN:O,DAILY:'3',TOTAL:'8',ANTHROPIC_API_KEY:'dummy',INVITE_CODES:'aaaaaaaa1, bbbbbbbb2 cccccccc3,short'},
 outboundService:async r=>{sent.push({u:r.url,h:r.headers.get('x-api-key'),b:await r.json()});if(mode=='down')return new Response('{}',{status:529});if(mode=='credit')return new Response('{"error":{"message":"credit balance is too low"}}',{status:400});return Response.json({stop_reason:mode=='cut'?'max_tokens':'end_turn',content:[{type:'thinking',thinking:''},{type:'text',text:JSON.stringify(good)}]})}});
const post=async(b,h={})=>{const r=await mf.dispatchFetch('https://w.dev/',{method:'POST',headers:{Origin:O,'CF-Connecting-IP':h.ip||'1.1.1.1',...(h.o?{Origin:h.o}:{})},body:JSON.stringify(b)});return[r.status,await r.json()]};
let ok=0,n=0;const ck=(t,c,i='')=>{n++;c&&ok++;console.log(c?'OK ':'NG ',t,i)};const A='aaaaaaaa1',img='/9j/'+'A'.repeat(100);
ck('違うサイトから拒否',(await post({code:A,text:'x'},{o:'https://evil.example'}))[0]==403);
ck('コードなし拒否',(await post({text:'x'}))[0]==401);ck('短いコードは無効',(await post({code:'short',text:'x'}))[0]==401);ck('正しいコードの確認',(await post({code:A,check:1}))[1].left==3);ck('確認ではAPIを呼ばない',!sent.length);
let r=await post({code:A,img,text:'大盛り'});ck('写真の計算',r[0]==200&&r[1].items[0].kcal==460&&r[1].left==2,JSON.stringify(r[1]).slice(0,80));ck('送る内容',sent[0].b.model=='claude-haiku-5-5'&&sent[0].b.messages[0].content[0].type=='image'&&sent[0].u.endsWith('/v1/messages')&&!('temperature'in sent[0].b));
r=await post({code:A,img,prev:[1],ans:{a:'b'}});ck('答え直しは回数を減らさない',r[1].left==2);
ck('画像でない物を拒否',(await post({code:A,img:'<svg>'}))[0]==400);
mode='down';r=await post({code:A,img});ck('AIの不調は回数を戻す',r[0]==502&&(await post({code:A,check:1}))[1].left==2);mode='credit';ck('残高切れを区別',(await post({code:A,img}))[1].error=='credit');mode='ok';
const m=await Promise.all(Array.from({length:8},()=>post({code:A,img})));ck('同時に連打しても3回まで',m.filter(x=>x[0]==200).length==2,m.map(x=>x[0]).join());
ck('4回目は断る',(await post({code:A,img}))[1].error=='daily');ck('別の人は使える',(await post({code:'bbbbbbbb2',img}))[0]==200);
for(let i=0;i<8;i++)await post({code:'bbbbbbbb2',img}),await post({code:'cccccccc3',img});ck('全体の上限で止まる',sent.length<=8+2,sent.length);
for(let i=0;i<25;i++)await post({code:'zzzzzzzz'+i},{ip:'9.9.9.9'});ck('コードの総当たりを止める',(await post({code:'zz'},{ip:'9.9.9.9'}))[1].error=='tries');ck('鍵が返答に出ない',!JSON.stringify(r).includes('dummy'));
console.log(ok,'/',n);await mf.dispose();
