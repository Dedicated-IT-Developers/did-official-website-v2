document.addEventListener("DOMContentLoaded", function () {
        function updateArrowColors() {
            const prevBtn = document.getElementById("prev-btn");
            const nextBtn = document.getElementById("next-btn");
            
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            const currentSlide = document.querySelector('.carousel-item.active img');
            
            if (!currentSlide) return;
            
            canvas.width = currentSlide.width;
            canvas.height = currentSlide.height;
            
            ctx.drawImage(currentSlide, 0, 0, canvas.width, canvas.height);
            
            function isLightColor(x, y) {
                const pixel = ctx.getImageData(x, y, 1, 1).data;
                const brightness = (pixel[0] * 299 + pixel[1] * 587 + pixel[2] * 114) / 1000;
                return brightness > 128;
            }
            
            const leftX = canvas.width * 0.1;  
            const centerY = canvas.height * 0.5;  
            const isLeftAreaLight = isLightColor(leftX, centerY);
            

            const rightX = canvas.width * 0.9; 
            const isRightAreaLight = isLightColor(rightX, centerY);
            
            prevBtn.classList.toggle('carousel-arrow-light', isLeftAreaLight);
            prevBtn.classList.toggle('carousel-arrow-dark', !isLeftAreaLight);
            nextBtn.classList.toggle('carousel-arrow-light', isRightAreaLight);
            nextBtn.classList.toggle('carousel-arrow-dark', !isRightAreaLight);
        }
        const images = Array.from(document.querySelectorAll(".thumbnail img"), image => image.src);

        let currentIndex = 0;
        const container = document.querySelector('.carousel-container');
        let startX = null;

        function setupCarousel() {
            container.innerHTML = '';
            images.forEach((src, index) => {
                const div = document.createElement('div');
                div.className = `carousel-item ${
                    index === currentIndex ? 'active' : 
                    index === (currentIndex + 1) % images.length ? 'next' : 'prev'
                }`;
                
                const img = document.createElement('img');
                img.src = src;
                img.alt = `Slide ${index + 1}`;
                img.className = 'w-full h-full object-cover transition-opacity duration-500 rounded-lg';
                
                div.appendChild(img);
                container.appendChild(div);
            });

            // Set up thumbnail click events
            document.querySelectorAll(".thumbnail").forEach((thumbnail, index) => {
                thumbnail.setAttribute('data-index', index);
                thumbnail.addEventListener("click", function() {
                    const clickedIndex = parseInt(this.getAttribute('data-index'));
                    currentIndex = clickedIndex;
                    updateCarousel();
                    updateActiveStates();
                    
                    clearInterval(interval);
                    interval = setInterval(nextImage, 5000);
                });
            });
        }

        function updateCarousel() {
            document.querySelectorAll('.carousel-item').forEach((item, index) => {
                if (index === currentIndex) {
                    item.className = 'carousel-item active';
                } else if (index === (currentIndex + 1) % images.length) {
                    item.className = 'carousel-item next';
                } else {
                    item.className = 'carousel-item prev';
                }
            });
            
            setTimeout(updateArrowColors, 100); 
        }

        function nextImage() {
            currentIndex = (currentIndex + 1) % images.length;
            updateCarousel();
            updateActiveStates();
        }

        function prevImage() {
            currentIndex = (currentIndex - 1 + images.length) % images.length;
            updateCarousel();
            updateActiveStates();
        }

        setupCarousel();

        let interval = setInterval(nextImage, 5000);

        document.getElementById("next-btn").addEventListener("click", () => {
            nextImage();
            clearInterval(interval);
            interval = setInterval(nextImage, 5000);
        });

        document.getElementById("prev-btn").addEventListener("click", () => {
            prevImage();
            clearInterval(interval);
            interval = setInterval(nextImage, 5000);
        });

        function updateThumbnailPositions() {
          const thumbnails = document.querySelectorAll('.thumbnail');
          const isSmallOrMedium = window.innerWidth < 768;
          
          if (!isSmallOrMedium) {
            thumbnails.forEach((thumbnail, index) => {
              const position = thumbnails.length > 1 ? index / (thumbnails.length - 1) : 0.5;
              const positionClass = `thumb-position-${Math.round(position * 100)}`;
              Array.from(thumbnail.classList)
                .filter(className => className.startsWith('thumb-position-'))
                .forEach(className => thumbnail.classList.remove(className));
              thumbnail.classList.add(positionClass);
            });
          } else {
            thumbnails.forEach(thumbnail => {
              Array.from(thumbnail.classList)
                .filter(className => className.startsWith('thumb-position-'))
                .forEach(className => thumbnail.classList.remove(className));
            });
          }
        }

        window.addEventListener('resize', updateThumbnailPositions);

        updateThumbnailPositions();

        document.querySelectorAll(".thumbnail").forEach((thumbnail) => {
          thumbnail.addEventListener("click", function() {
            const index = parseInt(this.getAttribute('data-index'));
            currentIndex = index;
            updateCarousel();
            
            document.querySelectorAll('.thumbnail').forEach(t => t.classList.remove('active'));
            this.classList.add('active');
            
            updateThumbnailPositions();
            
            clearInterval(interval);
            interval = setInterval(nextImage, 5000);
          });
        });

        function updateActiveStates() {
            document.querySelectorAll('.thumbnail').forEach((thumbnail, index) => {
                if (index === currentIndex) {
                    thumbnail.classList.add('active');
                } else {
                    thumbnail.classList.remove('active');
                }
            });
            updateThumbnailPositions();
        }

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
        
        document.querySelectorAll('.carousel-item img').forEach(img => {
            img.addEventListener('load', updateArrowColors);
        });



        function handleTouchStart(e) {
          const touch = e.touches[0];
          startX = touch.clientX;
        }

        function handleTouchMove(e) {
          if (!startX) return;
          
          const touch = e.touches[0];
          const diff = startX - touch.clientX;
          
          if (Math.abs(diff) > 50) {
            if (diff > 0) {
              nextImage();
            } else {
              prevImage();
            }
            startX = null;
          }
        }

        document.querySelector('.carousel-container').addEventListener('touchstart', handleTouchStart);
        document.querySelector('.carousel-container').addEventListener('touchmove', handleTouchMove);

        const resizeObserver = new ResizeObserver(entries => {
          updateThumbnailPositions();
          updateCarousel();
        });

        resizeObserver.observe(document.querySelector('.carousel-container'));

        function debounce(func, wait) {
          let timeout;
          return function executedFunction(...args) {
            const later = () => {
              clearTimeout(timeout);
              func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
          };
        }

        window.addEventListener('resize', debounce(() => {
          updateThumbnailPositions();
        }, 250));
    });
