(function () {
    "use strict";

    var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    var stage = document.querySelector(".editorial-lookstrip");

    if (stage && !reduceMotion && window.matchMedia("(pointer: fine)").matches) {
        var looks = Array.prototype.slice.call(stage.querySelectorAll(".editorial-look"));

        stage.addEventListener("pointermove", function (event) {
            var bounds = stage.getBoundingClientRect();
            var x = (event.clientX - bounds.left) / bounds.width - 0.5;
            var y = (event.clientY - bounds.top) / bounds.height - 0.5;

            looks.forEach(function (look) {
                var depth = Number(look.getAttribute("data-depth") || 1);
                var image = look.querySelector("img");
                if (image) {
                    image.style.setProperty("--parallax-x", (x * depth * 9).toFixed(2) + "px");
                    image.style.setProperty("--parallax-y", (y * depth * 7).toFixed(2) + "px");
                }
            });
        });

        stage.addEventListener("pointerleave", function () {
            looks.forEach(function (look) {
                var image = look.querySelector("img");
                if (image) {
                    image.style.setProperty("--parallax-x", "0px");
                    image.style.setProperty("--parallax-y", "0px");
                }
            });
        });
    }

    var revealTargets = document.querySelectorAll(
        ".editorial-panel, .hotProduct, .newProduct, .friendLink"
    );

    if (reduceMotion || !("IntersectionObserver" in window)) {
        revealTargets.forEach(function (element) {
            element.classList.add("is-visible");
        });
        return;
    }

    var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            if (entry.isIntersecting) {
                entry.target.classList.add("is-visible");
                observer.unobserve(entry.target);
            }
        });
    }, {
        threshold: 0.08,
        rootMargin: "0px 0px -8% 0px"
    });

    revealTargets.forEach(function (element) {
        element.classList.add("reveal-on-scroll");
        observer.observe(element);
    });
})();
