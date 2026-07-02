let currentProviders = [];
let selectedIds = new Set();
let settings = {};

async function init() {
  await loadSettings();
  await loadHistory();
}

function quickSearch(service) {
  document.getElementById('search-service').value = service;
  runSearch();
}

async function runSearch() {
  const service = document.getElementById('search-service').value.trim();
  const location = document.getElementById('search-location').value.trim() || settings.default_location || 'Lagos';
  
  if (!service) {
    showToast('Enter a service type first');
    return;
  }

  document.getElementById('loading-state').classList.add('active');
  document.getElementById('empty-state').style.display = 'none';
  document.getElementById('results-header').style.display = 'none';
  document.getElementById('results-grid').innerHTML = '';
  selectedIds.clear();

  try {
    const res = await fetch('/api/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ service, location })
    });
    const data = await res.json();
    
    if (data.error) {
      showToast(data.error);
      return;
    }
    
    currentProviders = data.providers || [];
    renderResults();
    await loadHistory();
  } catch (e) {
    console.error(e);
    showToast('Search failed. Try again.');
  } finally {
    document.getElementById('loading-state').classList.remove('active');
  }
}

function renderResults() {
  const grid = document.getElementById('results-grid');
  const header = document.getElementById('results-header');
  const count = document.getElementById('result-count');
  
  if (!currentProviders.length) {
    header.style.display = 'none';
    document.getElementById('empty-state').style.display = 'block';
    return;
  }
  
  header.style.display = 'flex';
  count.textContent = currentProviders.length;
  document.getElementById('empty-state').style.display = 'none';
  
  grid.innerHTML = currentProviders.map((p, idx) => {
    const phoneTag = p.phone ? `<span class="tag phone">📞 ${p.phone}</span>` : '';
    const emailTag = p.email ? `<span class="tag email">✉️ ${p.email}</span>` : '';
    const bio = p.bio || 'No bio available.';
    const isSelected = selectedIds.has(idx);
    
    // WhatsApp direct link for this provider
    let waLink = '#';
    if (p.phone) {
      const msg = encodeURIComponent(`Hi ${p.name}, I'm interested in your ${p.service_type} services. I found you on Instagram.`);
      waLink = `https://wa.me/${p.phone.replace('+', '')}?text=${msg}`;
    }
    
    return `
      <div class="provider-card ${isSelected ? 'selected' : ''}" data-idx="${idx}">
        <div class="select-box ${isSelected ? 'checked' : ''}" onclick="toggleSelect(${idx})">${isSelected ? '✓' : ''}</div>
        <div class="provider-info">
          <h3>${p.name}</h3>
          <div class="handle">@${p.handle}</div>
          <div class="bio">${bio}</div>
          <div class="provider-tags">
            ${phoneTag}
            ${emailTag}
            <span class="tag">📍 ${p.location}</span>
          </div>
          <div class="provider-actions">
            <a href="${p.instagram_url}" target="_blank" class="btn btn-secondary btn-small">📷 Instagram</a>
            ${p.phone ? `<a href="${waLink}" target="_blank" class="btn btn-whatsapp btn-small">💬 WhatsApp</a>` : ''}
          </div>
        </div>
      </div>
    `;
  }).join('');
}

function toggleSelect(idx) {
  if (selectedIds.has(idx)) {
    selectedIds.delete(idx);
  } else {
    selectedIds.add(idx);
  }
  renderResults();
}

function selectAll() {
  if (selectedIds.size === currentProviders.length) {
    selectedIds.clear();
  } else {
    currentProviders.forEach((_, i) => selectedIds.add(i));
  }
  renderResults();
}

function sendToWhatsApp() {
  if (!selectedIds.size) {
    showToast('Select at least one provider first');
    return;
  }
  
  const selected = Array.from(selectedIds).map(i => currentProviders[i]);
  
  document.getElementById('sendModal').classList.add('show');
  document.getElementById('send-status').textContent = 'Preparing your WhatsApp message...';
  document.getElementById('send-link-area').style.display = 'none';
  document.getElementById('send-auto-area').style.display = 'none';
  
  fetch('/api/whatsapp/send', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ providers: selected })
  })
  .then(r => r.json())
  .then(data => {
    if (data.error) {
      document.getElementById('send-status').textContent = data.error;
      document.getElementById('send-status').style.color = 'var(--danger)';
      return;
    }
    
    if (data.method === 'click-to-chat') {
      document.getElementById('send-status').textContent = 'Ready to send! Click below to open WhatsApp.';
      document.getElementById('send-link').href = data.link;
      document.getElementById('send-link-area').style.display = 'block';
    } else if (data.method === 'callmebot') {
      document.getElementById('send-status').textContent = 'Message sent!';
      document.getElementById('send-auto-area').style.display = 'block';
    }
  })
  .catch(e => {
    document.getElementById('send-status').textContent = 'Failed to prepare message.';
  });
}

function closeSendModal() {
  document.getElementById('sendModal').classList.remove('show');
}

async function loadSettings() {
  try {
    const res = await fetch('/api/settings');
    const data = await res.json();
    settings = data.settings || {};
    document.getElementById('set-phone').value = settings.phone || '';
    document.getElementById('set-callmebot').value = settings.callmebot_key || '';
    document.getElementById('set-location').value = settings.default_location || 'Lagos';
    document.getElementById('search-location').value = settings.default_location || 'Lagos';
  } catch (e) {}
}

async function saveSettings() {
  const payload = {
    phone: document.getElementById('set-phone').value.trim(),
    callmebot_key: document.getElementById('set-callmebot').value.trim(),
    default_location: document.getElementById('set-location').value.trim()
  };
  
  await fetch('/api/settings', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  
  settings = payload;
  document.getElementById('search-location').value = payload.default_location || 'Lagos';
  closeSettings();
  showToast('Settings saved!');
}

function openSettings() {
  document.getElementById('settingsModal').classList.add('show');
}

function closeSettings() {
  document.getElementById('settingsModal').classList.remove('show');
}

async function loadHistory() {
  try {
    const res = await fetch('/api/history');
    const data = await res.json();
    const list = document.getElementById('history-list');
    const providers = data.providers || [];
    
    if (!providers.length) {
      list.innerHTML = '<p style="color:var(--text-muted);font-size:0.85rem">No searches yet.</p>';
      return;
    }
    
    // Group by service + location
    const groups = {};
    providers.forEach(p => {
      const key = `${p.service_type} in ${p.location}`;
      if (!groups[key]) groups[key] = [];
      groups[key].push(p);
    });
    
    const keys = Object.keys(groups).slice(0, 8);
    list.innerHTML = keys.map(key => {
      const items = groups[key];
      const count = items.length;
      return `
        <div class="history-item">
          <div>
            <span class="h-query">${key}</span>
            <span class="h-meta"> — ${count} found</span>
          </div>
          <button class="btn btn-small btn-secondary" onclick="quickHistory('${items[0].service_type}', '${items[0].location}')">Search Again</button>
        </div>
      `;
    }).join('');
  } catch (e) {}
}

function quickHistory(service, location) {
  document.getElementById('search-service').value = service;
  document.getElementById('search-location').value = location;
  runSearch();
}

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg; t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 2500);
}

init();
