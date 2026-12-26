#!/usr/bin/env node
/**
 * سكربت التحقق: يتأكد أن لكل مشروع الصفحة والكود، وأن جدول الصفحة الرئيسية
 * مطابق لـprojects/index.json، ويجري فحصًا بسيطًا على الأسرار قبل أي push.
 *
 *   node scripts/check.mjs          # تحقق فقط
 *   node scripts/check.mjs --fix    # أعد بناء الجدول من index.json
 */
import { readFileSync, writeFileSync, existsSync, readdirSync, statSync } from "node:fs";
import { join, dirname, relative, basename } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const FIX = process.argv.includes("--fix");
const errors = [];
const notes = [];

const esc = (value) => String(value).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

// نفس معالجة الاتجاه التي يستخدمها المولّد: مسافة بين العربية واللاتينية، ثم عزل المصطلح اللاتيني.
const fixBidi = (value) =>
  String(value)
    .replace(/([\u0621-\u064A])([A-Za-z])/g, "$1 $2")
    .replace(/([A-Za-z])([\u0621-\u064A])/g, "$1 $2")
    .replace(/(?<![\u0621-\u064A])ال ([A-Za-z])/g, "الـ $1")
    .replace(/[A-Za-z][A-Za-z0-9_./:#@+\-]*[A-Za-z0-9_]|[A-Za-z]/g, (match) => "\u2068" + match + "\u2069");

const prose = (value) => esc(fixBidi(value));

function fail(message) {
  errors.push(message);
}

function readJson(path) {
  try {
    return JSON.parse(readFileSync(path, "utf8"));
  } catch (error) {
    fail(`لم أستطع قراءة ${relative(ROOT, path)}: ${error.message}`);
    return null;
  }
}

function walk(dir) {
  const out = [];
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    const info = statSync(full);
    if (info.isDirectory()) out.push(...walk(full));
    else out.push(full);
  }
  return out;
}

// ---------- 1. index.json ----------
const indexPath = join(ROOT, "projects", "index.json");
const index = readJson(indexPath);
const projects = index?.projects ?? [];
if (!projects.length) fail("projects/index.json فارغ أو غير موجود");

const slugs = new Set();
const levels = new Set(["beginner", "intermediate", "advanced"]);
projects.forEach((project, position) => {
  for (const field of ["slug", "title", "en", "level", "level_slug", "time", "lang", "summary", "order"]) {
    if (!project[field]) fail(`index.json: المشروع رقم ${position + 1} ينقصه "${field}"`);
  }
  if (slugs.has(project.slug)) fail(`index.json: slug مكرر "${project.slug}"`);
  slugs.add(project.slug);
  if (!levels.has(project.level_slug)) fail(`index.json: level_slug غير معروف في "${project.slug}"`);
  if (project.order !== position + 1) fail(`index.json: order الخاص بـ"${project.slug}" يجب أن يكون ${position + 1}`);
});

// ---------- 2. المجلدات ----------
const projectsDir = join(ROOT, "projects");
for (const name of readdirSync(projectsDir)) {
  const full = join(projectsDir, name);
  if (!statSync(full).isDirectory()) continue;
  if (name === "template") continue;
  if (!slugs.has(name)) fail(`projects/${name}/ غير موجود في index.json`);
}

// ---------- 3. كل مشروع ----------
for (const project of projects) {
  const dir = join(projectsDir, project.slug);
  const page = join(dir, "index.html");
  const codeDir = join(dir, "code");
  if (!existsSync(page)) {
    fail(`projects/${project.slug}/index.html غير موجود`);
    continue;
  }
  if (!existsSync(codeDir) || walk(codeDir).length === 0) {
    fail(`projects/${project.slug}/code/ فارغ`);
  }
  const html = readFileSync(page, "utf8");
  if (!html.includes(`data-project="${project.slug}"`)) fail(`${project.slug}: الصفحة لا تحتوي data-project`);
  if (!html.includes(`data-level="${project.level_slug}"`)) fail(`${project.slug}: الصفحة لا تحتوي data-level="${project.level_slug}"`);
  if (!html.includes(prose(project.title))) fail(`${project.slug}: العنوان مختلف عن index.json`);
  const steps = (html.match(/class="step"/g) || []).length;
  if (steps < 3) fail(`${project.slug}: ${steps} خطوات فقط، والمطلوب 3 على الأقل`);
  const outputs = (html.match(/class="term"/g) || []).length;
  if (outputs < 2) fail(`${project.slug}: لا توجد مخرجات للتشغيل (المطلوب كتلتا terminal على الأقل)`);
  if (!html.includes('class="copy"')) fail(`${project.slug}: لا يوجد زر النسخ`);
  if (!html.includes("exercises")) fail(`${project.slug}: لا توجد تمارين`);
  if (!html.includes("class=\"risks\"")) fail(`${project.slug}: لا يوجد قسم "ما ينهار في الواقع"`);

  for (const match of html.matchAll(/href="code\/([^"]+)"/g)) {
    if (!existsSync(join(codeDir, match[1]))) fail(`${project.slug}: الرابط code/${match[1]} غير موجود`);
  }
  const pyFiles = existsSync(codeDir) ? walk(codeDir).filter((file) => file.endsWith(".py")) : [];
  if (pyFiles.length === 0) fail(`${project.slug}: لا يوجد ملف Python`);
  if (!pyFiles.some((file) => file.endsWith("demo.py"))) fail(`${project.slug}: يجب توفير demo.py ليتمكن الناس من تشغيله`);
}

