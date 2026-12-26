// نسخ الكود: التلوين يتم وقت البناء، فلا حاجة إلى JavaScript لعرض الألوان.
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
    var code = block.querySelector("pre > code");
    var button = block.querySelector(".copy");
    if (!code || !button) return;
    button.addEventListener("click", function () {
      copyText(code.textContent).then(function () {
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
