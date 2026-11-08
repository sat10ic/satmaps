// QA adapter: mount the exact source component into the existing built MARKET.
// This avoids rebuilding the unrelated full app beyond the owner's memory cap.
import { createRoot } from 'react-dom/client';
import { FlowPanel } from './src/views/market/FlowPanel';
function mount() {
  const host = document.querySelector('.mm-scroll');
  if (!host || document.getElementById('flowp1-preview')) return;
  const node = document.createElement('div');
  node.id = 'flowp1-preview';
  host.prepend(node);
  createRoot(node).render(<FlowPanel />);
}
new MutationObserver(mount).observe(document.body, { childList: true, subtree: true });
mount();
