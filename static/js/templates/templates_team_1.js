document.addEventListener("DOMContentLoaded", function () {
      
    // Team tabs functionality
    const teamTabs = document.querySelectorAll('.team-tab');
    const teamSections = document.querySelectorAll('.team-section');
    
    teamTabs.forEach(tab => {
        tab.addEventListener('click', function() {
            const target = this.getAttribute('data-target');
            
            // Update active tab
            teamTabs.forEach(t => t.classList.remove('active', 'text-white'));
            teamTabs.forEach(t => t.classList.add('text-gray-400'));
            this.classList.add('active', 'text-white');
            this.classList.remove('text-gray-400');
            
            // Show target section, hide others
            teamSections.forEach(section => {
                if (section.id === target) {
                    section.classList.add('active');
                } else {
                    section.classList.remove('active');
                }
            });
            
            // Scroll to top of section
            window.scrollTo({
                top: document.querySelector('#' + target).offsetTop - 150,
                behavior: 'smooth'
            });
        });
    });
    
    // Filter functionality
    const filterButtons = document.querySelectorAll('.filter-button');
    const teamCards = document.querySelectorAll('#members-section .team-card');
    
    filterButtons.forEach(button => {
        button.addEventListener('click', function() {
            const filter = this.getAttribute('data-filter');
            
            // Update active state
            filterButtons.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
            
            // Filter team members
            teamCards.forEach(card => {
                if (filter === 'all' || card.getAttribute('data-category') === filter) {
                    card.classList.remove('hidden');
                } else {
                    card.classList.add('hidden');
                }
            });
        });
    });


  });
