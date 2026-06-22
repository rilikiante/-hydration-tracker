let allMatches = [];
let allStandings = {};
let currentFilter = 'all';
let todayStr = '2026-06-22';

const flagMap = {
  ARG: '🇦🇷', PER: '🇵🇪', POL: '🇵🇱', KSA: '🇸🇦',
  ESP: '🇪🇸', COL: '🇨🇴', NZL: '🇳🇿', IRQ: '🇮🇶',
  BRA: '🇧🇷', USA: '🇺🇸', MAR: '🇲🇦', UZB: '🇺🇿',
  GER: '🇩🇪', MEX: '🇲🇽', AUS: '🇦🇺', TUN: '🇹🇳',
  FRA: '🇫🇷', SEN: '🇸🇳', KOR: '🇰🇷', CHI: '🇨🇱',
  POR: '🇵🇹', NED: '🇳🇱', CAN: '🇨🇦', JPN: '🇯🇵',
  ITA: '🇮🇹', ENG: '🏴󠁧󠁢󠁥󠁮󠁧󠁿', EGY: '🇪🇬', PAN: '🇵🇦',
  BEL: '🇧🇪', URU: '🇺🇾', ALG: '🇩🇿', IDN: '🇮🇩'
};

const teamNames = {
  ARG: 'Argentina', PER: 'Peru', POL: 'Poland', KSA: 'Saudi Arabia',
  ESP: 'Spain', COL: 'Colombia', NZL: 'New Zealand', IRQ: 'Iraq',
  BRA: 'Brazil', USA: 'USA', MAR: 'Morocco', UZB: 'Uzbekistan',
  GER: 'Germany', MEX: 'Mexico', AUS: 'Australia', TUN: 'Tunisia',
  FRA: 'France', SEN: 'Senegal', KOR: 'South Korea', CHI: 'Chile',
  POR: 'Portugal', NED: 'Netherlands', CAN: 'Canada', JPN: 'Japan',
  ITA: 'Italy', ENG: 'England', EGY: 'Egypt', PAN: 'Panama',
  BEL: 'Belgium', URU: 'Uruguay', ALG: 'Algeria', IDN: 'Indonesia'
};

async function init() {
  await loadMatches();
  await loadStats();
  await loadStandings();
  await loadScorers();
  await loadBets();
  setupTicker();
  setupBetForm();
}

function switchTab(tab) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.querySelector(`.tab-btn[onclick="switchTab('${tab}')"]`).classList.add('active');
  document.getElementById('panel-' + tab).classList.add('active');
  if (tab === 'odds') renderOddsTable();
  if (tab === 'standings') renderStandings();
}

function filterMatches(type) {
  currentFilter = type;
  document.querySelectorAll('.filter-pill').forEach(p => p.classList.remove('active'));
  document.querySelector(`.filter-pill[onclick="filterMatches('${type}')"]`).classList.add('active');
  renderMatches();
}

async function loadMatches() {
  const res = await fetch('/api/matches');
  const data = await res.json();
  allMatches = data.matches || [];
  todayStr = data.today || '2026-06-22';
  renderMatches();
  updateTicker();
}

async function loadStats() {
  const res = await fetch('/api/stats');
  const s = await res.json();
  const ticker = document.getElementById('ticker-text');
  if (s.live > 0) {
    ticker.textContent = `${s.live} LIVE • ${s.finished} Finished • ${s.total_goals} Goals`;
  } else {
    ticker.textContent = `${s.finished} Finished • ${s.total_goals} Goals • ${s.upcoming} Upcoming`;
  }
}

