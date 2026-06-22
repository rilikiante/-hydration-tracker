let intervalHours = 2;
let dailyGoal = 8;
let nextReminderTime = null;
let timerInterval = null;
let notified = false;

const circumference = 2 * Math.PI * 120; // r=120

const timerDisplay = document.getElementById('timer-display');
const timerLabel = document.getElementById('timer-label');
const ringFill = document.querySelector('.progress-ring-fill');
const alertBox = document.getElementById('alert-box');
const drinkBtn = document.getElementById('drink-btn');
const notifyBtn = document.getElementById('notify-btn');
const glassesCount = document.getElementById('glasses-count');
const lastDrink = document.getElementById('last-drink');
const streakCount = document.getElementById('streak-count');
const dailyProgress = document.getElementById('daily-progress');
const goalDisplay = document.getElementById('goal-display');
const historyList = document.getElementById('history-list');
const intervalInput = document.getElementById('interval-input');
const goalInput = document.getElementById('goal-input');
const saveSettingsBtn = document.getElementById('save-settings');

// Initialize
async function init() {
    await loadStats();
    await loadHistory();
    startTimer();
}

async function loadStats() {
    try {
        const res = await fetch('/api/stats');
        const data = await res.json();
        intervalHours = data.interval_hours || 2;
        dailyGoal = data.daily_goal || 8;
        intervalInput.value = intervalHours;
        goalInput.value = dailyGoal;
        goalDisplay.textContent = dailyGoal;
        
        glassesCount.textContent = data.total_glasses || 0;
        updateProgress(data.total_glasses || 0);
        
        if (data.last_log) {
            lastDrink.textContent = data.last_log.time;
            nextReminderTime = new Date(data.next_reminder);
        } else {
            lastDrink.textContent = '--:--';
            // No previous drink, set reminder to now so it triggers immediately or soon
            nextReminderTime = new Date(Date.now() + 1000);
        }
        
        notified = false;
    } catch (e) {
        console.error('Failed to load stats', e);
    }
}

async function loadHistory() {
    try {
        const res = await fetch('/api/history');
        const data = await res.json();
        renderHistory(data.logs || []);
        
        // Simple streak calculation: count consecutive days with >0 glasses
        const history = data.history || {};
        const dates = Object.keys(history).sort();
        let streak = 0;
        const today = new Date().toISOString().slice(0, 10);
        const yesterday = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
        
        if (dates.includes(today)) {
            streak = 1;
            let check = new Date();
            check.setDate(check.getDate() - 1);
            while (true) {
                const d = check.toISOString().slice(0, 10);
                if (dates.includes(d) && history[d] > 0) {
                    streak++;
                    check.setDate(check.getDate() - 1);
                } else {
                    break;
                }
            }
        }
        streakCount.textContent = streak;
    } catch (e) {
        console.error('Failed to load history', e);
    }
}

function renderHistory(logs) {
    if (!logs.length) {
        historyList.innerHTML = '<p class="empty-state">No glasses logged yet today.</p>';
        return;
    }
    
    const today = new Date().toISOString().slice(0, 10);
    const todayLogs = logs.filter(l => l.date === today).reverse();
    
    if (!todayLogs.length) {
        historyList.innerHTML = '<p class="empty-state">No glasses logged yet today.</p>';
        return;
    }
    
    historyList.innerHTML = todayLogs.map((log, i) => `
        <div class="history-item">
            <span>Glass #${todayLogs.length - i}</span>
            <span class="history-time">${log.time}</span>
        </div>
    `).join('');
}

function updateProgress(count) {
    const pct = Math.min(100, (count / dailyGoal) * 100);
    dailyProgress.style.width = pct + '%';
}

function startTimer() {
    if (timerInterval) clearInterval(timerInterval);
    timerInterval = setInterval(updateTimer, 1000);
    updateTimer();
}

