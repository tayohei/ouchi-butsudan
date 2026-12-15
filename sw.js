// おうち仏壇：オフラインでも開けるようにするキャッシュ
// Cloudflare Pages は /index.html を / へリダイレクトするため、
// リダイレクトを含む応答は保存・返却しない（iOS Safari はそれを拒否して開けなくなる）。
const CACHE='otera-butsudan-v2';
const FILES=['./','./manifest.webmanifest','./icon-180.png','./icon-192.png','./icon-512.png'];

// リダイレクトを経た応答を、リダイレクト情報のない応答に作り直す
async function clean(res){
  if(!res||!res.redirected)return res;
  const body=await res.blob();
  return new Response(body,{status:res.status,statusText:res.statusText,headers:res.headers});
}

self.addEventListener('install',e=>{
  e.waitUntil((async()=>{
    const c=await caches.open(CACHE);
    for(const f of FILES){try{const r=await clean(await fetch(f,{cache:'reload'}));if(r.ok)await c.put(f,r)}catch(err){}}
    await self.skipWaiting();
  })());
});

self.addEventListener('activate',e=>{
  e.waitUntil((async()=>{
    for(const k of await caches.keys())if(k!==CACHE)await caches.delete(k);
    await self.clients.claim();
  })());
});

self.addEventListener('fetch',e=>{
  const req=e.request;
  if(req.method!=='GET')return;
  // ページを開くとき：ネット優先（更新がすぐ届く）。つながらなければ保存した本体
  if(req.mode==='navigate'){
    e.respondWith((async()=>{
      try{
        const r=await clean(await fetch(req));
        if(r.ok){const c=await caches.open(CACHE);await c.put('./',r.clone())}
        return r;
      }catch(err){
        return (await caches.match('./'))||Response.error();
      }
    })());
    return;
  }
  // それ以外（アイコン・フォントなど）：保存済みを優先し、裏で更新
  e.respondWith((async()=>{
    const hit=await caches.match(req);
    const net=fetch(req).then(async r=>{
      const ok=await clean(r);
      if(ok&&(ok.ok||ok.type==='opaque')){const c=await caches.open(CACHE);await c.put(req,ok.clone())}
      return ok;
    }).catch(()=>hit);
    return hit||net;
  })());
});
