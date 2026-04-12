"""
==========================================================================
  JARVIS PHASE 11: PROACTIVE AI & SYSTEM MONITORING
  ──────────────────────────────────────────────────
  This module allows Jarvis to independently monitor the PC and verbally
  alert the user if something goes wrong (e.g., Battery Low, High CPU).
==========================================================================
"""

import time
import threading

try:
    import psutil
except ImportError:
    psutil = None
from jarvis.core.command import speak
from jarvis.core.logger import logger

class ProactiveMonitor:
    def __init__(self):
        self.is_running = False
        self.battery_warned = False
        self.cpu_warned = False
        self.ram_warned = False

    def start(self):
        """Start the background monitoring thread."""
        if self.is_running or psutil is None:
            return
            
        self.is_running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("🌟 Proactive Systems Monitor Started")

    def stop(self):
        """Stop the background monitoring thread."""
        self.is_running = False

    def _monitor_loop(self):
        """Continuously checks system stats every 60 seconds."""
        while self.is_running:
            try:
                self._check_battery()
                self._check_performance()
                # Run once a minute
                time.sleep(60)
            except Exception as e:
                logger.error(f"Proactive monitor error: {e}")
                time.sleep(60)

    def _check_battery(self):
        """Alerts if battery drops below 20% and is not plugged in."""
        try:
            battery = psutil.sensors_battery()
            if battery is None:
                return # Desktop PC without battery

            percent = battery.percent
            plugged = battery.power_plugged

            if percent <= 20 and not plugged:
                if not self.battery_warned:
                    logger.warning(f"🔋 Battery critical: {percent}%")
                    speak(f"Sir, your battery is at {percent} percent. I recommend plugging in the power supply soon.")
                    self.battery_warned = True
            elif plugged or percent > 25:
                # Reset warning when plugged in or charged
                self.battery_warned = False
        except Exception:
            pass

    def _check_performance(self):
        """Alerts if CPU or RAM usage maxes out for too long."""
        try:
            # CPU
            cpu_usage = psutil.cpu_percent(interval=1)
            if cpu_usage > 95:
                if not self.cpu_warned:
                    logger.warning(f"⚠️ High CPU Usage: {cpu_usage}%")
                    speak("Sir, I am detecting exceptionally high CPU usage. Would you like me to close some applications?")
                    self.cpu_warned = True
            elif cpu_usage < 80:
                self.cpu_warned = False

            # RAM
            ram = psutil.virtual_memory()
            if ram.percent > 95:
                if not self.ram_warned:
                    logger.warning(f"⚠️ High RAM Usage: {ram.percent}% (Silent Warning)")
                    # NOTE: Verbal speak disabled because 8GB systems hover at 90-95% RAM permanently with AI running.
                    self.ram_warned = True
            elif ram.percent < 75:
                self.ram_warned = False
                
        except Exception:
            pass

def daily_briefing():
    """Generate an organizer-aware proactive digest."""
    from jarvis.services.proactivity import generate_daily_digest

    return generate_daily_digest()

# Create a singleton instance
proactive_ai = ProactiveMonitor()

