// Earnings Pulse page snapshot - paste into the DevTools Console on https://earningspulse.ai/earnings
// (current month) or https://earningspulse.ai/earnings?week=-6 (previous month), then press Enter.
// It picks the page's largest inline <script> (the Next.js payload that carries every filing record on the
// page) and saves it as ep_page_<date>_<view>.txt. Move the file into
// SatMaps/design/data/feeds/_snapshots/ and run: python tools/feeds/earnings_restore.py
// Nothing is sent anywhere: the file is built and downloaded locally in your browser.
(() => {
  const big = [...document.scripts].map(s => s.textContent || '').sort((a, b) => b.length - a.length)[0];
  if (!big || !big.includes('eps_yoy')) { console.error('No filing payload found on this page - did it finish loading?'); return; }
  const view = new URLSearchParams(location.search).get('week') ?? 'cur';
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([big], { type: 'text/plain' }));
  a.download = 'ep_page_' + new Date().toISOString().slice(0, 10) + '_week' + view + '.txt';
  document.body.appendChild(a); a.click(); a.remove();
  console.log('saved', a.download, big.length, 'chars');
})();
