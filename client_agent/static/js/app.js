let leadsData = [];
let currentLeadId = null;
let currentGenerated = {email:'', linkedin:'', whatsapp:''};

const statusCols = ['new','contacted','follow-up','won','lost'];

async function loadLeads() {
  const res = await fetch('/api/leads');
  const data = await res.json();
  leadsData = data.leads || [];
  renderBoard();
  loadStats();
}

async function loadStats() {
  const res = await fetch('/api/stats');
  const s = await res.json();
  document.getElementById('stat-total').textContent = s.total_leads || 0;
  document.getElementById('stat-contacted').textContent = s.total_contacted || 0;
  document.getElementById('stat-followup').textContent = s.pending_followups || 0;
  document.getElementById('stat-won').textContent = (s.by_status && s.by_status.won) || 0;
}

function renderBoard() {
  statusCols.forEach(status => {
    const col = document.getElementById('col-' + status);
    if(!col) return;
    col.innerHTML = '';
    const items = leadsData.filter(l => l.status === status);
    items.forEach(lead => {
      const card = document.createElement('div');
      card.className = 'lead-card';
      card.innerHTML = `
        <div class="priority-strip priority-${lead.priority || 'medium'}"></div>
        <h4>${escapeHtml(lead.business_name || 'Unnamed')}</h4>
        <div class="meta">
          <span>${escapeHtml(lead.name || '')}</span>
          <span>• ${escapeHtml(lead.industry || 'general')}</span>
          ${lead.website ? `<span>• <a href="${escapeHtml(lead.website)}" target="_blank" style="color:var(--primary-glow)">site</a></span>` : ''}
        </div>
        <div class="badges">
          <span class="badge badge-${lead.priority || 'medium'}">${lead.priority || 'medium'} priority</span>
          ${lead.pain_point ? `<span class="badge">${escapeHtml(truncate(lead.pain_point, 28))}</span>` : ''}
        </div>
        <div class="lead-actions">
          <button class="btn btn-small" onclick="openOutreach(${lead.id})">Generate</button>
          ${status !== 'lost' ? `<button class="btn btn-small btn-secondary" onclick="advanceStatus(${lead.id}, '${lead.status}')">Move →</button>` : ''}
          <button class="btn btn-small btn-secondary" onclick="deleteLead(${lead.id})" style="margin-left:auto;color:var(--danger)">Delete</button>
        </div>
      `;
      col.appendChild(card);
    });
  });
}

function escapeHtml(t) {
  if(!t) return '';
  const d = document.createElement('div'); d.textContent = t; return d.innerHTML;
}
function truncate(t, n) { return t.length > n ? t.slice(0,n)+'…' : t; }

async function advanceStatus(id, current) {
  const flow = {'new':'contacted','contacted':'follow-up','follow-up':'won'};
  const next = flow[current] || current;
  await fetch(`/api/leads/${id}`, {
    method:'PUT', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({status: next})
  });
  loadLeads();
  showToast('Moved to ' + next);
}

async function deleteLead(id) {
  if(!confirm('Delete this lead?')) return;
  await fetch(`/api/leads/${id}`, {method:'DELETE'});
  loadLeads();
  showToast('Lead deleted');
}

function openAddModal() { document.getElementById('addModal').classList.add('show'); }
function closeAddModal() { document.getElementById('addModal').classList.remove('show'); }

async function submitLead(e) {
  e.preventDefault();
  const payload = {
    my_name: document.getElementById('a-my_name').value,
    my_service: document.getElementById('a-my_service').value,
    name: document.getElementById('a-name').value,
    business_name: document.getElementById('a-business_name').value,
    industry: document.getElementById('a-industry').value,
    website: document.getElementById('a-website').value,
    contact: document.getElementById('a-contact').value,
    pain_point: document.getElementById('a-pain_point').value,
    notes: document.getElementById('a-notes').value,
    priority: document.getElementById('a-priority').value,
    status: 'new'
  };
  const res = await fetch('/api/leads', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify(payload)
  });
  if(res.ok) {
    closeAddModal();
    document.getElementById('addForm').reset();
    loadLeads();
    showToast('Lead added!');
  }
}

async function openOutreach(id) {
  const lead = leadsData.find(l => l.id === id);
  if(!lead) return;
  currentLeadId = id;
  document.getElementById('outreachModal').classList.add('show');
  
  // Generate all three channels
  const channels = ['email','linkedin','whatsapp'];
  for(const ch of channels) {
    const res = await fetch('/api/generate', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({lead, channel: ch})
    });
    const data = await res.json();
    currentGenerated[ch] = data.message;
    document.getElementById('msg-'+ch).value = data.message;
  }
  switchTab('email');
}

function closeOutreachModal() {
  document.getElementById('outreachModal').classList.remove('show');
  currentLeadId = null;
}

function switchTab(ch) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab-content').forEach(c => c.classList.add('hidden'));
  document.querySelector(`.tab-btn[onclick="switchTab('${ch}')"]`).classList.add('active');
  document.getElementById('tab-'+ch).classList.remove('hidden');
}

async function logOutreach(channel) {
  if(!currentLeadId) return;
  const msg = currentGenerated[channel];
  await fetch('/api/outreach', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({lead_id: currentLeadId, channel, message: msg})
  });
  // Update status to contacted if currently new
  const lead = leadsData.find(l => l.id === currentLeadId);
  if(lead && lead.status === 'new') {
    await fetch(`/api/leads/${currentLeadId}`, {
      method:'PUT', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({status: 'contacted'})
    });
  }
  loadLeads();
  showToast('Logged as sent!');
}

function copyMsg(id) {
  const el = document.getElementById(id);
  el.select();
  document.execCommand('copy');
  showToast('Copied to clipboard!');
}

function showToast(msg) {
  const t = document.createElement('div');
  t.className = 'toast show'; t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 2200);
}

loadLeads();
