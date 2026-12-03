(() => {
  // Telegram puts its signed launch data in the fragment on a fresh WebView.
  // Restored views without a fragment use the SDK and the normal request path.
  const initData = new URLSearchParams(location.hash.slice(1)).get('tgWebAppData');
  if (!initData) return;
  const launch = new URLSearchParams(initData).get('hash');
  if (!launch) return;
  const headers = {'Content-Type': 'application/json'};
  try {
    const saved = JSON.parse(sessionStorage.getItem('sunpark:session:v1'));
    if (saved?.launch === launch && typeof saved.token === 'string') {
      headers['X-Sunpark-Session'] = saved.token;
    }
  } catch (_) {}
  const response = fetch('/api/app', {
    method: 'POST', headers, cache: 'no-store',
    body: JSON.stringify({operation: 'bootstrap', compact: true, init_data: initData})
  }).catch(() => null);
  window.sunparkLaunch = {initData, response};
})();