function updateTimer() {
    if (!nextReminderTime) return;
    
    const now = Date.now();
    const diff = nextReminderTime - now;
    
    if (diff <= 0) {
        // Time's up!
        timerDisplay.textContent = '00:00:00';
        timerDisplay.classList.add('overdue');
        timerLabel.textContent = 'DRINK NOW!';
        ringFill.style.strokeDashoffset = circumference;
        ringFill.style.stroke = 'var(--danger)';
        
        if (!notified) {
            showAlert();
            sendNotification('Hydration Reminder', 'Time to drink a glass of water!');
            playBeep();
            notified = true;
        }
    } else {
        timerDisplay.classList.remove('overdue');
        timerLabel.textContent = 'until next glass';
        ringFill.style.stroke = 'var(--ring-fill)';
        
        const totalMs = intervalHours * 3600 * 1000;
        const elapsed = totalMs - diff;
        const offset = circumference * (elapsed / totalMs);
        ringFill.style.strokeDashoffset = offset;
        
        const h = Math.floor(diff / 3600000);
        const m = Math.floor((diff % 3600000) / 60000);
        const s = Math.floor((diff % 60000) / 1000);
        timerDisplay.textContent = 
            `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
    }
}

function showAlert() {
    alertBox.classList.remove('hidden');
}

function hideAlert() {
    alertBox.classList.add('hidden');
}

async function logDrink() {
    try {
        const res = await fetch('/api/log', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await res.json();
        
        if (data.success) {
            // Reset timer
            nextReminderTime = new Date(Date.now() + intervalHours * 3600 * 1000);
            notified = false;
            hideAlert();
            timerDisplay.classList.remove('overdue');
            ringFill.style.stroke = 'var(--ring-fill)';
            
            await loadStats();
            await loadHistory();
        }
    } catch (e) {
        console.error('Failed to log drink', e);
    }
}

// Notifications
function requestNotificationPermission() {
    if (!('Notification' in window)) {
        alert('Your browser does not support notifications.');
        return;
    }
    Notification.requestPermission().then(permission => {
        if (permission === 'granted') {
            notifyBtn.textContent = '🔔 Reminders On';
            notifyBtn.classList.add('active');
        }
    });
}

function sendNotification(title, body) {
    if (Notification.permission === 'granted') {
        new Notification(title, {
            body: body,
            icon: '💧',
            badge: '💧'
        });
    }
}

// Simple beep using Web Audio API
function playBeep() {
    try {
        const AudioContext = window.AudioContext || window.webkitAudioContext;
        if (!AudioContext) return;
        const ctx = new AudioContext();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.type = 'sine';
        osc.frequency.setValueAtTime(880, ctx.currentTime);
        osc.frequency.setValueAtTime(1100, ctx.currentTime + 0.1);
        gain.gain.setValueAtTime(0.3, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.5);
        osc.start(ctx.currentTime);
        osc.stop(ctx.currentTime + 0.5);
    } catch (e) {
        console.log('Audio play failed', e);
    }
}

// Save settings
async function saveSettings() {
    const interval = parseInt(intervalInput.value, 10);
    const goal = parseInt(goalInput.value, 10);
    
    try {
        const res = await fetch('/api/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ interval_hours: interval, daily_goal: goal })
        });
        const data = await res.json();
        if (data.success) {
            intervalHours = data.settings.interval_hours;
            dailyGoal = data.settings.daily_goal;
            goalDisplay.textContent = dailyGoal;
            
            // Recalculate next reminder based on new interval from last drink
            const statsRes = await fetch('/api/stats');
            const stats = await statsRes.json();
            if (stats.last_log) {
                const lastTime = new Date(stats.last_log.timestamp);
                nextReminderTime = new Date(lastTime.getTime() + intervalHours * 3600 * 1000);
            } else {
                nextReminderTime = new Date(Date.now() + intervalHours * 3600 * 1000);
            }
            notified = false;
            hideAlert();
            await loadStats();
            await loadHistory();
        }
    } catch (e) {
        console.error('Failed to save settings', e);
    }
}

// Event listeners
drinkBtn.addEventListener('click', logDrink);
notifyBtn.addEventListener('click', requestNotificationPermission);
saveSettingsBtn.addEventListener('click', saveSettings);

// Check notification permission on load
if ('Notification' in window && Notification.permission === 'granted') {
    notifyBtn.textContent = '🔔 Reminders On';
    notifyBtn.classList.add('active');
}

// Start
init();
