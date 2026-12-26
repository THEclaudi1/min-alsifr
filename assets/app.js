// نسخ الكود: زر صغير في كل كتلة، بلا أي مكتبة.
(function () {
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      try {
        document.execCommand("copy");
        resolve();
      } catch (error) {
        reject(error);
      } finally {
        document.body.removeChild(area);
      }
    });
  }

  document.querySelectorAll(".code").forEach(function (block) {
    var button = block.querySelector(".copy");
    var pre = block.querySelector("pre");
    if (!button || !pre) return;
    button.addEventListener("click", function () {
      copyText(pre.innerText).then(function () {
        button.textContent = "تم النسخ ✓";
        button.classList.add("done");
        setTimeout(function () {
          button.textContent = "نسخ";
          button.classList.remove("done");
        }, 1600);
      }).catch(function () {
        button.textContent = "تعذّر النسخ";
      });
    });
  });
})();
