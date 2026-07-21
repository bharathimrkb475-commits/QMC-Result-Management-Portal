const themeToggle = document.getElementById('themeToggle');
const themeIconPath = document.getElementById('themeIconPath');
const body = document.body;

function setTheme(mode) {
    if (mode === 'light') {
        body.classList.add('theme-light');
        body.classList.remove('theme-dark');
        // sun icon
        if (themeIconPath) themeIconPath.setAttribute('d', 'M12 4.354a1 1 0 011 1V7a1 1 0 11-2 0V5.354a1 1 0 011-1zM5.636 6.343a1 1 0 011.414 0l1.293 1.293a1 1 0 11-1.414 1.414L5.636 7.757a1 1 0 010-1.414zM4.354 11a1 1 0 011-1H7a1 1 0 110 2H5.354a1 1 0 01-1-1zM6.343 18.364a1 1 0 010-1.414l1.293-1.293a1 1 0 111.414 1.414L7.757 18.364a1 1 0 01-1.414 0zM11 19.646a1 1 0 011-1V17a1 1 0 10-2 0v1.646a1 1 0 011 1zM17.657 17.657a1 1 0 01-1.414 0l-1.293-1.293a1 1 0 011.414-1.414l1.293 1.293a1 1 0 010 1.414zM19.646 13a1 1 0 01-1 1H17a1 1 0 110-2h1.646a1 1 0 011 1zM17.657 6.343a1 1 0 010 1.414L16.364 9.05a1 1 0 11-1.414-1.414l1.293-1.293a1 1 0 011.414 0zM12 8a4 4 0 100 8 4 4 0 000-8z');
    } else {
        body.classList.add('theme-dark');
        body.classList.remove('theme-light');
        // moon icon
        if (themeIconPath) themeIconPath.setAttribute('d', 'M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z');
    }
    try { localStorage.setItem('qmc-theme', mode); } catch (e) {}
}

const navToggle = document.getElementById('navToggle');
const navCenter = document.querySelector('.nav-center');

if (themeToggle) {
    themeToggle.addEventListener('click', () => {
        const current = localStorage.getItem('qmc-theme') === 'light' ? 'light' : 'dark';
        const next = current === 'light' ? 'dark' : 'light';
        setTheme(next);
    });
}

if (navToggle && navCenter) {
    navToggle.addEventListener('click', () => {
        navCenter.classList.toggle('open');
    });
}

window.addEventListener('DOMContentLoaded', () => {
    const particles = document.querySelector('.particles');
    if (particles) {
        for (let i = 0; i < 16; i += 1) {
            const node = document.createElement('span');
            node.className = 'particle';
            node.style.left = `${Math.random() * 100}%`;
            node.style.top = `${Math.random() * 100}%`;
            node.style.width = `${8 + Math.random() * 16}px`;
            node.style.height = node.style.width;
            node.style.background = `rgba(63, 130, 255, ${0.08 + Math.random() * 0.22})`;
            node.style.animationDuration = `${10 + Math.random() * 14}s`;
            particles.appendChild(node);
        }
    }
    // initialise theme from localStorage (default dark)
    try {
        const saved = localStorage.getItem('qmc-theme');
        setTheme(saved === 'light' ? 'light' : 'dark');
    } catch (e) {
        setTheme('dark');
    }
});
