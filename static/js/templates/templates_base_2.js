document.addEventListener("DOMContentLoaded", function () {
            // Theme toggle functionality
            const themeToggle = document.getElementById("theme-toggle");
            const mobileThemeToggle = document.getElementById("mobile-theme-toggle");
            const htmlElement = document.documentElement;
            
            // Check for saved theme preference or use system preference
            const savedTheme = localStorage.getItem("theme");
            const systemPrefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
            
            // Set initial theme
            if (savedTheme === "light") {
                htmlElement.classList.remove("dark");
                htmlElement.classList.add("light");
                themeToggle.checked = true;
                if (mobileThemeToggle) mobileThemeToggle.checked = true;
            } else if (savedTheme === "dark" || systemPrefersDark) {
                htmlElement.classList.add("dark");
                htmlElement.classList.remove("light");
                themeToggle.checked = false;
                if (mobileThemeToggle) mobileThemeToggle.checked = false;
            }
            
            // Theme toggle event listeners
            themeToggle.addEventListener("change", toggleTheme);
            if (mobileThemeToggle) {
                mobileThemeToggle.addEventListener("change", toggleTheme);
            }
            
            function toggleTheme(e) {
                if (e.target.checked) {
                    htmlElement.classList.remove("dark");
                    htmlElement.classList.add("light");
                    localStorage.setItem("theme", "light");
                    
                    // Sync the other toggle
                    if (e.target === themeToggle && mobileThemeToggle) {
                        mobileThemeToggle.checked = true;
                    } else if (e.target === mobileThemeToggle) {
                        themeToggle.checked = true;
                    }
                } else {
                    htmlElement.classList.add("dark");
                    htmlElement.classList.remove("light");
                    localStorage.setItem("theme", "dark");
                    
                    // Sync the other toggle
                    if (e.target === themeToggle && mobileThemeToggle) {
                        mobileThemeToggle.checked = false;
                    } else if (e.target === mobileThemeToggle) {
                        themeToggle.checked = false;
                    }
                }
            }
            
            // Mobile menu functionality
            const menuBtn = document.getElementById("mobile-menu-btn");
            const sidebar = document.getElementById("mobile-sidebar");
            const closeBtn = document.getElementById("close-sidebar");
            const overlay = document.getElementById("overlay");
    
            menuBtn.addEventListener("click", function () {
                sidebar.classList.remove("-translate-x-full");
                overlay.classList.remove("hidden");
            });
    
            closeBtn.addEventListener("click", function () {
                sidebar.classList.add("-translate-x-full");
                overlay.classList.add("hidden");
            });
    
            overlay.addEventListener("click", function () {
                sidebar.classList.add("-translate-x-full");
                overlay.classList.add("hidden");
            });
            
            // Navbar background change on scroll
            const navbar = document.getElementById('navbar');
            
            window.addEventListener('scroll', function() {
                if (window.scrollY > 50) {
                    navbar.classList.add('bg-background/80', 'backdrop-blur-sm', 'border-b', 'border-border');
                } else {
                    navbar.classList.remove('bg-background/80', 'backdrop-blur-sm', 'border-b', 'border-border');
                }
                
                // Back to top button visibility
                const backToTopButton = document.getElementById('back-to-top');
                if (window.scrollY > 300) {
                    backToTopButton.classList.remove('opacity-0', 'invisible');
                    backToTopButton.classList.add('opacity-100', 'visible');
                } else {
                    backToTopButton.classList.add('opacity-0', 'invisible');
                    backToTopButton.classList.remove('opacity-100', 'visible');
                }
            });
            
            // Initialize navbar state
            if (window.scrollY > 50) {
                navbar.classList.add('bg-background/80', 'backdrop-blur-sm', 'border-b', 'border-border');
            }
            
            // Back to top button functionality
            const backToTopButton = document.getElementById('back-to-top');
            backToTopButton.addEventListener('click', function() {
                window.scrollTo({
                    top: 0,
                    behavior: 'smooth'
                });
            });
            
            // Smooth scrolling for anchor links
            document.querySelectorAll('a[href^="#"]').forEach(anchor => {
                anchor.addEventListener('click', function (e) {
                    e.preventDefault();
                    
                    const targetId = this.getAttribute('href');
                    if (targetId === '#') return;
                    
                    const targetElement = document.querySelector(targetId);
                    
                    if (targetElement) {
                        window.scrollTo({
                            top: targetElement.offsetTop - 100,
                            behavior: 'smooth'
                        });
                        
                        // Close mobile menu if open
                        if (!sidebar.classList.contains('-translate-x-full')) {
                            sidebar.classList.add('-translate-x-full');
                            overlay.classList.add('hidden');
                        }
                    }
                });
            });
        });