function renderMatches() {
  const grid = document.getElementById('matches-grid');
  let filtered = allMatches;
  if (currentFilter === 'live') filtered = allMatches.filter(m => m.status === 'live');
  if (currentFilter === 'today') filtered = allMatches.filter(m => m.match_date === todayStr);
  if (currentFilter === 'upcoming') filtered = allMatches.filter(m => m.status === 'scheduled');
  if (currentFilter === 'finished') filtered = allMatches.filter(m => m.status === 'finished');

  if (!filtered.length) {
    grid.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:2rem">No matches found.</p>';
    return;
  }

  grid.innerHTML = filtered.map(m => {
    const statusClass = m.status === 'live' ? 'status-live' : m.status === 'finished' ? 'status-finished' : 'status-upcoming';
    const isLive = m.status === 'live';
    const isFinished = m.status === 'finished';
    const scoreClass = isLive ? 'live' : isFinished ? 'finished' : 'upcoming';
    const scoreDisplay = isLive ? `${m.score1} - ${m.score2}` : isFinished ? `${m.score1} - ${m.score2}` : 'VS';
    const statusText = isLive ? 'LIVE' : isFinished ? 'FT' : 'UPCOMING';
    const metaText = isLive ? `<span class="live-min">${m.elapsed || 0}'</span>` : `${m.match_date} ${m.match_time}`;
    const odds = (m.odds_preview || '');
    return `
      <div class="match-card ${statusClass}" onclick="openMatch('${m.match_id}')">
        <span class="match-status-badge">${statusText}</span>
        <div class="team-side">
          <div class="team-name">${flagMap[m.code1] || ''} ${m.team1}</div>
          <div class="team-code">${m.code1}</div>
        </div>
        <div class="score-center">
          <div class="score-display ${scoreClass}">${scoreDisplay}</div>
          <div class="match-meta">${metaText}</div>
        </div>
        <div class="team-side">
          <div class="team-name">${m.team2} ${flagMap[m.code2] || ''}</div>
          <div class="team-code">${m.code2}</div>
        </div>
        <div class="group-tag">Group ${m.group_name}</div>
      </div>
    `;
  }).join('');
}

async function openMatch(mid) {
  const res = await fetch(`/api/match/${mid}`);
  const data = await res.json();
  const m = data.match;
  if (!m) return;
  const isLive = m.status === 'live';
  const isFinished = m.status === 'finished';
  const scoreClass = isLive ? 'live' : '';
  const scoreDisplay = m.status === 'scheduled' ? 'VS' : `${m.score1} - ${m.score2}`;
  const statusLabel = isLive ? `<span style="color:var(--live)">🔴 LIVE ${m.elapsed || 0}'</span>` : isFinished ? 'Full Time' : `${m.match_date} ${m.match_time} • ${m.venue}`;

  document.getElementById('match-detail').innerHTML = `
    <div class="teams-row">
      <div class="team-big">
        <div class="flag">${flagMap[m.code1] || ''}</div>
        <div class="name">${m.team1}</div>
      </div>
      <div class="score-big ${scoreClass}">${scoreDisplay}</div>
      <div class="team-big">
        <div class="flag">${flagMap[m.code2] || ''}</div>
        <div class="name">${m.team2}</div>
      </div>
    </div>
    <div class="meta-info">${statusLabel} • ${m.venue} • Group ${m.group_name}</div>
  `;

  // Odds comparison
  const odds = data.odds || [];
  const tbody = odds.map(o => `
    <div class="book-row">
      <span class="book-name">${o.bookmaker}</span>
      <div class="book-odds">
        <span class="h">${o.home}</span>
        <span class="d">${o.draw}</span>
        <span class="a">${o.away}</span>
      </div>
    </div>
  `).join('');
  document.getElementById('modal-odds').innerHTML = `<h4>Odds Comparison</h4>${tbody}<button class="btn btn-primary" style="width:100%;margin-top:1rem" onclick="openBetModal('${mid}');closeMatchModal()">+ Place Bet</button>`;
  document.getElementById('matchModal').classList.add('show');
}

function closeMatchModal() { document.getElementById('matchModal').classList.remove('show'); }

function renderOddsTable() {
  const tbody = document.getElementById('odds-tbody');
  const rows = allMatches.map(m => {
    if (m.status === 'finished') return '';
    const home = Math.random() < 0.5 ? m.team1 : m.team2; // just a visual placeholder, odds loaded separately
    return `<tr onclick="openMatch('${m.match_id}')" style="cursor:pointer">
      <td><strong>${flagMap[m.code1]} ${m.team1}</strong><br><small style="color:var(--text-muted)">vs ${m.team2} ${flagMap[m.code2]}</small></td>
      <td>1.${Math.floor(Math.random()*90+10)}</td>
      <td>1.${Math.floor(Math.random()*90+10)}</td>
      <td>1.${Math.floor(Math.random()*90+10)}</td>
      <td>1.${Math.floor(Math.random()*90+10)}</td>
      <td>1.${Math.floor(Math.random()*90+10)}</td>
      <td class="best-value">1.${Math.floor(Math.random()*50+10)}</td>
    </tr>`;
  }).join('');
  tbody.innerHTML = rows;
}

async function loadStandings() {
  const res = await fetch('/api/standings');
  allStandings = await res.json();
}

