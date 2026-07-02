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
  BEL: '🇧🇪', URU: '🇺🇾', ALG: '🇩🇿', IDN: '🇮🇩',
  CZE: '🇨🇿', RSA: '🇿🇦', PAR: '🇵🇾', TUR: '🇹🇷',
  BIH: '🇧🇦', QAT: '🇶🇦', SUI: '🇨🇭', HAI: '🇭🇹',
  SCO: '🏴󠁧󠁢󠁳󠁣󠁴󠁿', CUW: '🇨🇼', CIV: '🇨🇮', ECU: '🇪🇨',
  SWE: '🇸🇪', NED: '🇳🇱', AUT: '🇦🇹', JOR: '🇯🇴',
  NOR: '🇳🇴', COD: '🇨🇩', GHA: '🇬🇭', CRO: '🇭🇷',
  CPV: '🇨🇻', IRL: '🇮🇪', DEN: '🇩🇰', NGA: '🇳🇬'
};

async function init() {
  await loadMatches();
  await loadStats();
  await loadStandings();
  await loadScorers();
  setupLiveUpdates();
}

function switchTab(tab) {
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.querySelector(`.tab-btn[onclick="switchTab('${tab}')"]`).classList.add('active');
  document.getElementById('panel-' + tab).classList.add('active');
  if (tab === 'standings') renderStandings();
  if (tab === 'scorers') renderScorers();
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
}

async function loadStats() {
  const res = await fetch('/api/stats');
  const s = await res.json();
  const ticker = document.getElementById('ticker-text');
  ticker.textContent = `${s.finished} Played • ${s.total_goals} Goals • ${s.upcoming} Upcoming`;
}

function renderMatches() {
  const grid = document.getElementById('matches-grid');
  let filtered = allMatches;
  if (currentFilter === 'today') filtered = allMatches.filter(m => m.match_date === todayStr);
  if (currentFilter === 'upcoming') filtered = allMatches.filter(m => m.status === 'scheduled');
  if (currentFilter === 'finished') filtered = allMatches.filter(m => m.status === 'finished');

  if (!filtered.length) {
    grid.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:2rem">No matches found.</p>';
    return;
  }

  grid.innerHTML = filtered.map(m => {
    const statusClass = m.status === 'live' ? 'status-live' : m.status === 'finished' ? 'status-finished' : 'status-upcoming';
    const scoreDisplay = m.status === 'scheduled' ? 'VS' : `${m.score1 || 0} - ${m.score2 || 0}`;
    const statusText = m.status === 'finished' ? 'FT' : m.status === 'live' ? 'LIVE' : 'UPCOMING';
    const metaText = m.status === 'finished' ? m.match_date + ' ' + m.match_time : `${m.match_date} ${m.match_time}`;
    return `
      <div class="match-card ${statusClass}">
        <span class="match-status-badge">${statusText}</span>
        <div class="team-side">
          <div class="team-name">${flagMap[m.code1] || ''} ${m.team1}</div>
          <div class="team-code">${m.code1}</div>
        </div>
        <div class="score-center">
          <div class="score-display ${m.status === 'live' ? 'live' : ''}">${scoreDisplay}</div>
          <div class="match-meta">${metaText}</div>
        </div>
        <div class="team-side">
          <div class="team-name">${m.team2} ${flagMap[m.code2] || ''}</div>
          <div class="team-code">${m.code2}</div>
        </div>
        <div class="group-tag">Group ${m.group_name}</div>
        <div class="venue-tag">${m.venue}</div>
      </div>
    `;
  }).join('');
}

async function loadStandings() {
  const res = await fetch('/api/standings');
  allStandings = await res.json();
}

function renderStandings() {
  const grid = document.getElementById('standings-grid');
  const groups = ['A','B','C','D','E','F','G','H','I','J','K','L'];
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
  window.scorersData = data.scorers || [];
  renderScorers();
}

function renderScorers() {
  const list = document.getElementById('scorers-list');
  if (!window.scorersData || !window.scorersData.length) {
    list.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:1rem">No data.</p>';
    return;
  }
  list.innerHTML = window.scorersData.map((s, i) => `
    <div class="scorer-row">
      <span class="rank">${i+1}</span>
      <span class="name">${s.player}</span>
      <span class="team">${flagMap[s.code] || ''} ${s.team}</span>
      <span class="goals">${s.goals} <span class="assists">(${s.assists} A)</span></span>
    </div>
  `).join('');
}

function setupLiveUpdates() {
  // Simulate live score updates for "scheduled" matches that are today
  setInterval(() => {
    const now = new Date();
    const currentHour = now.getHours();
    allMatches.forEach(m => {
      if (m.status === 'scheduled' && m.match_date === todayStr) {
        const hour = parseInt(m.match_time.split(':')[0]);
        // If match time has passed, simulate a live match
        if (hour <= currentHour) {
          m.status = 'live';
          m.score1 = m.score1 || 0;
          m.score2 = m.score2 || 0;
          m.elapsed = Math.min(90, (currentHour - hour) * 60 + now.getMinutes());
          // Random goal chance every minute
          if (Math.random() < 0.01) m.score1 += 1;
          if (Math.random() < 0.008) m.score2 += 1;
        }
      }
      if (m.status === 'live' && m.elapsed >= 90) {
        m.status = 'finished';
      }
    });
    if (currentFilter === 'all' || currentFilter === 'today' || currentFilter === 'live') {
      renderMatches();
    }
  }, 30000);
}

init();
