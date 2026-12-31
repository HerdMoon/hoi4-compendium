(() => {
  "use strict";

  const esc = (s) => (window.hoi4EscapeHtml ? window.hoi4EscapeHtml(s) : String(s ?? ""));

  // =========================================================
  // 1. DOCTRINES EXPLORER (doctrines.html)
  // =========================================================
  function initDoctrines() {
    const root = document.getElementById("doctrine-explorer");
    const data = window.__HOI4_DOCTRINES__;
    if (!root || !data) return;

    const FOLDER_LABELS = {
      all: "全部领域 (90)",
      land: "陆军 (32)",
      air: "空军 (25)",
      naval: "海军 (25)",
      special_forces: "特种部队 (8)",
    };

    let activeFolder = "land";
    let activeTrack = "all";
    let onlySpecial = false;
    let query = "";

    const tabBar = root.querySelector("#doc-folder-tabs");
    const trackSel = root.querySelector("#doc-track-select");
    const searchInput = root.querySelector("#doc-search-input");
    const specialChk = root.querySelector("#doc-only-special");
    const tracksTable = root.querySelector("#doc-tracks-tbody");
    const grid = root.querySelector("#doc-sub-grid");
    const countEl = root.querySelector("#doc-count-label");

    function renderFolderTabs() {
      tabBar.innerHTML = Object.entries(FOLDER_LABELS)
        .map(
          ([k, label]) =>
            `<button type="button" class="tab-btn${k === activeFolder ? " active" : ""}" data-folder="${k}">${esc(label)}</button>`
        )
        .join("");
      tabBar.querySelectorAll("button").forEach((btn) => {
        btn.addEventListener("click", () => {
          activeFolder = btn.getAttribute("data-folder");
          activeTrack = "all";
          renderFolderTabs();
          renderTrackOptions();
          renderView();
        });
      });
    }

    function renderTrackOptions() {
      const tracks = data.tracks.filter((t) => activeFolder === "all" || t.folder === activeFolder);
      trackSel.innerHTML =
        `<option value="all">全部轨道（${tracks.length} 条）</option>` +
        tracks.map((t) => `<option value="${esc(t.id)}">${esc(t.name)}</option>`).join("");
      trackSel.value = activeTrack;
    }

    function renderView() {
      const q = query.trim().toLowerCase();
      const tracks = data.tracks.filter((t) => activeFolder === "all" || t.folder === activeFolder);
      tracksTable.innerHTML = tracks
        .map((t) => {
          const mult = t.mastery ? t.mastery.multiplier : 1;
          const capManpower = Math.round(100000 / mult).toLocaleString();
          return `<tr>
            <td><strong>${esc(t.name)}</strong></td>
            <td>${esc(t.mastery ? t.mastery.units.join(" / ") : "—")}</td>
            <td class="num"><strong>${mult}×</strong></td>
            <td class="num">≈ ${capManpower} 人力</td>
            <td>${esc(t.active_note)}</td>
          </tr>`;
        })
        .join("");

      const subs = data.subdoctrines.filter((s) => {
        if (activeFolder !== "all" && s.folder !== activeFolder) return false;
        if (activeTrack !== "all" && !s.tracks.includes(activeTrack)) return false;
        if (onlySpecial && !s.has_special_avail && !s.has_mastery_override && s.xor.length === 0) return false;
        if (q) {
          const hay = (
            s.name + " " + s.id + " " + s.track_name + " " + s.available_text + " " + s.mastery_summary + " " + s.desc + " " + (s.reward_names || []).join(" ")
          ).toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      countEl.textContent = `当前显示 ${subs.length} / ${data.subdoctrines.length} 个子学说`;
      if (!subs.length) {
        grid.innerHTML = `<div class="card" style="grid-column:1/-1;text-align:center;color:var(--ink-muted)">没有符合筛选条件的子学说，可放宽搜索词或取消勾选特殊条件过滤。</div>`;
        return;
      }

      grid.innerHTML = subs
        .map((s) => {
          const cls = s.has_special_avail ? " has-special" : s.has_mastery_override ? " has-override" : "";
          const pills = [];
          pills.push(`<span class="tag-pill info">${esc(s.track_name)}</span>`);
          pills.push(`<span class="tag-pill">${s.xp_cost} XP</span>`);
          pills.push(`<span class="tag-pill">${esc(s.tier_desc)}</span>`);
          if (s.has_special_avail) pills.push(`<span class="tag-pill special">特殊前置</span>`);
          if (s.has_mastery_override) pills.push(`<span class="tag-pill override">覆写精通源</span>`);
          if (s.xor_names && s.xor_names.length) pills.push(`<span class="tag-pill special">互斥：${esc(s.xor_names.join("、"))}</span>`);
          const rewHtml = s.reward_names && s.reward_names.length
            ? `<div class="doc-rewards"><strong>精通阶段：</strong>${s.reward_names.map((r, i) => `${i + 1}. ${esc(r)}`).join(" → ")}</div>`
            : "";
          return `<article class="doc-card${cls}">
            <div class="doc-card-head">
              <strong>${esc(s.name)}</strong>
            </div>
            <div>${pills.join("")}</div>
            <div class="doc-meta">
              <div><strong>触发条件：</strong>${esc(s.available_text)}</div>
              <div><strong>精通增益源：</strong>${esc(s.mastery_summary || "按所属轨道默认规则")}</div>
              ${s.desc ? `<div style="margin-top:4px;opacity:.9">${esc(s.desc)}</div>` : ""}
            </div>
            ${rewHtml}
          </article>`;
        })
        .join("");
    }

    trackSel.addEventListener("change", () => {
      activeTrack = trackSel.value;
      renderView();
    });
    searchInput.addEventListener("input", () => {
      query = searchInput.value;
      renderView();
    });
    specialChk.addEventListener("change", () => {
      onlySpecial = specialChk.checked;
      renderView();
    });

    renderFolderTabs();
    renderTrackOptions();
    renderView();
  }

  // =========================================================
  // 2. ACHIEVEMENTS ROADMAP TRACKER (achievements.html)
  // =========================================================
  function initAchievements() {
    const root = document.getElementById("ach-tracker");
    const data = window.__HOI4_ACHIEVEMENTS__;
    if (!root || !data) return;

    const STORAGE_KEY = "hoi4_compendium_done_runs_v1";
    let doneSet = new Set();
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      if (Array.isArray(saved)) doneSet = new Set(saved);
    } catch (_) {}

    function saveDone() {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(doneSet)));
    }

    const searchEl = root.querySelector("#ach-search");
    const stageEl = root.querySelector("#ach-stage");
    const diffEl = root.querySelector("#ach-diff");
    const tbody = root.querySelector("#ach-tbody");
    const statEl = root.querySelector("#ach-progress-summary");
    const barDone = root.querySelector("#ach-bar-done");
    const barLocal = root.querySelector("#ach-bar-local");
    const resetBtn = root.querySelector("#ach-reset-btn");

    const allRuns = data.runs || [];

    function updateHeader() {
      let extraAchs = 0;
      let doneRuns = 0;
      allRuns.forEach((r) => {
        if (doneSet.has(r.id)) {
          doneRuns += 1;
          extraAchs += r.achs.length;
        }
      });
      const baseUnlocked = data.base_unlocked || 220;
      const total = data.total || 298;
      const nowUnlocked = Math.min(total, baseUnlocked + extraAchs);
      const pctBase = ((baseUnlocked / total) * 100).toFixed(1);
      const pctExtra = ((extraAchs / total) * 100).toFixed(1);
      const pctTotal = ((nowUnlocked / total) * 100).toFixed(1);
      statEl.innerHTML = `Steam 基准已解锁 <strong>${baseUnlocked} / ${total}</strong>（${pctBase}%）｜本地已勾选完成 <strong>${doneRuns} / ${allRuns.length}</strong> 档（+${extraAchs} 项）｜总进度 <strong>${nowUnlocked} / ${total}（${pctTotal}%）</strong>`;
      barDone.style.width = `${pctBase}%`;
      barLocal.style.width = `${pctExtra}%`;
    }

    function renderRows() {
      const q = (searchEl.value || "").trim().toLowerCase();
      const st = stageEl.value;
      const df = diffEl.value;

      const filtered = allRuns.filter((r) => {
        if (st !== "all" && r.stage !== st) return false;
        if (df !== "all" && String(r.diff) !== df) return false;
        if (q) {
          const hay = (
            `#${r.seq} ${r.country} ${r.tag} ${r.route} ${r.dlc} ` +
            r.ach_details.map((a) => `${a.api} ${a.name} ${a.desc}`).join(" ")
          ).toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      });

      const guideMap = {
        ENG_HIS: "runs-01-10.html#run-5",
        BEL_DEM: "runs-01-10.html#run-6",
        RAJ_MUG: "runs-01-10.html#run-7",
        AST_ANZ: "runs-01-10.html#run-8",
        PHI_SPA: "runs-01-10.html#run-9",
        CHI_FAS: "runs-01-10.html#run-10",
      };
      tbody.innerHTML = filtered
        .map((r) => {
          const checked = doneSet.has(r.id);
          const stars = "★".repeat(r.diff) + "☆".repeat(Math.max(0, 5 - r.diff));
          const dlcBadge = r.dlc ? `<span class="tag-pill special">${esc(r.dlc)}</span>` : `<span class="tag-pill ok">立即可玩</span>`;
          const guideLink = guideMap[r.id] ? ` <a href="${guideMap[r.id]}" class="tag-pill info">深度攻略 →</a>` : "";
          const achHtml = r.ach_details
            .map((a) => `<div><strong>${esc(a.name)}</strong> <span style="color:var(--ink-muted);font-size:12px">— ${esc(a.desc)}</span></div>`)
            .join("");
          return `<tr class="${checked ? "ach-row-done" : ""}">
            <td style="text-align:center"><input type="checkbox" class="ach-check" data-run-id="${esc(r.id)}" ${checked ? "checked" : ""}></td>
            <td class="num"><strong>#${r.seq}</strong></td>
            <td><strong>${esc(r.country)}</strong> <code>${esc(r.tag)}</code><br>${dlcBadge}${guideLink}</td>
            <td>${esc(r.route)}</td>
            <td class="num" style="color:var(--accent)">${stars}</td>
            <td>${achHtml}</td>
          </tr>`;
        })
        .join("");

      tbody.querySelectorAll(".ach-check").forEach((chk) => {
        chk.addEventListener("change", () => {
          const rid = chk.getAttribute("data-run-id");
          if (chk.checked) doneSet.add(rid);
          else doneSet.delete(rid);
          saveDone();
          updateHeader();
          renderRows();
        });
      });
    }

    searchEl.addEventListener("input", renderRows);
    stageEl.addEventListener("change", renderRows);
    diffEl.addEventListener("change", renderRows);
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        doneSet.clear();
        saveDone();
        updateHeader();
        renderRows();
      });
    }

    updateHeader();
    renderRows();
  }

  // =========================================================
  // 3. 4-IN-1 COMBAT / AA / SUPPLY / AIR LAB (lab.html)
  // =========================================================
  function initLab() {
    if (!document.getElementById("hoi4-lab-root")) return;

    // --- Calc 1: Land Combat Damage & Multi-Division Defense Pool ---
    const c1Ids = ["c1-divs", "c1-atk", "c1-def", "c1-armor", "c1-org"];
    function updateCalc1() {
      const divs = +document.getElementById("c1-divs").value;
      const atkPerDiv = +document.getElementById("c1-atk").value;
      const defPool = +document.getElementById("c1-def").value;
      const armorAdv = document.getElementById("c1-armor").checked;
      const defOrg = +document.getElementById("c1-org").value;

      document.getElementById("c1-divs-v").textContent = `${divs} 个师`;
      document.getElementById("c1-atk-v").textContent = `${atkPerDiv} 有效攻/师`;
      document.getElementById("c1-def-v").textContent = `${defPool} 防御池`;
      document.getElementById("c1-org-v").textContent = `${defOrg} 组织度`;

      const totalAtk = divs * atkPerDiv;
      const blocked = Math.min(totalAtk, defPool);
      const unblocked = Math.max(0, totalAtk - defPool);
      // 1 attack = 0.1 attack points per hour in engine scaling -> hits = blocked*0.01 + unblocked*0.04
      // Expected org dmg per hit: 1d4 avg 2.5 * 0.053 = 0.1325 (normal); 1d6 avg 3.5 * 0.053 = 0.1855 (armor adv)
      const avgOrgDice = armorAdv ? 3.5 : 2.5;
      const avgStrDice = 1.5;
      const hitsPerHour = (blocked / 10) * 0.1 + (unblocked / 10) * 0.4;
      const orgPerHour = hitsPerHour * avgOrgDice * 0.053;
      const strPerHour = hitsPerHour * avgStrDice * 0.060;
      const hoursToBreak = orgPerHour > 0 ? defOrg / orgPerHour : Infinity;

      document.getElementById("c1-res").innerHTML = `
        <div class="calc-kpis">
          <div class="calc-kpi"><small>合计有效攻击 / 破防溢出</small><strong>${totalAtk}（溢出 ${unblocked}）</strong></div>
          <div class="calc-kpi"><small>每小时期望命中数</small><strong>${hitsPerHour.toFixed(2)} 次/h</strong></div>
          <div class="calc-kpi"><small>每小时组织度伤害</small><strong class="pos">${orgPerHour.toFixed(3)} /h</strong></div>
          <div class="calc-kpi"><small>打空 ${defOrg} 组织度预计</small><strong>${hoursToBreak.toFixed(1)} 小时</strong></div>
        </div>
        <div>每小时期望兵力（HP）伤害：<code>${strPerHour.toFixed(3)}</code>｜未破防攻击 <code>${blocked}</code>（10%命中）+ 破防暴击 <code>${unblocked}</code>（40%命中，伤害×4）${armorAdv ? "｜<strong>已激活金盾 1d6 组织度骰</strong>" : ""}。</div>
      `;
    }
    c1Ids.forEach((id) => document.getElementById(id)?.addEventListener("input", updateCalc1));
    updateCalc1();

    // --- Calc 2: Divisional Anti-Air Quantitative Calculator ---
    function updateCalc2() {
      const aa = +document.getElementById("c2-aa").value;
      const redAirPct = +document.getElementById("c2-redair").value;
      document.getElementById("c2-aa-v").textContent = `${aa.toFixed(1)} 对空攻击`;
      document.getElementById("c2-redair-v").textContent = `${redAirPct}% 敌方制空`;

      const casRed = Math.min(75, aa * 0.175 * 100);
      const aaPow = Math.pow(aa, 1.5);
      const redAirMit = 75 * (aaPow / (aaPow + 625));
      const baseDefPen = 35 * (redAirPct / 100);
      const actualDefPen = baseDefPen * (1 - redAirMit / 100);
      const shootCap = aa * 0.5;

      document.getElementById("c2-res").innerHTML = `
        <div class="calc-kpis">
          <div class="calc-kpi"><small>CAS 对地伤害减免（上限 75%）</small><strong class="pos">-${casRed.toFixed(1)}%</strong></div>
          <div class="calc-kpi"><small>红空防御惩罚抵消比例</small><strong>${redAirMit.toFixed(1)}%</strong></div>
          <div class="calc-kpi"><small>实际防御/突破减益</small><strong class="${actualDefPen > 20 ? "neg" : ""}">-${actualDefPen.toFixed(1)}%（原 -${baseDefPen.toFixed(1)}%）</strong></div>
          <div class="calc-kpi"><small>单轮击落比例标尺（线性）</small><strong>${shootCap.toFixed(1)}% 标尺</strong></div>
        </div>
        <div>${aa >= 4.3 ? "✅ 已吃满 <strong>-75% CAS 减伤上限</strong>（阈值仅 4.3 对空）" : "⚠️ 尚未吃满 75% CAS 减伤（挂 1 支 1936 支援防空 15.2 即可瞬间吃满）"}。</div>
      `;
    }
    ["c2-aa", "c2-redair"].forEach((id) => document.getElementById(id)?.addEventListener("input", updateCalc2));
    updateCalc2();

    // --- Calc 3: Tile Supply Flow Calculator ---
    function updateCalc3() {
      const rail = +document.getElementById("c3-rail").value;
      const moto = +document.getElementById("c3-moto").value;
      const dist = +document.getElementById("c3-dist").value;
      const infra = +document.getElementById("c3-infra").value;
      const terrainPen = +document.getElementById("c3-terrain").value;
      const river = document.getElementById("c3-river").checked;

      document.getElementById("c3-rail-v").textContent = `${rail} 级铁路`;
      document.getElementById("c3-dist-v").textContent = `离站 ${dist} 格`;
      document.getElementById("c3-infra-v").textContent = `${infra} 级基建`;

      const hubCap = 10 + 5 * rail;
      const motoBonus = moto === 0 ? 0 : moto === 1 ? 1.1 : 2.2;
      const f0 = 2.8 + 0.34 * rail + motoBonus;
      const kEnv = (1 - 0.06 * infra) * (1 + terrainPen + (river ? 0.2 : 0));
      let cumDrop = 0;
      const steps = [];
      for (let i = 1; i <= dist; i++) {
        const baseStep = 0.5 + (i - 1) * 0.7;
        const stepDrop = baseStep * kEnv;
        cumDrop += stepDrop;
        steps.push(`第${i}步 -${stepDrop.toFixed(2)}`);
      }
      const rawFlow = Math.max(0, f0 - cumDrop);
      const localSupply = infra * 0.3 + 0.2;
      const totalTile = rawFlow + localSupply;

      document.getElementById("c3-res").innerHTML = `
        <div class="calc-kpis">
          <div class="calc-kpi"><small>补给站总吞吐（水塔上限）</small><strong>${hubCap.toFixed(0)}</strong></div>
          <div class="calc-kpi"><small>站内起点流 F₀（含卡车）</small><strong>${f0.toFixed(2)}</strong></div>
          <div class="calc-kpi"><small>该格辐射流（衰减后）</small><strong class="${rawFlow < 1 ? "neg" : "pos"}">${rawFlow.toFixed(2)}</strong></div>
          <div class="calc-kpi"><small>单格可用总补给（含估算本地）</small><strong>${totalTile.toFixed(2)}</strong></div>
        </div>
        <div>环境系数 <code>K = ${kEnv.toFixed(2)}</code>；累计距离衰减 <code>-${cumDrop.toFixed(2)}</code>${steps.length ? `（${steps.join("，")}）` : "（站内第 0 格无衰减）"}。<br><span style="color:var(--ink-muted);font-size:12px">注：开双卡车且距站 ≥3 格时引擎还会叠加 S 曲线平滑缩减（最低不低于 0.25×），实际极限覆盖可达 5~6 格。</span></div>
      `;
    }
    ["c3-rail", "c3-moto", "c3-dist", "c3-infra", "c3-terrain", "c3-river"].forEach((id) =>
      document.getElementById(id)?.addEventListener("input", updateCalc3)
    );
    updateCalc3();

    // --- Calc 4: Air Combat Detection, 3v1 Cap & Exchange Ratio ---
    function updateCalc4() {
      const ourN = +document.getElementById("c4-our-n").value;
      const ourAtk = +document.getElementById("c4-our-atk").value;
      const ourDef = +document.getElementById("c4-our-def").value;
      const ourDet = +document.getElementById("c4-our-det").value / 100;
      const enN = +document.getElementById("c4-en-n").value;
      const enAtk = +document.getElementById("c4-en-atk").value;
      const enDef = +document.getElementById("c4-en-def").value;
      const enDet = +document.getElementById("c4-en-det").value / 100;

      document.getElementById("c4-our-n-v").textContent = `${ourN} 架`;
      document.getElementById("c4-our-atk-v").textContent = `${ourAtk} 空攻`;
      document.getElementById("c4-our-def-v").textContent = `${ourDef} 空防`;
      document.getElementById("c4-our-det-v").textContent = `${Math.round(ourDet * 100)}% 探测`;
      document.getElementById("c4-en-n-v").textContent = `${enN} 架`;
      document.getElementById("c4-en-atk-v").textContent = `${enAtk} 空攻`;
      document.getElementById("c4-en-def-v").textContent = `${enDef} 空防`;
      document.getElementById("c4-en-det-v").textContent = `${Math.round(enDet * 100)}% 探测`;

      const ourEngaged = Math.min(ourN, 3 * enN * ourDet);
      const enEngaged = Math.min(enN, 3 * ourN * enDet);
      // Land air combat: 0.01 * (engaged * atk * 0.2) / targetDef
      const killsEnemy = (0.01 * (ourEngaged * ourAtk * 0.2)) / Math.max(1, enDef);
      const killsUs = (0.01 * (enEngaged * enAtk * 0.2)) / Math.max(1, ourDef);
      const kd = killsUs > 0 ? killsEnemy / killsUs : Infinity;

      document.getElementById("c4-res").innerHTML = `
        <div class="calc-kpis">
          <div class="calc-kpi"><small>我方实际开火架数（3v1上限）</small><strong>${Math.round(ourEngaged)} 架</strong></div>
          <div class="calc-kpi"><small>敌方实际开火架数（3v1上限）</small><strong>${Math.round(enEngaged)} 架</strong></div>
          <div class="calc-kpi"><small>每轮(8h)预计击落敌机 : 己损</small><strong>${killsEnemy.toFixed(1)} : ${killsUs.toFixed(1)}</strong></div>
          <div class="calc-kpi"><small>同速同机动理论交换比</small><strong class="${kd >= 1.5 ? "pos" : kd < 1 ? "neg" : ""}">${kd === Infinity ? "∞" : kd.toFixed(2)} : 1</strong></div>
        </div>
        <div>同速同机动下，单机白板实力正比于 <code>空攻 × 空防</code>（我方 <code>${ourAtk * ourDef}</code> vs 敌方 <code>${enAtk * enDef}</code>）；叠加雷达/探测差距触发 3v1 局部多打少后，实战滚雪球会进一步拉大。</div>
      `;
    }
    ["c4-our-n", "c4-our-atk", "c4-our-def", "c4-our-det", "c4-en-n", "c4-en-atk", "c4-en-def", "c4-en-det"].forEach((id) =>
      document.getElementById(id)?.addEventListener("input", updateCalc4)
    );
    updateCalc4();
  }

  document.addEventListener("DOMContentLoaded", () => {
    initDoctrines();
    initAchievements();
    initLab();
  });
})();
