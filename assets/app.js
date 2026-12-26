// تلوين الكود ونسخه: بلا أي مكتبة خارجية وبلا خطوة بناء.
(function () {
  var KEYWORDS = new Set(("False None True and as assert async await break class continue def del elif else "
    + "except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield").split(" "));
  var BUILTINS = new Set(("self print len range int str float bool dict list set tuple open enumerate zip "
    + "sum min max sorted isinstance super Exception TypeError ValueError RuntimeError NameError SyntaxError "
    + "subprocess socket threading os sys json time math random re hashlib base64 zlib struct signal resource "
    + "tempfile shutil pathlib collections itertools functools heapq uuid").split(" "));

  var TOKEN = new RegExp(
    "#[^\\n]*"                                  // تعليق
    + "|'''(?:[\\s\\S]*?)'''"                   // نص ثلاثي
    + '|"""(?:[\\s\\S]*?)"""'
    + "|'(?:\\\\.|[^'\\\\\\n])*'"               // نص
    + '|"(?:\\\\.|[^"\\\\\\n])*"'
    + "|\\b\\d+(?:\\.\\d+)?\\b"                 // رقم
    + "|\\b[A-Za-z_][A-Za-z0-9_]*\\b"          // اسم
    , "g");

  function classify(token, rest) {
    var first = token.charAt(0);
    if (first === "#") return "tok-com";
    if (first === "'" || first === '"') return "tok-str";
    if (first >= "0" && first <= "9") return "tok-num";
    if (KEYWORDS.has(token)) return "tok-kw";
    if (/^\s*\(/.test(rest)) return "tok-fn";
    if (BUILTINS.has(token)) return "tok-fn";
    return null;
  }

  function highlight(code) {
    var text = code.textContent;
    var fragment = document.createDocumentFragment();
    var last = 0;
    var match;
    TOKEN.lastIndex = 0;
    while ((match = TOKEN.exec(text)) !== null) {
      var token = match[0];
      if (match.index > last) {
        fragment.appendChild(document.createTextNode(text.slice(last, match.index)));
      }
      var cls = classify(token, text.slice(match.index + token.length));
      if (cls) {
        var span = document.createElement("span");
        span.className = cls;
        span.textContent = token;
        fragment.appendChild(span);
      } else {
        fragment.appendChild(document.createTextNode(token));
      }
      last = match.index + token.length;
    }
    if (last < text.length) fragment.appendChild(document.createTextNode(text.slice(last)));
    code.textContent = "";
    code.appendChild(fragment);
  }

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
    var pre = block.querySelector("pre");
    if (!code || !button || !pre) return;
    block.dataset.source = code.textContent;      // النص الأصلي قبل التلوين
    if (code.dataset.lang === "python") highlight(code);
    button.addEventListener("click", function () {
      copyText(block.dataset.source).then(function () {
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
