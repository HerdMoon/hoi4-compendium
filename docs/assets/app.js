(() => {
  "use strict";

  const root = document.documentElement;
  const savedTheme = localStorage.getItem("hoi4_compendium_theme");
  if (savedTheme === "dark") root.setAttribute("data-theme", "dark");

  function syncThemeLabel() {
    const isDark = root.getAttribute("data-theme") === "dark";
    document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
      btn.textContent = isDark ? "☀ 战报纸" : "☾ 蓝图夜";
    });
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }
  window.hoi4EscapeHtml = escapeHtml;

  const SEARCH_ALIASES = [
    ["防空", ["防空", "aa", "spaa", "防空炮", "防空塔"]],
    ["aa", ["aa", "防空", "spaa", "防空炮"]],
    ["hq", ["hq", "指挥部", "总部", "司令部"]],
    ["指挥部", ["指挥部", "hq", "总部", "司令部"]],
    ["泡泡", ["泡泡", "bubble", "绿泡", "红泡", "进度"]],
    ["破防", ["破防", "防御", "突破", "共享", "40%", "10%"]],
    ["学说", ["学说", "母学说", "子学说", "精通", "里程碑", "mastery"]],
    ["和会", ["和会", "和平谈判", "战争分数", "冲突", "退款"]],
    ["补给", ["补给", "补给站", "铁路", "起步衰减", "递增衰减", "摩托化"]],
    ["cas", ["cas", "近距支援", "攻击机", "空优"]],
    ["空战", ["空战", "空优", "探测", "雷达", "交换比", "战斗机"]],
    ["突破点", ["突破点", "特殊项目", "突击工兵", "科研设施"]],
  ];

  function expandTermGroups(raw) {
    const cleaned = String(raw || "").trim().toLowerCase();
    if (!cleaned) return [];
    return cleaned.split(/\s+/).map((t) => {
      for (const [k, alts] of SEARCH_ALIASES) {
        if (t === k || t.includes(k)) {
          return Array.from(new Set([t, ...alts.map((a) => t.replace(k, a))]));
        }
      }
      return [t];
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    syncThemeLabel();

    document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
        if (next === "dark") root.setAttribute("data-theme", "dark");
        else root.removeAttribute("data-theme");
        localStorage.setItem("hoi4_compendium_theme", next);
        syncThemeLabel();
      });
    });

    const sidebar = document.querySelector(".sidebar");
    document.querySelectorAll("[data-nav-toggle]").forEach((btn) => {
      btn.addEventListener("click", () => sidebar && sidebar.classList.toggle("open"));
    });
    document.addEventListener("click", (e) => {
      if (sidebar && sidebar.classList.contains("open")) {
        if (!sidebar.contains(e.target) && !e.target.closest("[data-nav-toggle]")) {
          sidebar.classList.remove("open");
        }
      }
    });

    // Right TOC scrollspy
    const tocLinks = Array.from(document.querySelectorAll(".toc-list a"));
    if (tocLinks.length > 0 && "IntersectionObserver" in window) {
      const sections = tocLinks.map((a) => document.querySelector(a.getAttribute("href"))).filter(Boolean);
      const obs = new IntersectionObserver(
        (entries) => {
          entries.forEach((ent) => {
            if (ent.isIntersecting) {
              const id = "#" + ent.target.id;
              tocLinks.forEach((l) => l.classList.toggle("active", l.getAttribute("href") === id));
            }
          });
        },
        { rootMargin: "-14% 0px -72% 0px", threshold: 0.01 }
      );
      sections.forEach((sec) => obs.observe(sec));
    }

    // Command Palette (Ctrl+K / /)
    const modal = document.getElementById("cmd-modal");
    const input = document.getElementById("cmd-input");
    const resultsEl = document.getElementById("cmd-results");
    let selectedIdx = 0;
    let lastFocus = null;

    function openCmd() {
      if (!modal) return;
      lastFocus = document.activeElement;
      modal.classList.add("open");
      input.value = "";
      renderCmdResults("");
      setTimeout(() => input.focus(), 20);
    }
    function closeCmd() {
      if (!modal || !modal.classList.contains("open")) return;
      modal.classList.remove("open");
      if (lastFocus && typeof lastFocus.focus === "function") {
        setTimeout(() => lastFocus.focus(), 10);
      }
    }

    document.querySelectorAll("[data-open-search]").forEach((b) => b.addEventListener("click", openCmd));
    if (modal) {
      modal.addEventListener("click", (e) => {
        if (e.target === modal) closeCmd();
      });
    }

    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openCmd();
      } else if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) {
        e.preventDefault();
        openCmd();
      } else if (e.key === "Escape") {
        closeCmd();
      }
    });

    function renderCmdResults(qRaw) {
      if (!resultsEl) return;
      const items = window.__HOI4_SEARCH__ || [];
      const q = qRaw.trim().toLowerCase();
      let hits;
      if (!q) {
        hits = items.slice(0, 18);
      } else {
        const groups = expandTermGroups(q);
        hits = items
          .map((it) => {
            const titleL = (it.title || "").toLowerCase();
            const kwL = (it.kw || "").toLowerCase();
            const hay = titleL + " " + (it.sub || "").toLowerCase() + " " + kwL;
            if (!groups.every((alts) => alts.some((a) => hay.includes(a)))) return null;
            let score = 0;
            if (titleL === q || kwL.split(/\s+/).includes(q)) score += 60;
            else if (titleL.startsWith(q)) score += 32;
            else if (titleL.includes(q)) score += 18;
            if (it.kind === "深度章节" || it.kind === "交互工具") score += 12;
            if (it.kind === "核心专题" || it.kind === "子学说") score += 8;
            return { it, score };
          })
          .filter(Boolean)
          .sort((a, b) => b.score - a.score)
          .slice(0, 32)
          .map((x) => x.it);
      }
      selectedIdx = 0;
      if (!hits.length) {
        resultsEl.innerHTML = `<div style="padding:18px;text-align:center;color:var(--ink-muted)">未找到匹配项 —— 可尝试输入「补给」「泡泡」「防空」「HQ」「空战」「和会」「学说」「突击工兵」「伊朗」等关键词</div>`;
        return;
      }
      resultsEl.innerHTML = hits
        .map(
          (it, idx) => `
          <a href="${escapeHtml(it.href)}" class="cmd-item${idx === 0 ? " selected" : ""}">
            <div class="cmd-item-top">
              <span>${escapeHtml(it.title)}</span>
              <span class="cmd-type">${escapeHtml(it.kind)}</span>
            </div>
            <div class="cmd-item-sub">${escapeHtml(it.sub || "")}</div>
          </a>`
        )
        .join("");
      resultsEl.querySelectorAll(".cmd-item").forEach((a) => a.addEventListener("click", closeCmd));
    }

    if (input) {
      input.addEventListener("input", () => renderCmdResults(input.value));
      input.addEventListener("keydown", (e) => {
        const links = Array.from(resultsEl.querySelectorAll(".cmd-item"));
        if (!links.length) return;
        if (e.key === "ArrowDown") {
          e.preventDefault();
          selectedIdx = (selectedIdx + 1) % links.length;
        } else if (e.key === "ArrowUp") {
          e.preventDefault();
          selectedIdx = (selectedIdx - 1 + links.length) % links.length;
        } else if (e.key === "Enter") {
          e.preventDefault();
          links[selectedIdx]?.click();
          return;
        }
        links.forEach((l, i) => l.classList.toggle("selected", i === selectedIdx));
        links[selectedIdx]?.scrollIntoView({ block: "nearest" });
      });
    }
  });
})();
