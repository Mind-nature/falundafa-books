var CACHE_NAME = 'falundafa-books-v5';
var PRECACHE = [
  '/falundafa-books/',
  '/falundafa-books/index.html',
  '/falundafa-books/icon-192.png',
  '/falundafa-books/icon-512.png',
  '/falundafa-books/favicon.svg',
  '/falundafa-books/favicon.png'
];

self.addEventListener('install', function(e) {
  e.waitUntil(
    caches.open(CACHE_NAME).then(function(cache) {
      return cache.addAll(PRECACHE);
    })
  );
  self.skipWaiting();
});

self.addEventListener('activate', function(e) {
  e.waitUntil(
    caches.keys().then(function(names) {
      return Promise.all(
        names.filter(function(name) { return name !== CACHE_NAME; })
             .map(function(name) { return caches.delete(name); })
      );
    }).then(function() {
      return caches.open(CACHE_NAME);
    }).then(function(cache) {
      // 舊版替每個 ?book=… 網址各存了一份首頁，現在共用一份，那些用不到了
      return cache.keys().then(function(stored) {
        return Promise.all(
          stored.filter(function(r) { return /\/falundafa-books\/(index\.html)?\?/.test(r.url); })
                .map(function(r) { return cache.delete(r); })
        );
      });
    })
  );
  self.clients.claim();
});

// 先用網路上最新的；連不上，才用手機裡存的那份（看過的頁面都會存）。
// 自己網站的檔案等 3 秒還沒回應（有訊號卻連不動），也先用存的，網路晚點回來會再更新那份。
// 別的網站（Google 備份、還原）不限時，才不會拿到舊的備份。
self.addEventListener('fetch', function(e) {
  var url = new URL(e.request.url);
  var ownFile = url.origin === location.origin;
  // 首頁後面不管接什麼（?book=1&ch=5）都是同一個檔案，共用一份；斷網時在哪一頁重新整理都打得開
  var isHome = ownFile && e.request.mode === 'navigate' && /^\/falundafa-books\/(index\.html)?$/.test(url.pathname);
  var key = isHome ? url.pathname : e.request;

  var saved, timer;
  var online = fetch(e.request).then(function(response) {
    clearTimeout(timer);
    // Cache successful responses
    if (response.ok) {
      var clone = response.clone();
      saved = caches.open(CACHE_NAME).then(function(cache) {
        return cache.put(key, clone);
      });
    }
    return response;
  });
  var tooSlow = new Promise(function(resolve) {
    if (ownFile) timer = setTimeout(function() {
      caches.match(key).then(function(stored) { if (stored) resolve(stored); });
    }, 3000);
  });

  e.respondWith(Promise.race([online.catch(function() { return caches.match(key); }), tooSlow]));
  e.waitUntil(online.then(function() { return saved; }).catch(function() {})); // 先用了存的，也要等到網路回應、真的存好
});
