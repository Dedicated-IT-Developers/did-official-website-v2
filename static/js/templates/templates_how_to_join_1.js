document.addEventListener("DOMContentLoaded", function () {
    const links = document.querySelectorAll("nav a");

    links.forEach((link) => {
      link.addEventListener("click", function () {
        links.forEach((l) => l.classList.remove("active"));
        this.classList.add("active");
      });
    });

    const currentPath = window.location.pathname;
    links.forEach((link) => {
      if (link.href.includes(currentPath)) {
        link.classList.add("active");
      }
    });
    });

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

    window.addEventListener("scroll", function () {
    const navbar = document.getElementById("navbar");

    if (window.scrollY > 50) {
      navbar.classList.add(
        "bg-black",
        "bg-opacity-20",
        "backdrop-blur-md",
        "shadow-lg"
      );
    } else {
      navbar.classList.remove(
        "bg-black",
        "bg-opacity-20",
        "backdrop-blur-md",
        "shadow-lg"
      );
    }
    });

    document.addEventListener("DOMContentLoaded", function () {
    const texts = [
      "Are you a passionate coder?",
      "Do you want to contribute your skills and knowledge while working on real-world projects?",
      "This is your chance to be part of an elite group of IT professionals and developers at our university!",
    ];

    let container = document.getElementById("typing-container");
    let index = 0;

    function typeText(line, callback) {
      let p = document.createElement("p");
      p.classList.add(
        "text-white",
        "font-bold",
        "typing-container",
        "text-center"
      );
      container.appendChild(p);

      let i = 0;
      function typeChar() {
        if (i < line.length) {
          p.innerHTML =
            line.substring(0, i + 1) + `<span class="cursor">|</span>`; 
          i++;
          setTimeout(typeChar, 50);
        } else {
          p.innerHTML = line + `<span class="cursor">|</span>`;
          setTimeout(() => {
            callback();
          }, 1000);
        }
      }
      typeChar();
    }

    function typeNext() {
      container.innerHTML = ""; 
      const parts = texts[index].split("\n");
      let partIndex = 0;

      function typePart() {
        if (partIndex < parts.length) {
          typeText(parts[partIndex], () => {
            partIndex++;
            setTimeout(typePart, 1000);
          });
        } else {
          setTimeout(() => {
            index = (index + 1) % texts.length;
            setTimeout(typeNext, 1500);
          }, 1000);
        }
      }

      typePart();
    }

    typeNext();
    });

    document.addEventListener("DOMContentLoaded", function () {
    const section = document.querySelector(".qualification-section");
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("show");

            const h1 = entry.target.querySelector("h1");
            setTimeout(() => {
              if (entry.target.classList.contains("show")) h1.classList.add("heading-visible");
            }, 300);

            const listItems = entry.target.querySelectorAll("li");
            listItems.forEach((item, index) => {
              setTimeout(() => {
                item.classList.add("show-item");
              }, 500 + index * 100);
            });
          } else {
            entry.target.classList.remove("show");

            const h1 = entry.target.querySelector("h1");
            h1.classList.remove("heading-visible");

            const listItems = entry.target.querySelectorAll("li");
            listItems.forEach((item) => {
              item.classList.remove("show-item");
            });
          }
        });
      },
      { threshold: 0.25 }
    );

    if (section) {
      observer.observe(section);
    }
    });

    document.addEventListener("DOMContentLoaded", function () {
    const section = document.querySelector(".shirt-section");
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("show");
          } else {
            entry.target.classList.remove("show");
          }
        });
      },
      { threshold: 0.25 }
    );

    if (section) {
      observer.observe(section);
    }
    });

    document.addEventListener("DOMContentLoaded", function () {
    const footer = document.querySelector(".contact-footer");
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("show");
          } else {
            entry.target.classList.remove("show");
          }
        });
      },
      { threshold: 0.25 }
    );

    if (footer) {
      observer.observe(footer);
    }
    });


    document.addEventListener('DOMContentLoaded', function () {
    const scrollIndicator = document.getElementById('scroll-indicator');

    function handleScroll() {
        if (window.scrollY === 0) {
            scrollIndicator.classList.remove('hidden');
        } else {
            scrollIndicator.classList.add('hidden');
        }
    }

    window.addEventListener('scroll', handleScroll);

    handleScroll();
    });


    function isElementInViewport(el) {
        var rect = el.getBoundingClientRect();
        return (
            rect.top >= 0 &&
            rect.left >= 0 &&
            rect.bottom <= (window.innerHeight || document.documentElement.clientHeight) &&
            rect.right <= (window.innerWidth || document.documentElement.clientWidth)
        );
    }

    function handleScroll() {
        var footer = document.querySelector('.contact-footer');
        if (footer && isElementInViewport(footer)) {
            footer.classList.add('show');
            window.removeEventListener('scroll', handleScroll);
        }
    }

    window.addEventListener('scroll', handleScroll);
    handleScroll();