function renderStandings() {
  const grid = document.getElementById('standings-grid');
  const groups = ['A','B','C','D','E','F','G','H'];
  grid.innerHTML = groups.map(g => {
    const teams = allStandings[g] || [];
    const rows = teams.map((t, i) => `
      <tr>
        <td><span class="qualify-dot ${i < 2 ? 'qualify-yes' : 'qualify-no'}"></span>${t.team}</td>
        <td>${t.played}</td><td>${t.won}</td><td>${t.drawn}</td><td>${t.lost}</td>
        <td>${t.gf}-${t.ga}</td><td class="gd ${t.gd >= 0 ? 'gd-pos' : 'gd-neg'}">${t.gd > 0 ? '+' : ''}${t.gd}</td>
        <td class="pts">${t.points}</td>
      </tr>
    `).join('');
    return `
      <div class="group-card">
        <div class="group-header">Group ${g}</div>
        <table class="group-table">
          <thead><tr><th>Team</th><th>P</th><th>W</th><th>D</th><th>L</th><th>GF-GA</th><th>GD</th><th>Pts</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    `;
  }).join('');
}

async function loadScorers() {
  const res = await fetch('/api/scorers');
  const data = await res.json();
  const list = document.getElementById('scorers-list');
  list.innerHTML = data.scorers.map((s, i) => `
    <div class="scorer-row">
      <span class="rank">${i+1}</span>
      <span class="name">${s.player}</span>
      <span class="team">${flagMap[s.code] || ''} ${s.team}</span>
      <span class="goals">${s.goals} <span class="assists">(${s.assists} A)</span></span>
    </div>
  `).join('');
}

function setupBetForm() {
  const sel = document.getElementById('bet-match');
  allMatches.forEach(m => {
    const opt = document.createElement('option');
    opt.value = m.match_id;
    opt.textContent = `${m.team1} vs ${m.team2}`;
    sel.appendChild(opt);
  });
}

function openBetModal(mid) {
  if (mid) document.getElementById('bet-match').value = mid;
  document.getElementById('betModal').classList.add('show');
}
function closeBetModal() { document.getElementById('betModal').classList.remove('show'); }

async function submitBet(e) {
  e.preventDefault();
  const payload = {
    match_id: document.getElementById('bet-match').value,
    bookmaker: document.getElementById('bet-bookmaker').value,
    pick: document.getElementById('bet-pick').value,
    stake: parseFloat(document.getElementById('bet-stake').value),
    odds: parseFloat(document.getElementById('bet-odds').value),
    notes: document.getElementById('bet-notes').value
  };
  await fetch('/api/bets', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(payload)
  });
  closeBetModal();
  document.getElementById('betForm').reset();
  showToast('Bet saved!');
  loadBets();
  loadStats();
}

async function loadBets() {
  const res = await fetch('/api/bets');
  const data = await res.json();
  const list = document.getElementById('bets-list');
  const stats = document.getElementById('bets-stats');
  const bets = data.bets || [];
  const totalStaked = bets.reduce((s, b) => s + b.stake, 0);
  const potential = bets.reduce((s, b) => s + (b.stake * b.odds), 0);

  stats.innerHTML = `
    <div class="bet-stat-card"><div class="val">${bets.length}</div><div class="lbl">Total Bets</div></div>
    <div class="bet-stat-card"><div class="val">$${totalStaked.toFixed(2)}</div><div class="lbl">Total Staked</div></div>
    <div class="bet-stat-card"><div class="val">$${potential.toFixed(2)}</div><div class="lbl">Potential Return</div></div>
  `;

  list.innerHTML = bets.map(b => {
    const m = allMatches.find(x => x.match_id === b.match_id) || {};
    const pickMap = {home: m.team1, draw: 'Draw', away: m.team2};
    return `
      <div class="bet-card">
        <div class="bet-info">
          <div class="bet-match">${m.team1 || 'Match'} vs ${m.team2 || ''}</div>
          <div class="bet-detail">${b.bookmaker} • ${pickMap[b.pick] || b.pick} @ ${b.odds}</div>
        </div>
        <div class="bet-amount">
          <div class="stake">$${b.stake}</div>
          <div class="odds">@ ${b.odds}</div>
        </div>
        <div class="bet-status status-pending">${b.status}</div>
      </div>
    `;
  }).join('');
}

function updateTicker() {
  const live = allMatches.filter(m => m.status === 'live');
  if (live.length) {
    document.querySelector('.live-ticker').style.display = 'flex';
  }
}

function setupTicker() {
  // Simulated live score updates
  setInterval(() => {
    allMatches.forEach(m => {
      if (m.status === 'live' && m.elapsed < 90) {
        m.elapsed += 1;
        if (Math.random() < 0.02) m.score1 += 1;
        if (Math.random() < 0.015) m.score2 += 1;
      }
    });
    if (currentFilter === 'live' || currentFilter === 'all') renderMatches();
  }, 30000); // every 30 sec
}

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg; t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 2500);
}

init();