// ---------- 4. جدول الصفحة الرئيسية ----------
const rowFor = (project) =>
  `<tr data-slug="${project.slug}" data-level="${project.level_slug}">` +
  `<td class="c-title"><a href="projects/${project.slug}/index.html">${prose(project.title)}</a>` +
  `<span class="c-en">${esc(project.en)}</span></td>` +
  `<td class="c-level"><span class="badge level-${project.level_slug}">${esc(project.level)}</span></td>` +
  `<td class="c-what">${prose(project.summary)}</td>` +
  `<td class="c-time">${prose(project.time)}</td></tr>`;

const homePath = join(ROOT, "index.html");
if (!existsSync(homePath)) {
  fail("index.html غير موجود في الجذر");
} else {
  const home = readFileSync(homePath, "utf8");
  const start = "<!-- projects:start -->";
  const end = "<!-- projects:end -->";
  const from = home.indexOf(start);
  const to = home.indexOf(end);
  if (from < 0 || to < 0 || to < from) {
    fail("index.html: لم أجد علامتي projects:start / projects:end");
  } else {
    const expected = "\n" + projects.map((project) => "      " + rowFor(project)).join("\n") + "\n";
    const current = home.slice(from + start.length, to);
    if (current !== expected) {
      if (FIX) {
        writeFileSync(homePath, home.slice(0, from + start.length) + expected + home.slice(to));
        notes.push("أُعيد بناء جدول الصفحة الرئيسية من index.json");
      } else {
        fail("جدول الصفحة الرئيسية غير مطابق لـprojects/index.json — شغّل: node scripts/check.mjs --fix");
      }
    }
  }
}

// ---------- 5. فحص الأسرار ----------
const secretPatterns = [
  [/gh[pousr]_[A-Za-z0-9]{20,}/, "GitHub token"],
  [/github_pat_[A-Za-z0-9_]{20,}/, "GitHub token"],
  [/AKIA[0-9A-Z]{16}/, "AWS key"],
  [/-----BEGIN [A-Z ]*PRIVATE KEY-----/, "private key"],
  [/\bsk-[A-Za-z0-9]{20,}\b/, "API key"],
  [/xox[baprs]-[A-Za-z0-9-]{10,}/, "Slack token"],
  [/(api[_-]?key|secret|password|passwd|access[_-]?token)\s*[:=]\s*["'][^"'\s]{8,}["']/i, "secret فالكود"],
];
const skipDirs = new Set([".git", "node_modules", "__pycache__"]);
const textExt = new Set([".html", ".md", ".js", ".mjs", ".css", ".py", ".json", ".txt", ".yml", ".yaml", ".sh", ".mini"]);
function scan(dir) {
  for (const name of readdirSync(dir)) {
    if (skipDirs.has(name)) continue;
    const full = join(dir, name);
    const info = statSync(full);
    if (info.isDirectory()) {
      scan(full);
      continue;
    }
    if (/^\.env/.test(name) || /\.(pem|key|p12|pfx)$/.test(name)) {
      fail(`ملف ممنوع في المستودع: ${relative(ROOT, full)}`);
      continue;
    }
    const ext = name.slice(name.lastIndexOf("."));
    if (!textExt.has(ext)) continue;
    const text = readFileSync(full, "utf8");
    for (const [pattern, label] of secretPatterns) {
      if (pattern.test(text)) fail(`احتمال وجود ${label} في ${relative(ROOT, full)} — احذفه قبل الدفع`);
    }
  }
}
scan(ROOT);

// ---------- 6. سلامة الكود (syntax) ----------
let python = null;
try {
  execFileSync("python3", ["--version"], { stdio: "ignore" });
  python = "python3";
} catch {
  notes.push("python3 غير موجود، تجاوزنا فحص الsyntax");
}
if (python) {
  for (const project of projects) {
    const codeDir = join(projectsDir, project.slug, "code");
    if (!existsSync(codeDir)) continue;
    for (const file of walk(codeDir).filter((item) => item.endsWith(".py"))) {
      try {
        execFileSync(python, ["-m", "py_compile", file], { stdio: "pipe" });
      } catch (error) {
        fail(`خطأ في syntax: ${relative(ROOT, file)}`);
      }
    }
  }
}

// ---------- 7. اختبارات المشاريع ----------
if (python) {
  const testFiles = [];
  for (const project of projects) {
    const codeDir = join(projectsDir, project.slug, "code");
    if (!existsSync(codeDir)) continue;
    for (const file of walk(codeDir)) {
      if (/^test_.*\.py$/.test(basename(file))) testFiles.push(file);
    }
  }
  if (testFiles.length === 0) {
    fail("لا توجد اختبارات: يجب أن يكون في أحد المشاريع ملف test_*.py (مثل مشروع قاعدة البيانات)");
  }
  for (const file of testFiles) {
    try {
      execFileSync(python, [basename(file)], { cwd: dirname(file), stdio: "pipe" });
      notes.push(`اختبارات ناجحة: ${relative(ROOT, file)}`);
    } catch (error) {
      const output = [error.stdout, error.stderr]
        .filter(Boolean)
        .map((chunk) => chunk.toString())
        .join("")
        .trim()
        .split("\n")
        .slice(-3)
        .join(" | ");
      fail(`فشل الاختبارات: ${relative(ROOT, file)}${output ? ` — ${output}` : ""}`);
    }
  }
}

// ---------- النتيجة ----------
for (const note of notes) console.log(`• ${note}`);
if (errors.length) {
  console.error(`\n✗ وُجد ${errors.length} مشكل:`);
  for (const error of errors) console.error(`  - ${error}`);
  process.exit(1);
}
console.log(`\n✓ كل شيء سليم: ${projects.length} مشاريع، و${projects.length} صفحات، والجدول مطابق، والاختبارات ناجحة، ولا توجد أسرار.`);
