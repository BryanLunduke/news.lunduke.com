(function () {
  var boxes = document.querySelectorAll("[data-youtube]");
  for (var i = 0; i < boxes.length; i++) {
    (function (box) {
      var btn = box.querySelector("button");
      if (!btn) return;
      btn.addEventListener("click", function () {
        var id = box.getAttribute("data-youtube") || "";
        if (!/^[A-Za-z0-9_-]{11}$/.test(id)) return;
        var frame = document.createElement("iframe");
        frame.src = "https://www.youtube-nocookie.com/embed/" + id + "?autoplay=1";
        frame.title = box.getAttribute("data-title") || "Video";
        frame.allow = "accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share";
        frame.allowFullscreen = true;
        frame.referrerPolicy = "strict-origin-when-cross-origin";
        box.replaceChildren(frame);
      });
    })(boxes[i]);
  }
})();
