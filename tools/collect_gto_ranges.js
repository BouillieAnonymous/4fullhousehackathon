/**
 * GTO Range Collector — Playwright script for freebetrange.com
 *
 * Semi-automated extraction of GTO preflop charts from freebetrange.com.
 *
 * HOW IT WORKS:
 *  1. Opens a browser window to freebetrange.com
 *  2. You log in manually
 *  3. Navigate to each range in the GTO Library
 *  4. For each spot, use Export → PioSOLVER format → copy
 *  5. Paste into the injected side panel with the correct label
 *  6. When done, all ranges are saved to gto_charts_raw.json
 *
 * USAGE:
 *   npx playwright install chromium  (first time only, ~150MB download)
 *   node collect_gto_ranges.js
 *
 * Then run the parser:
 *   python parse_piosolver.py --input gto_charts_raw.json
 *   (generates generated_charts.py with bot-ready chart dicts)
 */

const { chromium } = require('playwright');

const COLLECTOR_SCRIPT = `
// Injected side panel for collecting PioSOLVER ranges
(function() {
  if (document.getElementById('__gto_collector')) return;

  // Create panel
  const panel = document.createElement('div');
  panel.id = '__gto_collector';
  panel.innerHTML = \`
    <style>
      #__gto_collector {
        position: fixed;
        top: 0;
        right: 0;
        width: 380px;
        height: 100vh;
        background: #1a1a2e;
        color: #eee;
        z-index: 999999;
        font-family: monospace;
        font-size: 13px;
        overflow-y: auto;
        box-shadow: -2px 0 20px rgba(0,0,0,0.5);
        padding: 16px;
        box-sizing: border-box;
      }
      #__gto_collector h3 { color: #00d4aa; margin: 0 0 8px 0; font-size: 16px; }
      #__gto_collector label { display: block; margin: 10px 0 4px; color: #aaa; font-size: 11px; text-transform: uppercase; }
      #__gto_collector select, #__gto_collector textarea, #__gto_collector button {
        width: 100%;
        box-sizing: border-box;
        background: #16213e;
        color: #eee;
        border: 1px solid #0f3460;
        border-radius: 4px;
        padding: 8px;
        font-family: monospace;
        font-size: 12px;
      }
      #__gto_collector textarea { height: 80px; resize: vertical; }
      #__gto_collector button {
        background: #00d4aa;
        color: #1a1a2e;
        font-weight: bold;
        border: none;
        margin-top: 8px;
        cursor: pointer;
        padding: 10px;
      }
      #__gto_collector button:hover { background: #00e4ba; }
      #__gto_collector button.danger { background: #e74c3c; color: #fff; }
      #__gto_collector button.exportBtn { background: #3498db; color: #fff; margin-top: 4px; }
      #__gto_collector .saved { background: #16213e; border: 1px solid #0f3460; border-radius: 4px; padding: 6px 10px; margin: 4px 0; font-size: 11px; display: flex; justify-content: space-between; align-items: center; }
      #__gto_collector .saved .key { color: #00d4aa; }
      #__gto_collector .saved .count { color: #888; }
      #__gto_collector .saved .del { color: #e74c3c; cursor: pointer; margin-left: 8px; }
      #__gto_collector .status { color: #f39c12; font-size: 11px; margin: 4px 0; }
      #__gto_collector .toggle-btn {
        position: fixed;
        top: 10px;
        right: 390px;
        z-index: 1000000;
        width: 32px; height: 32px;
        background: #00d4aa;
        color: #1a1a2e;
        border: none;
        border-radius: 50%;
        cursor: pointer;
        font-size: 16px;
        font-weight: bold;
        display: flex;
        align-items: center;
        justify-content: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
      }
    </style>
    <button class="toggle-btn" onclick="
      const p = document.getElementById('__gto_collector');
      p.style.display = p.style.display === 'none' ? 'block' : 'none';
    ">📊</button>
    <h3>📊 GTO Range Collector</h3>
    <p style="color:#888;font-size:11px;margin:0 0 12px;">
      On freebetrange.com:<br>
      1. Go to Editor/Viewer for a spot<br>
      2. Click Export → PioSOLVER format<br>
      3. Copy the text → paste below<br>
      4. Select label → Save
    </p>

    <label>Chart Type</label>
    <select id="__gto_type">
      <option value="rfi">RFI (Open Raise)</option>
      <option value="threebet">3bet vs Open</option>
      <option value="call_vs_open">Call vs Open</option>
      <option value="fourbet_value">4bet Value</option>
      <option value="fourbet_bluff">4bet Bluff</option>
      <option value="fivebet_jam">5bet Jam</option>
    </select>

    <label>Position</label>
    <select id="__gto_pos">
      <option value="">(single chart)</option>
      <option value="LJ">LJ</option>
      <option value="HJ">HJ</option>
      <option value="CO">CO</option>
      <option value="BTN">BTN</option>
      <option value="SB">SB</option>
      <option value="BB">BB</option>
    </select>

    <div id="__gto_pair" style="display:none;">
      <label>vs Position (aggressor)</label>
      <select id="__gto_vs_pos">
        <option value="LJ">LJ</option>
        <option value="HJ">HJ</option>
        <option value="CO">CO</option>
        <option value="BTN">BTN</option>
        <option value="SB">SB</option>
      </select>
    </div>

    <label>PioSOLVER Range Text</label>
    <textarea id="__gto_text" placeholder="e.g. AA:1.0,KK:1.0,QQ:0.8,AKs:0.7..."></textarea>

    <button onclick="window.__gtoSave()">💾 Save Range</button>

    <hr style="border-color:#0f3460;margin:16px 0;">

    <div style="display:flex;justify-content:space-between;align-items:center;">
      <label style="margin:0;">Saved Ranges</label>
      <span id="__gto_count" style="color:#888;font-size:11px;">0</span>
    </div>
    <div id="__gto_saved_list"></div>

    <button class="exportBtn" onclick="window.__gtoExport()" style="margin-top:12px;">📥 Export All (JSON)</button>
    <button class="danger" onclick="window.__gtoClear()" style="margin-top:4px;">🗑 Clear All</button>
  \`;

  document.body.appendChild(panel);

  // Data store
  window.__gtoData = {};

  // Show/hide vs position based on chart type
  document.getElementById('__gto_type').addEventListener('change', function() {
    const needs = ['threebet', 'call_vs_open'].includes(this.value);
    document.getElementById('__gto_pair').style.display = needs ? 'block' : 'none';
  });

  // Save function
  window.__gtoSave = function() {
    const type = document.getElementById('__gto_type').value;
    const pos = document.getElementById('__gto_pos').value;
    const vsPos = document.getElementById('__gto_vs_pos').value;
    const text = document.getElementById('__gto_text').value.trim();

    if (!text) { alert('Paste PioSOLVER range text first!'); return; }

    let key;
    if (['threebet', 'call_vs_open'].includes(type)) {
      key = type + ':' + pos + ',' + vsPos;
    } else if (pos) {
      key = type + ':' + pos;
    } else {
      key = type;
    }

    window.__gtoData[key] = text;
    document.getElementById('__gto_text').value = '';
    window.__gtoRefresh();
  };

  // Refresh saved list
  window.__gtoRefresh = function() {
    const list = document.getElementById('__gto_saved_list');
    const entries = Object.entries(window.__gtoData);
    document.getElementById('__gto_count').textContent = entries.length + ' ranges';

    list.innerHTML = entries.map(([k, v]) => {
      const hands = v.split(/[,;\\n]+/).filter(s => s.trim()).length;
      return '<div class="saved">' +
        '<span><span class="key">' + k + '</span> <span class="count">(' + hands + ' hands)</span></span>' +
        '<span class="del" onclick="delete window.__gtoData[\\'' + k + '\\']; window.__gtoRefresh();">✕</span>' +
        '</div>';
    }).join('');
  };

  // Export all as JSON download
  window.__gtoExport = function() {
    const blob = new Blob([JSON.stringify(window.__gtoData, null, 2)], {type: 'application/json'});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'gto_charts_raw.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  // Clear all
  window.__gtoClear = function() {
    if (confirm('Delete all ' + Object.keys(window.__gtoData).length + ' saved ranges?')) {
      window.__gtoData = {};
      window.__gtoRefresh();
    }
  };
})();
`;

