document.addEventListener('DOMContentLoaded', function() {
            const themeToggle = document.getElementById('theme-toggle');
            const themeIcon = document.getElementById('theme-icon');
            const htmlElement = document.documentElement;
            
            // Check for saved theme preference, default to dark if none
            const savedTheme = localStorage.getItem('theme');
            
            // Set initial theme - default to dark unless explicitly set to light
            if (savedTheme === 'light') {
                htmlElement.classList.remove('dark');
                themeIcon.classList.remove('fa-sun');
                themeIcon.classList.add('fa-moon');
            } else {
                // Default to dark mode
                htmlElement.classList.add('dark');
                themeIcon.classList.remove('fa-moon');
                themeIcon.classList.add('fa-sun');
                // If no theme was set before, save dark as the default
                if (!savedTheme) {
                    localStorage.setItem('theme', 'dark');
                }
            }
            
            // Toggle theme on button click
            themeToggle.addEventListener('click', function() {
                if (htmlElement.classList.contains('dark')) {
                    // Switch to light mode
                    htmlElement.classList.remove('dark');
                    themeIcon.classList.remove('fa-sun');
                    themeIcon.classList.add('fa-moon');
                    localStorage.setItem('theme', 'light');
                } else {
                    // Switch to dark mode
                    htmlElement.classList.add('dark');
                    themeIcon.classList.remove('fa-moon');
                    themeIcon.classList.add('fa-sun');
                    localStorage.setItem('theme', 'dark');
                }
            });
        });

document.addEventListener("click", event => {
    if (event.target.closest("[data-history-back]")) window.history.back();
});
