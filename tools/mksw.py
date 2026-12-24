import os,json
files=['./','index.html','manifest.webmanifest']
for d in ('js','lib','img','pdf'): files+=[f'{d}/{x}' for x in sorted(os.listdir(d)) if x!='catalog.json']
open('sw.js','w').write("""// Guarda la app y las plantillas en el teléfono para usarla sin señal. Al publicar cambios, subir la versión en js/version.js.
importScripts('js/version.js');
const V = APPV, FILES = %s;
const fill = async () => { const c = await caches.open(V); const have = new Set((await c.keys()).map((r) => r.url)); await Promise.all(FILES.filter((f) => !have.has(new URL(f, self.registration.scope).href)).map((f) => c.add(new Request(f, { cache: 'reload' })))); };
self.addEventListener('install', (e) => e.waitUntil(fill().then(() => self.skipWaiting())));
// Sólo borra versiones viejas de esta app (otras apps comparten el mismo dominio)
self.addEventListener('activate', (e) => e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k.startsWith('mtto-tgs-') && k !== V).map((k) => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('message', (e) => { if (e.data === 'completar') e.waitUntil(fill().catch(() => {})); });
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith(caches.open(V).then((c) => c.match(e.request, { ignoreSearch: true })).then((hit) => hit || fetch(e.request)));
});
""" % json.dumps(files))