(async () => {
  console.log('🚀 Launching GTO Range Collector...\n');

  const browser = await chromium.launch({
    headless: false,
    args: ['--window-size=1400,900'],
  });

  const context = await browser.newContext({
    viewport: { width: 1400, height: 900 },
    // Grant clipboard access
    permissions: ['clipboard-read', 'clipboard-write'],
  });

  const page = await context.newPage();

  // Navigate to freebetrange
  console.log('📄 Navigating to freebetrange.com...');
  await page.goto('https://freebetrange.com/en/ranges/library', {
    waitUntil: 'domcontentloaded',
    timeout: 30000,
  });

  // Inject collector panel
  await page.evaluate(COLLECTOR_SCRIPT);

  console.log('✅ Collector panel injected!\n');
  console.log('━'.repeat(50));
  console.log('📋 INSTRUCTIONS:');
  console.log('━'.repeat(50));
  console.log('');
  console.log('1. Log in to freebetrange.com (if not already)');
  console.log('2. In the GTO Library, add "6-max Cash 100BB" strategy to your account');
  console.log('3. Open each strategy spot in the Viewer or Editor');
  console.log('4. For each spot:');
  console.log('   a. Click "Export" → select "PioSOLVER" format');
  console.log('   b. Copy the text (e.g., "AA:1.0,KK:1.0,...")');
  console.log('   c. In the right panel, select Chart Type and Position');
  console.log('   d. Paste the text → click "Save Range"');
  console.log('');
  console.log('━'.repeat(50));
  console.log('📊 SPOTS TO COLLECT:');
  console.log('━'.repeat(50));
  console.log('');
  console.log('RFI (Open Raise):');
  console.log('  LJ, HJ, CO, BTN, SB');
  console.log('');
  console.log('3bet vs Open:');
  console.log('  (BB,LJ) (BB,HJ) (BB,CO) (BB,BTN) (BB,SB)');
  console.log('  (SB,LJ) (SB,HJ) (SB,CO) (SB,BTN)');
  console.log('  (BTN,LJ) (BTN,HJ) (BTN,CO)');
  console.log('  (CO,LJ) (CO,HJ)');
  console.log('  (HJ,LJ)');
  console.log('');
  console.log('Call vs Open:');
  console.log('  (same 15 position pairs as 3bet)');
  console.log('');
  console.log('4bet Value, 4bet Bluff, 5bet Jam:');
  console.log('  (single ranges)');
  console.log('');
  console.log('━'.repeat(50));
  console.log('💡 When done, click "Export All (JSON)" in the panel');
  console.log('   to download gto_charts_raw.json');
  console.log('   Then run: python parse_piosolver.py --input gto_charts_raw.json');
  console.log('━'.repeat(50));
  console.log('');
  console.log('Browser will stay open. Close it when done.');

  // Keep the process alive until the browser is closed
  await new Promise(() => {});  // Wait forever
})().catch(err => {
  console.error('Error:', err.message);
  process.exit(1);
});
