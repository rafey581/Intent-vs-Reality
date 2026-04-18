// Intent vs Reality - Main JavaScript

// Timer functionality
class SessionTimer {
    constructor(initialElapsed = 0) {
        this.startTime = Date.now();
        this.elapsedSeconds = initialElapsed;
        this.isRunning = false;
        this.intervalId = null;
        this.displayElement = document.getElementById('timer-display');

        // Update display immediately with initial time
        if (initialElapsed > 0) {
            this.updateDisplay();
        }
    }

    start() {
        if (this.isRunning) return;

        this.isRunning = true;
        this.startTime = Date.now() - (this.elapsedSeconds * 1000);

        this.intervalId = setInterval(() => {
            this.elapsedSeconds = Math.floor((Date.now() - this.startTime) / 1000);
            this.updateDisplay();
        }, 100);
    }

    pause() {
        if (!this.isRunning) return;

        this.isRunning = false;
        clearInterval(this.intervalId);
    }

    getMinutes() {
        return Math.floor(this.elapsedSeconds / 60);
    }

    updateDisplay() {
        if (!this.displayElement) return;

        const hours = Math.floor(this.elapsedSeconds / 3600);
        const minutes = Math.floor((this.elapsedSeconds % 3600) / 60);
        const seconds = this.elapsedSeconds % 60;

        const formatted = `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
        this.displayElement.textContent = formatted;
    }
}

// Initialize timer on timer page
let timer = null;

const timerDisplay = document.getElementById('timer-display');
if (timerDisplay) {
    const initialSeconds = parseInt(timerDisplay.dataset.initialSeconds || '0', 10);
    timer = new SessionTimer(initialSeconds);
    timer.start();

    // Prevent accidental page close
    window.addEventListener('beforeunload', (e) => {
        if (timer.isRunning) {
            e.preventDefault();
            e.returnValue = 'Your session is still running. Are you sure you want to leave?';
            return e.returnValue;
        }
    });
}

// Timer controls
function pauseTimer() {
    if (timer) {
        timer.pause();
        document.getElementById('pause-btn').style.display = 'none';
        document.getElementById('resume-btn').style.display = 'inline-block';
    }
}

function resumeTimer() {
    if (timer) {
        timer.start();
        document.getElementById('pause-btn').style.display = 'inline-block';
        document.getElementById('resume-btn').style.display = 'none';
    }
}

function finishSession() {
    if (timer) {
        timer.pause();
        // Ensure at least 1 minute is recorded, even for short sessions
        const minutes = Math.max(1, timer.getMinutes());
        document.getElementById('actual-minutes').value = minutes;
        document.getElementById('finish-modal').classList.add('active');
    }
}

function closeModal() {
    document.getElementById('finish-modal').classList.remove('active');
    if (timer) {
        timer.start();
    }
}

// Close modal on outside click
document.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal-overlay')) {
        closeModal();
    }
});

// Auto-dismiss flash messages
document.addEventListener('DOMContentLoaded', () => {
    const flashes = document.querySelectorAll('.flash');
    flashes.forEach(flash => {
        setTimeout(() => {
            flash.style.animation = 'slideOut 0.3s ease-out forwards';
            setTimeout(() => flash.remove(), 300);
        }, 5000);
    });
});

// Animation for slide out
const style = document.createElement('style');
style.textContent = `
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);
