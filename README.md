# 💧 Hydration Tracker

A simple Flask web app that reminds you to drink water every 2 hours (customizable).

## Features

- **Circular countdown timer** showing time until your next glass
- **Browser notifications** when it's time to drink
- **Sound alert** using Web Audio API
- **Track daily glasses** with a progress bar toward your goal
- **History log** of today's drinks
- **Streak counter** for consecutive days with drinks logged
- **Customizable** reminder interval and daily goal

## How to Run

1. Install Python and Flask:
   ```bash
   pip install -r requirements.txt
   ```

2. Start the app:
   ```bash
   python app.py
   ```

3. Open your browser to:
   ```
   http://localhost:5000
   ```

4. Click **"Enable Reminders"** to allow browser notifications.

## How to Use

- The timer starts counting down from 2 hours.
- When it hits zero, you get a browser notification + sound + on-screen alert.
- Click **"I Drank a Glass"** to log it and reset the timer.
- Adjust the interval or goal in the settings section if needed.

## Note

- Keep the browser tab open for real-time reminders.
- Your data is saved locally in `data.json`.
