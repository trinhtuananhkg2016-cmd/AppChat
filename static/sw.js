self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(clients.claim()));
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || !e.request.url.startsWith(self.location.origin)) return;
  e.respondWith(
    fetch(e.request).then(res => {
      const cp = res.clone();
      caches.open('appchat-v2').then(c => c.put(e.request, cp));
      return res;
    }).catch(() => caches.match(e.request))
  );
});
self.addEventListener('push',e=>{const d=e.data?e.data.json():{title:'AppChat',body:'Tin nhan moi'};e.waitUntil(self.registration.showNotification(d.title,{body:d.body,icon:'https://flaticon.com'}));});self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil(clients.openWindow('/'));});