/* EKIDEN · Adaptive Multi-Layer Star Graph Engine */
(function () {
  const DATA = window.EKIDEN_DATA;
  if (!DATA) return;

  const athleteById = new Map(DATA.athletes.map((a) => [a.id, a]));
  const unitById = new Map(DATA.units.map((u) => [u.id, u]));
  const appsByAthlete = new Map();
  const appsByUnit = new Map();

  for (const app of DATA.appearances) {
    if (!appsByAthlete.has(app.athlete_id)) appsByAthlete.set(app.athlete_id, []);
    appsByAthlete.get(app.athlete_id).push(app);
    if (!appsByUnit.has(app.unit_id)) appsByUnit.set(app.unit_id, []);
    appsByUnit.get(app.unit_id).push(app);
  }
  for (const lst of appsByUnit.values()) lst.sort((a, b) => a.time_sec - b.time_sec);

  const LS_KEY = "ekiden_custom_portraits_v2";
  let customPortraits = {};
  try { customPortraits = JSON.parse(localStorage.getItem(LS_KEY) || "{}"); } catch (_) {}

  function portraitUrl(athlete, preferBust = false) {
    if (!athlete) return null;
    if (customPortraits[athlete.id]) return customPortraits[athlete.id];
    if (preferBust && athlete.portrait_bust) return athlete.portrait_bust;
    return athlete.portrait || null;
  }

  const QUICK_SETS = [
    { id: "star-main", label: "工藤 · 黒田 · 山川 · 前田", ids: ["早稲田·工藤慎作", "青山学院·黒田朝日", "駒澤·山川拓馬", "東京農業·前田和摩"], focal: "早稲田·工藤慎作" },
    { id: "march-10k", label: "黒田朝日 · 藤田大智 · 岡田開成 · 飯田翔大", ids: ["青山学院·黒田朝日", "中央·藤田大智", "中央·岡田開成", "青山学院·飯田翔大"], focal: "青山学院·黒田朝日" },
    { id: "speed-5k", label: "佐藤圭汰 · 鈴木琉胤 · 吉岡大翔 · 山口智規", ids: ["駒澤·佐藤圭汰", "早稲田·鈴木琉胤", "順天堂·吉岡大翔", "早稲田·山口智規"], focal: "早稲田·鈴木琉胤" },
    { id: "aces-net", label: "野中恒亨 · 楠岡由浩 · 小池莉希 · キップケメイ", ids: ["国学院·野中恒亨", "帝京·楠岡由浩", "創価·小池莉希", "日本·キップケメイ"], focal: "国学院·野中恒亨" },
    { id: "tajima-hanaoka", label: "田島駿介 × 花岡寿哉", ids: ["日本体育·田島駿介", "東海·花岡寿哉"], focal: "日本体育·田島駿介" },
  ];

  const state = {
    pool: [...QUICK_SETS[0].ids],
    focalId: QUICK_SETS[0].focal,
    activeView: "star", // 'star' | 'races' | 'profile'
    category: "all",
    window: "all",
    theme: "dark",
    frame: "auto",
    drawer: null,
    selectedEdgeKey: null,
    filterOpen: false,
    uploadingAthleteId: null,
    raceScope: "all",   // 'all' | 'pool'
    raceType: "all",    // 'all' | 'ekiden' | 'meet' | 'road' | 'ic'
    raceQuery: "",
  };

  function obsDateStr() {
    return DATA.meta.post_obs_date;
  }

  function daysBetween(a, b) {
    return Math.round(Math.abs(new Date(a + "T00:00:00") - new Date(b + "T00:00:00")) / 86400000);
  }

  function daysAgo(d) {
    return Math.round((new Date(obsDateStr() + "T00:00:00") - new Date(d + "T00:00:00")) / 86400000);
  }

  function fmtDiff(sec) {
    const abs = Math.abs(sec);
    if (abs < 0.005) return "同秒";
    if (abs < 60) {
      const s = Math.abs(abs - Math.round(abs)) < 0.01 ? Math.round(abs) : abs.toFixed(2);
      return `${s}s`;
    }
    const m = Math.floor(abs / 60);
    const r = Math.round(abs - m * 60);
    return r ? `${m}m${r}s` : `${m}m`;
  }

  function unitOk(u, ignoreWin = false) {
    const d = daysAgo(u.date);
    if (d < 0) return false;
    if (!ignoreWin) {
      if (state.window === "90d" && d > 90) return false;
      if (state.window === "365d" && d > 365) return false;
    }
    if (state.category === "all") return true;
    if (state.category === "long") return u.is_long && u.category !== "mountain_5" && u.category !== "mountain_6";
    if (state.category === "road_half") return u.category === "road_half";
    if (state.category === "ekiden") return u.category === "ekiden" || u.category === "mountain_5" || u.category === "mountain_6";
    if (state.category === "track") return u.category === "track";
    if (state.category === "mountain") return u.category === "mountain_5" || u.category === "mountain_6";
    return true;
  }

  function filteredApps(id, ignoreWin = false) {
    return (appsByAthlete.get(id) || [])
      .map((app) => ({ app, unit: unitById.get(app.unit_id) }))
      .filter(({ unit }) => unitOk(unit, ignoreWin))
      .sort((a, b) => b.unit.date.localeCompare(a.unit.date));
  }

  function comparePair(aId, bId, ignoreWin = false) {
    const aApps = filteredApps(aId, ignoreWin);
    const bMap = new Map(filteredApps(bId, ignoreWin).map((x) => [x.unit.id, x]));
    const matches = [];
    let indW = 0, indL = 0, ekF = 0, ekS = 0;

    for (const a of aApps) {
      const b = bMap.get(a.unit.id);
      if (!b) continue;
      const diff = a.app.time_sec - b.app.time_sec;
      const close = a.unit.distance_km > 0 && Math.abs(diff) / a.unit.distance_km < 0.5;
      if (a.unit.mode === "individual") {
        if (diff < -0.001) indW++;
        else if (diff > 0.001) indL++;
      } else {
        if (diff < -0.001) ekF++;
        else if (diff > 0.001) ekS++;
      }
      matches.push({ unit: a.unit, aApp: a.app, bApp: b.app, diff, close });
    }

    const bAll = filteredApps(bId, ignoreWin);
    const diffLegNotes = [];
    for (const a of aApps) {
      if (a.unit.mode !== "ekiden") continue;
      const other = bAll.find((b) => b.unit.event === a.unit.event && b.unit.leg !== a.unit.leg);
      if (other) diffLegNotes.push({ event: a.unit.event, date: a.unit.date, aUnit: a.unit, aApp: a.app, bUnit: other.unit, bApp: other.app });
    }
    return { matches, indW, indL, ekF, ekS, total: matches.length, latest: matches[0] || null, diffLegNotes };
  }

  // Score candidate intermediate runners C who have direct H2H with BOTH aId and bId
  function findBestBridgeRunners(aId, bId, excludeIds = new Set(), maxCount = 3) {
    const aApps = filteredApps(aId);
    const bApps = filteredApps(bId);
    const aUnitIds = new Set(aApps.map((x) => x.unit.id));
    const bUnitIds = new Set(bApps.map((x) => x.unit.id));

    const candSet = new Set();
    for (const uid of aUnitIds) {
      for (const app of appsByUnit.get(uid) || []) {
        if (app.athlete_id !== aId && app.athlete_id !== bId && !excludeIds.has(app.athlete_id)) {
          candSet.add(app.athlete_id);
        }
      }
    }

    const scored = [];
    for (const cid of candSet) {
      const cApps = filteredApps(cid);
      const hitB = cApps.some((x) => bUnitIds.has(x.unit.id));
      if (!hitB) continue;

      const cmpA = comparePair(aId, cid);
      const cmpB = comparePair(cid, bId);
      if (cmpA.total === 0 || cmpB.total === 0) continue;

      // Best race pair gap between A-C and C-B
      let minGap = 9999;
      let hasSandwich = false;
      for (const m1 of cmpA.matches) {
        for (const m2 of cmpB.matches) {
          const g = daysBetween(m1.unit.date, m2.unit.date);
          if (g < minGap) minGap = g;
          // m1.diff = A - C (<0 => A>C); m2.diff = C - B (<0 => C>B)
          if ((m1.diff < 0 && m2.diff < 0) || (m1.diff > 0 && m2.diff > 0)) {
            hasSandwich = true;
          }
        }
      }

      const ath = athleteById.get(cid);
      const hasPic = portraitUrl(ath, true) ? 1 : 0;
      const recency = Math.max(daysAgo(cmpA.latest.unit.date), daysAgo(cmpB.latest.unit.date));
      const score =
        (hasSandwich ? 2.6 : 1.0) *
        (hasPic ? 3.2 : 1.0) *
        Math.min(2.2, 0.8 + 0.35 * (cmpA.total + cmpB.total)) *
        Math.exp((-Math.LN2 * minGap) / 180) *
        Math.exp((-Math.LN2 * recency) / 365);

      scored.push({ athlete: ath, cmpA, cmpB, minGap, hasSandwich, score });
    }

    scored.sort((x, y) => y.score - x.score);
    return scored.slice(0, maxCount);
  }

  function fmtGrade(athlete) {
    if (!athlete) return "";
    if (athlete.grade_label) return athlete.grade_label;
    if (athlete.grade >= 1 && athlete.grade <= 4) return `大${"一二三四"[athlete.grade - 1]}`;
    return "";
  }

  function renderPedestal(athlete, sizeMode = "outer", isBridge = false) {
    const url = portraitUrl(athlete, true);
    const dims = {
      focal: { ring: 130, cut: 170, kanji: 28 },
      outer: { ring: 88, cut: 118, kanji: 20 },
      layer1: { ring: 78, cut: 106, kanji: 18 },
      layer2: { ring: 82, cut: 112, kanji: 19 },
    }[sizeMode] || { ring: 86, cut: 114, kanji: 20 };
    const gTxt = fmtGrade(athlete);

    return `
      <div class="pedestal-wrap" style="--ring-color:${athlete.color}">
        <div class="pedestal-ring" data-portrait-athlete="${athlete.id}" style="width:${dims.ring}px;height:${dims.ring}px">
          ${url ? `<img class="pedestal-cutout" src="${url}" alt="${athlete.name_ja}" style="height:${dims.cut}px" />` : `<span class="pedestal-kanji" style="font-size:${dims.kanji}px">${athlete.name_ja.slice(0, 2)}</span>`}
        </div>
        <div class="pedestal-plate">
          <span class="pedestal-name">${athlete.name_ja}${isBridge ? `<span class="bridge-role-tag">中间人</span>` : ""}</span>
          <span class="pedestal-school">${athlete.school_short}${gTxt ? ` · ${gTxt}` : ""}</span>
        </div>
      </div>
    `;
  }

  function renderMiniThumb(athlete) {
    const url = portraitUrl(athlete, true);
    return `<div class="mini-thumb" style="--ring-color:${athlete.color}">${url ? `<img src="${url}" alt="${athlete.name_ja}" />` : athlete.name_ja.slice(0, 2)}</div>`;
  }

  function edgePillText(fromAth, toAth, cmp) {
    if (cmp.total === 0) return { muted: true, main: "暂无交手", sub: "" };
    const parts = [];
    if (cmp.ekF + cmp.ekS > 0) parts.push(`驿传 ${cmp.ekF}:${cmp.ekS}`);
    if (cmp.indW + cmp.indL > 0) parts.push(`个人 ${cmp.indW}:${cmp.indL}`);
    const lt = cmp.latest;
    const dHtml =
      lt.diff < -0.001
        ? `<span class="pos">${fromAth.name_ja.slice(0, 2)}快${fmtDiff(lt.diff)}</span>`
        : lt.diff > 0.001
          ? `<span class="neg">${toAth.name_ja.slice(0, 2)}快${fmtDiff(lt.diff)}</span>`
          : "同秒";
    return { muted: false, main: parts.join(" · "), sub: `${lt.unit.short} ${dHtml}` };
  }

  function renderRosterDockHtml() {
    return `
      <div class="roster-dock" id="rosterDock">
        ${state.pool
          .map((id) => {
            const a = athleteById.get(id);
            const isFocal = id === state.focalId;
            return `
              <span class="roster-chip ${isFocal ? "active" : ""}" style="--ring-color:${a.color}" data-focus-pill="${id}">
                <span class="school-dot" style="background:${a.color}"></span>
                <span>${a.name_ja}</span>
                ${state.pool.length > 1 ? `<button type="button" class="pool-pill-x" data-remove-pill="${id}" title="移出">×</button>` : ""}
              </span>`;
          })
          .join("")}
        ${state.pool.length < 8 ? `<button type="button" class="roster-add-btn" id="dockAddBtn">+ 添加选手</button>` : ""}
      </div>
    `;
  }

  const stageEl = document.getElementById("stage");
  const drawerEl = document.getElementById("drawer");
  const drawerInnerEl = document.getElementById("drawerInner");

  function renderTopbar() {
    document.querySelectorAll("#viewNav button").forEach((b) => {
      b.classList.toggle("active", b.dataset.view === state.activeView);
    });

    document.querySelectorAll("#categoryFilter button").forEach((b) => b.classList.toggle("active", b.dataset.cat === state.category));
    document.querySelectorAll("#windowFilter button").forEach((b) => b.classList.toggle("active", b.dataset.win === state.window));
    document.querySelectorAll("#frameToggle button").forEach((b) => b.classList.toggle("active", b.dataset.frame === state.frame));

    const dirty = state.category !== "all" || state.window !== "all" || state.frame !== "auto";
    document.getElementById("filterDot").hidden = !dirty;
    document.getElementById("filterPopover").hidden = !state.filterOpen;

    document.body.dataset.theme = state.theme;
    document.body.dataset.frame = state.frame;
    document.getElementById("themeLabel").textContent = state.theme === "dark" ? "白底" : "暗场";
  }

  // 1) PROFILE VIEW (1 Runner)
  function renderProfile(id) {
    const a = athleteById.get(id);
    const apps = filteredApps(id);
    const recent = apps[0] || null;
    const url = portraitUrl(a, false);

    const rivalCount = new Map();
    for (const { unit } of apps) {
      for (const p of appsByUnit.get(unit.id) || []) {
        if (p.athlete_id !== id) rivalCount.set(p.athlete_id, (rivalCount.get(p.athlete_id) || 0) + 1);
      }
    }
    const rivals = [...rivalCount.entries()]
      .sort((x, y) => y[1] - x[1])
      .slice(0, 7)
      .map(([rid]) => ({ athlete: athleteById.get(rid), cmp: comparePair(id, rid) }));

    stageEl.innerHTML = `
      <div class="profile-wrap">
        <div class="profile-cover" style="--hero-color:${a.color}">
          <div class="profile-bg-kanji">${a.school_short}</div>
          <div class="profile-figure-box" data-portrait-athlete="${a.id}">
            <div class="profile-figure-glow"></div>
            ${
              url
                ? `<img class="profile-figure-img" src="${url}" alt="${a.name_ja}" />`
                : `<div class="pedestal-ring" style="width:180px;height:180px;--ring-color:${a.color};margin-bottom:44px"><span class="pedestal-kanji" style="font-size:48px">${a.name_ja.slice(0, 2)}</span></div>`
            }
          </div>
          <div class="profile-info-col">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap">
              <div class="school-pill"><span class="school-dot" style="background:${a.color}"></span>${a.school}大学${fmtGrade(a) ? ` · ${a.graduated ? `${fmtGrade(a)}（已毕业）` : fmtGrade(a)}` : ""}${a.hs ? ` · ${a.hs}` : ""}</div>
              <button type="button" class="tool-btn" data-view="star" style="font-size:12px;padding:4px 10px">回到星图 ↗</button>
            </div>
            <h1 class="profile-title-name">${a.name_ja}</h1>
            <div class="pb-strip">
              <div class="pb-stat"><div class="pb-stat-k">5000m</div><div class="pb-stat-v num">${a.pb.m5000 || "—"}</div></div>
              <div class="pb-stat"><div class="pb-stat-k">10000m</div><div class="pb-stat-v num">${a.pb.m10000 || "—"}</div></div>
              <div class="pb-stat"><div class="pb-stat-k">半马</div><div class="pb-stat-v num">${a.pb.half || "—"}</div></div>
            </div>
            ${(() => {
              // Compact growth trend pill when >= 2 same-distance performances exist
              const buckets = [
                { key: "10000m", pts: apps.filter((x) => x.unit.category === "track" && x.unit.distance_km === 10).reverse() },
                { key: "半马", pts: apps.filter((x) => x.unit.category === "road_half" && x.unit.distance_km >= 20).reverse() },
                { key: "5000m", pts: apps.filter((x) => x.unit.category === "track" && x.unit.distance_km === 5).reverse() },
              ].filter((b) => b.pts.length >= 2);
              const bestB = buckets.sort((x, y) => y.pts.length - x.pts.length)[0];
              if (!bestB) return "";
              const pts = bestB.pts;
              const secs = pts.map((p) => p.app.time_sec);
              const minS = Math.min(...secs), maxS = Math.max(...secs);
              const span = Math.max(maxS - minS, 1);
              const sw = 132, sh = 28;
              const coords = pts.map((p, i) => {
                const px = 6 + (i * (sw - 12)) / Math.max(pts.length - 1, 1);
                // Faster (smaller time_sec) goes HIGHER on chart!
                const py = 5 + ((p.app.time_sec - minS) / span) * (sh - 10);
                return `${px.toFixed(1)},${py.toFixed(1)}`;
              });
              const delta = pts[0].app.time_sec - pts[pts.length - 1].app.time_sec;
              const deltaTxt = delta > 0.5 ? `提升 ${fmtDiff(delta)}` : delta < -0.5 ? `差 ${fmtDiff(delta)}` : "持平";
              return `
                <div class="profile-trend-strip">
                  <span style="font-size:11.5px;color:var(--text-secondary)">${bestB.key}轨迹 (${pts.length}场)</span>
                  <svg width="${sw}" height="${sh}" viewBox="0 0 ${sw} ${sh}" class="trend-svg">
                    <polyline fill="none" stroke="${a.color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" points="${coords.join(" ")}" />
                    ${coords.map((c, i) => `<circle cx="${c.split(",")[0]}" cy="${c.split(",")[1]}" r="${i === coords.length - 1 ? 3.5 : 2.3}" fill="${i === coords.length - 1 ? a.color : "var(--text-secondary)"}" />`).join("")}
                  </svg>
                  <span class="num" style="font-size:12px;font-weight:700">${pts[0].app.time_str} → ${pts[pts.length - 1].app.time_str}</span>
                  <span class="tag">${deltaTxt}</span>
                </div>`;
            })()}
            ${
              recent
                ? `<div class="profile-latest-line">
                     <span style="color:var(--text-secondary)">最近 · ${recent.unit.date} ${recent.unit.name}</span>
                     <strong class="num" style="font-size:18px">${recent.app.time_str}${recent.app.rank ? ` · ${recent.app.rank}位` : ""}</strong>
                   </div>`
                : ""
            }
          </div>
        </div>

        <div class="profile-grid-2">
          <div class="card">
            <div class="card-head"><span>常遇对手</span></div>
            ${rivals
              .map(({ athlete: r, cmp }) => {
                const rec = [cmp.indW + cmp.indL ? `个人 ${cmp.indW}:${cmp.indL}` : "", cmp.ekF + cmp.ekS ? `驿传 ${cmp.ekF}:${cmp.ekS}` : ""].filter(Boolean).join(" · ");
                return `
                  <div class="list-row" data-open-duel="${r.id}">
                    <div style="display:flex;align-items:center;gap:10px">
                      ${renderMiniThumb(r)}
                      <div><div style="font-weight:700;font-size:14px">${r.name_ja}</div><div style="font-size:11px;color:var(--text-muted)">${r.school_short}</div></div>
                    </div>
                    <div style="text-align:right">
                      <div style="font-weight:700;font-size:12.5px">${rec}</div>
                      <div style="font-size:11px;color:var(--text-muted)">${cmp.latest ? cmp.latest.unit.short : ""}</div>
                    </div>
                  </div>`;
              })
              .join("")}
          </div>

          <div class="card">
            <div class="card-head"><span>参赛记录</span><span class="tag">${apps.length} 场</span></div>
            ${apps
              .map(
                ({ app, unit }) => `
                <div class="list-row" data-open-race="${unit.id}">
                  <div>
                    <div style="font-weight:700;font-size:13.5px">${unit.name}</div>
                    <div style="font-size:11px;color:var(--text-muted)">${unit.date}</div>
                  </div>
                  <div style="text-align:right">
                    <div class="num" style="font-weight:800;font-size:14.5px">${app.time_str}</div>
                    <div style="font-size:11px;color:var(--text-muted)">${app.rank ? `${app.rank}位 / ${unit.field_size}人` : ""}</div>
                  </div>
                </div>`
              )
              .join("")}
          </div>
        </div>
      </div>
    `;
  }

  // 2) DUEL VIEW (2 Runners · Face-Off Table)
  function renderDuel(aId, bId) {
    const a = athleteById.get(aId);
    const b = athleteById.get(bId);
    const cmp = comparePair(aId, bId);
    const uA = portraitUrl(a, false);
    const uB = portraitUrl(b, false);
    const cntA = filteredApps(aId).length;
    const cntB = filteredApps(bId).length;

    let body = "";
    if (cmp.total > 0) {
      body = `
        <div class="duel-list">
          ${cmp.matches
            .map((m) => {
              const aWin = m.diff < -0.001, bWin = m.diff > 0.001;
              const gap = aWin ? `${a.name_ja.slice(0, 2)}快 ${fmtDiff(m.diff)}` : bWin ? `${b.name_ja.slice(0, 2)}快 ${fmtDiff(m.diff)}` : "同秒";
              return `
                <div class="duel-row" data-duel-race="${m.unit.id}">
                  <div class="duel-t-left">
                    <span class="duel-time num ${aWin ? "win" : ""}" style="${aWin ? `color:${a.color}` : ""}">${m.aApp.time_str}</span>
                    ${m.aApp.rank ? `<span style="font-size:11px;color:var(--text-muted);margin-left:4px">${m.aApp.rank}位</span>` : ""}
                  </div>
                  <div class="duel-t-mid">
                    <div style="font-weight:700;font-size:13.5px">${m.unit.name}</div>
                    <div style="font-size:11.5px;color:var(--text-secondary);margin-top:2px">${m.unit.date} · ${gap}${m.close ? ' <span class="tag">接近</span>' : ""}</div>
                  </div>
                  <div class="duel-t-right">
                    <span class="duel-time num ${bWin ? "win" : ""}" style="${bWin ? `color:${b.color}` : ""}">${m.bApp.time_str}</span>
                    ${m.bApp.rank ? `<span style="font-size:11px;color:var(--text-muted);margin-left:4px">${m.bApp.rank}位</span>` : ""}
                  </div>
                </div>`;
            })
            .join("")}
        </div>`;
    } else {
      const bridges = findBestBridgeRunners(aId, bId, new Set(), 3);
      body = bridges.length
        ? `<div class="bridge-card">
             <div class="bridge-head">
               <strong style="font-size:14px">共同对手桥接</strong>
               <button type="button" class="link-btn" data-two-mode="star">切到星图视图 ↗</button>
             </div>
             ${bridges
               .map((br) => `
                 <div class="anchor-row ${br.hasSandwich ? "sandwich" : ""}">
                   <div style="text-align:right;font-size:12.5px">
                     ${edgePillText(a, br.athlete, br.cmpA).sub}
                   </div>
                   <div style="display:flex;align-items:center;gap:8px;justify-content:center">
                     ${renderMiniThumb(br.athlete)}
                     <div><div style="font-weight:700;font-size:13px">${br.athlete.name_ja}</div><div style="font-size:10.5px;color:var(--text-muted)">${br.athlete.school_short}</div></div>
                   </div>
                   <div style="text-align:left;font-size:12.5px">
                     ${edgePillText(br.athlete, b, br.cmpB).sub}
                   </div>
                   <button type="button" class="add-btn" data-promote-athlete="${br.athlete.id}">+ 加入</button>
                 </div>`)
               .join("")}
           </div>`
        : `<div class="card" style="text-align:center;color:var(--text-secondary)">当前筛选暂无同场或共同对手</div>`;
    }

    stageEl.innerHTML = `
      <div class="duel-wrap">
        <div class="duel-banner" style="--left-color:${a.color};--right-color:${b.color}">
          <div class="duel-fighter left">
            <div class="duel-cutout-wrap" data-solo-athlete="${a.id}" data-portrait-athlete="${a.id}">
              ${uA ? `<img class="duel-cutout-img" src="${uA}" alt="${a.name_ja}" />` : renderPedestal(a, "outer")}
            </div>
            <div class="duel-meta-col">
              <div class="duel-name" data-solo-athlete="${a.id}">${a.name_ja}</div>
              <div class="duel-school">${[a.school_short, fmtGrade(a), `${cntA}场`].filter(Boolean).join(" · ")}</div>
              <div class="duel-pb-compact num"><span>10k ${a.pb.m10000 || "—"}</span><span>半马 ${a.pb.half || "—"}</span></div>
            </div>
          </div>

          <div class="duel-scoreboard">
            ${
              cmp.total > 0
                ? `<div class="score-pill-row">
                     ${cmp.indW + cmp.indL ? `<div class="score-tile"><div class="score-tile-k">个人赛</div><div class="score-tile-v num">${cmp.indW}:${cmp.indL}</div></div>` : ""}
                     ${cmp.ekF + cmp.ekS ? `<div class="score-tile"><div class="score-tile-k">驿传</div><div class="score-tile-v num">${cmp.ekF}:${cmp.ekS}</div></div>` : ""}
                   </div>`
                : `<span class="tag">暂无直接交手</span>`
            }
          </div>

          <div class="duel-fighter right">
            <div class="duel-cutout-wrap" data-solo-athlete="${b.id}" data-portrait-athlete="${b.id}">
              ${uB ? `<img class="duel-cutout-img" src="${uB}" alt="${b.name_ja}" />` : renderPedestal(b, "outer")}
            </div>
            <div class="duel-meta-col">
              <div class="duel-name" data-solo-athlete="${b.id}">${b.name_ja}</div>
              <div class="duel-school">${[b.school_short, fmtGrade(b), `${cntB}场`].filter(Boolean).join(" · ")}</div>
              <div class="duel-pb-compact num"><span>10k ${b.pb.m10000 || "—"}</span><span>半马 ${b.pb.half || "—"}</span></div>
            </div>
          </div>
        </div>
        ${body}
      </div>
    `;
  }

  // 3) ADAPTIVE MULTI-LAYER STAR GRAPH (2–8 Runners, Auto-Bridging Layer 1 -> Layer 2!)
  function renderStarGraph() {
    const focal = athleteById.get(state.focalId);
    const selectedPeers = state.pool.filter((id) => id !== state.focalId);

    // 9:16 Vertical fallback
    if (state.frame === "9x16" || window.innerWidth < 600) {
      const fUrl = portraitUrl(focal, true);
      stageEl.innerHTML = `
        <div class="vertical-star">
          <div style="display:flex;gap:6px;overflow-x:auto;padding-bottom:2px">
            ${state.pool.map((id) => `<button type="button" class="preset-btn ${id === state.focalId ? "active" : ""}" data-star-focus="${id}">${athleteById.get(id).name_ja}</button>`).join("")}
          </div>
          <div class="vertical-hero" style="--hero-color:${focal.color}">
            <div style="padding-bottom:16px">
              <div style="font-size:11px;color:var(--text-secondary)">${focal.school}大学</div>
              <div style="font-size:26px;font-weight:900">${focal.name_ja}</div>
            </div>
            ${fUrl ? `<img src="${fUrl}" alt="${focal.name_ja}" style="height:155px;object-fit:contain" />` : ""}
          </div>
          ${selectedPeers
            .map((pid) => {
              const o = athleteById.get(pid);
              const cmp = comparePair(focal.id, pid);
              if (cmp.total > 0) {
                const pill = edgePillText(focal, o, cmp);
                return `<div class="card" style="padding:10px 14px;display:flex;align-items:center;justify-content:space-between;cursor:pointer" data-edge-pair="${focal.id}|${o.id}">
                  <div style="display:flex;align-items:center;gap:10px">${renderMiniThumb(o)}<strong>${o.name_ja}</strong></div>
                  <div style="text-align:right"><div style="font-weight:800;font-size:13px">${pill.main}</div><div style="font-size:11px;color:var(--text-secondary)">${pill.sub}</div></div>
                </div>`;
              }
              const br = findBestBridgeRunners(focal.id, pid, new Set(), 1)[0];
              return `<div class="card" style="padding:10px 14px;cursor:pointer" data-edge-pair="${br ? `${br.athlete.id}|${o.id}` : `${focal.id}|${o.id}`}">
                <div style="display:flex;align-items:center;justify-content:space-between">
                  <div style="display:flex;align-items:center;gap:10px">${renderMiniThumb(o)}<strong>${o.name_ja}</strong></div>
                  <span class="tag">${br ? `经 ${br.athlete.name_ja}` : "暂无交手"}</span>
                </div>
              </div>`;
            })
            .join("")}
        </div>`;
      return;
    }

    const W = 1160, H = 640, cx = 580, cy = 316;

    // 2-RUNNER STAR GRAPH (handles BOTH direct H2H and auto-bridged non-H2H inside the same Star Canvas!)
    if (selectedPeers.length === 1) {
      const peer = athleteById.get(selectedPeers[0]);
      const directCmp = comparePair(focal.id, peer.id);

      // 2A: Direct H2H exists -> Dramatic Left-Right Star Duel + clickable chronological race chips
      if (directCmp.total > 0) {
        const lx = 260, rx = 900, yMid = 286;
        const k = `${focal.id}|${peer.id}`;
        const pill = edgePillText(focal, peer, directCmp);
        stageEl.innerHTML = `
          <div class="star-canvas" style="--focal-color:${focal.color}">
            <div class="star-watermark">
              <div class="star-wm-school">直接交手 · ${directCmp.total} 场</div>
              <div class="star-wm-name">${focal.name_ja} × ${peer.name_ja}</div>
            </div>
            <svg class="star-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
              <ellipse class="star-orbit" cx="580" cy="${yMid}" rx="390" ry="185" />
              <line class="star-edge-line direct ${state.selectedEdgeKey === k ? "selected" : ""}" x1="${lx}" y1="${yMid}" x2="${rx}" y2="${yMid}" data-edge-pair="${k}" />
            </svg>
            <div class="edge-pill ${state.selectedEdgeKey === k ? "selected" : ""}" style="left:50%;top:${(yMid / H) * 100}%;padding:8px 16px" data-edge-pair="${k}">
              <div class="edge-pill-main" style="font-size:14.5px">${pill.main}</div>
              <div class="edge-pill-sub">${pill.sub}</div>
            </div>
            <div class="star-node is-focal" style="left:${(lx / W) * 100}%;top:${(yMid / H) * 100}%" data-solo-athlete="${focal.id}">
              ${renderPedestal(focal, "focal", false)}
            </div>
            <div class="star-node is-focal" style="left:${(rx / W) * 100}%;top:${(yMid / H) * 100}%" data-solo-athlete="${peer.id}">
              ${renderPedestal(peer, "focal", false)}
            </div>
            <div class="direct-duel-strip">
              ${directCmp.matches
                .slice(0, 6)
                .map((m) => {
                  const aWin = m.diff < -0.001, bWin = m.diff > 0.001;
                  const winClr = aWin ? focal.color : bWin ? peer.color : "var(--text-secondary)";
                  const gap = aWin ? `${focal.name_ja.slice(0, 2)}快${fmtDiff(m.diff)}` : bWin ? `${peer.name_ja.slice(0, 2)}快${fmtDiff(m.diff)}` : "同秒";
                  return `
                    <div class="duel-race-chip" data-open-race="${m.unit.id}" data-pair-ctx="${focal.id}|${peer.id}" style="border-top:2.5px solid ${winClr}">
                      <div class="duel-race-chip-top">${m.unit.short}</div>
                      <div class="duel-race-chip-sub num">${m.aApp.time_str} vs ${m.bApp.time_str} · ${gap}</div>
                    </div>`;
                })
                .join("")}
            </div>
            ${renderRosterDockHtml()}
          </div>
        `;
        return;
      }

      // 2B: No direct H2H -> Visual 3-Column Multi-Bridge Star Graph
      {
        const bridges = findBestBridgeRunners(focal.id, peer.id, new Set(), 3);
        const lx = 190, rx = 970, mx = 580;
        const ys = bridges.length === 1 ? [310] : bridges.length === 2 ? [205, 425] : [138, 316, 494];

        const svgLines = [];
        const pills = [];
        const nodes = [
          { athlete: focal, x: lx, y: 316, mode: "focal", isBridge: false },
          { athlete: peer, x: rx, y: 316, mode: "focal", isBridge: false },
        ];

        bridges.forEach((br, idx) => {
          const my = ys[idx];
          nodes.push({ athlete: br.athlete, x: mx, y: my, mode: "layer1", isBridge: true });

          const k1 = `${focal.id}|${br.athlete.id}`;
          const k2 = `${br.athlete.id}|${peer.id}`;
          const p1 = edgePillText(focal, br.athlete, br.cmpA);
          const p2 = edgePillText(br.athlete, peer, br.cmpB);

          svgLines.push(`<path class="star-edge-line bridge-path ${state.selectedEdgeKey === k1 ? "selected" : ""}" d="M ${lx} 316 Q ${(lx + mx) / 2} ${my} ${mx} ${my}" data-edge-pair="${k1}" />`);
          svgLines.push(`<path class="star-edge-line bridge-path ${state.selectedEdgeKey === k2 ? "selected" : ""}" d="M ${mx} ${my} Q ${(mx + rx) / 2} ${my} ${rx} 316" data-edge-pair="${k2}" />`);

          pills.push({ key: k1, x: lx + (mx - lx) * 0.5, y: 316 + (my - 316) * 0.68, pill: p1 });
          pills.push({ key: k2, x: mx + (rx - mx) * 0.5, y: 316 + (my - 316) * 0.68, pill: p2 });
        });

        stageEl.innerHTML = `
          <div class="star-canvas" style="--focal-color:${focal.color}">
            <div class="star-watermark">
              <div class="star-wm-school">共同对手桥接</div>
              <div class="star-wm-name">${focal.name_ja} × ${peer.name_ja}</div>
            </div>
            <div class="layer-badge">
              <span class="tag">无直接交手 · 自动补入 ${bridges.length} 位中间人</span>
            </div>
            <svg class="star-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
              ${svgLines.join("")}
            </svg>
            ${pills
              .map(
                (e) => `<div class="edge-pill ${state.selectedEdgeKey === e.key ? "selected" : ""}" style="left:${(e.x / W) * 100}%;top:${(e.y / H) * 100}%" data-edge-pair="${e.key}">
                  <div class="edge-pill-main">${e.pill.main}</div>
                  <div class="edge-pill-sub">${e.pill.sub}</div>
                </div>`
              )
              .join("")}
            ${nodes
              .map(
                (n) => `<div class="star-node ${n.mode === "focal" ? "is-focal" : ""} ${n.isBridge ? "is-bridge" : ""}" style="left:${(n.x / W) * 100}%;top:${(n.y / H) * 100}%" data-star-focus="${n.athlete.id}" data-is-bridge="${n.isBridge ? "1" : "0"}">
                  ${renderPedestal(n.athlete, n.mode, n.isBridge)}
                </div>`
              )
              .join("")}
            ${renderRosterDockHtml()}
          </div>
        `;
        return;
      }
    }

    // GENERAL MULTI-LAYER GRAPH: Partition selectedPeers into Layer 1 (Direct) & Layer 2 (Indirect)
    const directIds = [];
    const indirectIds = [];
    for (const pid of selectedPeers) {
      if (comparePair(focal.id, pid).total > 0) directIds.push(pid);
      else indirectIds.push(pid);
    }

    // Build Layer 1 nodes (starting with directly connected selected peers)
    const layer1Map = new Map(); // id -> { id, isBridge, children: [layer2Id...] }
    for (const id of directIds) {
      layer1Map.set(id, { id, isBridge: false, children: [] });
    }

    const isolatedL2 = [];
    const poolSet = new Set(state.pool);

    for (const tid of indirectIds) {
      // 1) Can an ALREADY-SELECTED Layer 1 athlete bridge focal -> tid?
      let existingParent = null;
      let bestScore = -1;
      for (const dId of directIds) {
        const c2 = comparePair(dId, tid);
        if (c2.total > 0 && c2.total > bestScore) {
          bestScore = c2.total;
          existingParent = dId;
        }
      }
      if (existingParent) {
        layer1Map.get(existingParent).children.push(tid);
        continue;
      }

      // 2) Otherwise, check if an already auto-added bridge can ALSO cover tid
      let reusedBridge = null;
      for (const [bid, bNode] of layer1Map.entries()) {
        if (bNode.isBridge && comparePair(bid, tid).total > 0) {
          reusedBridge = bid;
          break;
        }
      }
      if (reusedBridge) {
        layer1Map.get(reusedBridge).children.push(tid);
        continue;
      }

      // 3) Auto-recruit the single best bridge athlete from the entire 200-runner DB!
      const cands = findBestBridgeRunners(focal.id, tid, poolSet, 1);
      if (cands.length > 0) {
        const bid = cands[0].athlete.id;
        if (!layer1Map.has(bid)) {
          layer1Map.set(bid, { id: bid, isBridge: true, children: [] });
        }
        layer1Map.get(bid).children.push(tid);
      } else {
        isolatedL2.push(tid);
      }
    }

    const layer1Nodes = [...layer1Map.values()];
    const hasLayer2 = indirectIds.length > 0;

    const nodes = [{ athlete: focal, x: cx, y: cy, mode: "focal", isBridge: false }];
    const svgLines = [];
    const pills = [];

    if (!hasLayer2) {
      // PURE 1-LAYER STAR GRAPH (Diagonal X for 4 peers, clean off-vertical ring for any count)
      const rx = layer1Nodes.length <= 4 ? 375 : 410;
      const ry = layer1Nodes.length <= 4 ? 196 : 212;
      const startAng = layer1Nodes.length === 4 ? -Math.PI / 4 : -Math.PI / 2 + (layer1Nodes.length % 2 === 0 ? Math.PI / layer1Nodes.length : 0);

      layer1Nodes.forEach((n, i) => {
        const ang = startAng + (i * 2 * Math.PI) / layer1Nodes.length;
        const x = cx + rx * Math.cos(ang);
        const y = cy + ry * Math.sin(ang);
        const ath = athleteById.get(n.id);
        nodes.push({ athlete: ath, x, y, mode: "outer", isBridge: false });

        const cmp = comparePair(focal.id, n.id);
        const k = `${focal.id}|${n.id}`;
        svgLines.push(`<line class="star-edge-line direct ${state.selectedEdgeKey === k ? "selected" : ""}" x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" data-edge-pair="${k}" />`);
        pills.push({ key: k, x: cx + (x - cx) * 0.58, y: cy + (y - cy) * 0.58, pill: edgePillText(focal, ath, cmp) });
      });

      stageEl.innerHTML = `
        <div class="star-canvas" style="--focal-color:${focal.color}">
          <div class="star-watermark">
            <div class="star-wm-school">${focal.school}大学</div>
            <div class="star-wm-name">${focal.name_ja}</div>
          </div>
          <svg class="star-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
            <ellipse class="star-orbit" cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" />
            <ellipse class="star-orbit-inner" cx="${cx}" cy="${cy}" rx="122" ry="74" />
            ${svgLines.join("")}
          </svg>
          ${pills
            .map(
              (e) => `<div class="edge-pill ${e.pill.muted ? "muted" : ""} ${state.selectedEdgeKey === e.key ? "selected" : ""}" style="left:${(e.x / W) * 100}%;top:${(e.y / H) * 100}%" data-edge-pair="${e.key}">
                <div class="edge-pill-main">${e.pill.main}</div>
                ${e.pill.sub ? `<div class="edge-pill-sub">${e.pill.sub}</div>` : ""}
              </div>`
            )
            .join("")}
          ${nodes
            .map(
              (n) => `<div class="star-node ${n.mode === "focal" ? "is-focal" : ""}" style="left:${(n.x / W) * 100}%;top:${(n.y / H) * 100}%" data-star-focus="${n.athlete.id}">
                ${renderPedestal(n.athlete, n.mode, false)}
              </div>`
            )
            .join("")}
          ${renderRosterDockHtml()}
        </div>
      `;
      return;
    }

    // MULTI-LAYER 2-RING LAYOUT:
    const bridgedL1 = layer1Nodes.filter((n) => n.children.length > 0);
    const pureL1 = layer1Nodes.filter((n) => n.children.length === 0);

    // SPECIAL BALANCED TREE LAYOUT: When ALL peers connect through 1 bridge (e.g., Maeda centered -> 1 bridge -> 3 targets)
    if (bridgedL1.length === 1 && pureL1.length === 0 && isolatedL2.length === 0 && bridgedL1[0].children.length >= 2) {
      const bNode = bridgedL1[0];
      const bAth = athleteById.get(bNode.id);
      const children = bNode.children;
      const lx = 175, mx = 525, rx = 975;
      const treeNodes = [
        { athlete: focal, x: lx, y: 306, mode: "focal", isBridge: false },
        { athlete: bAth, x: mx, y: 306, mode: "layer1", isBridge: bNode.isBridge },
      ];
      const k1 = `${focal.id}|${bAth.id}`;
      const cmp1 = comparePair(focal.id, bAth.id);
      svgLines.push(`<line class="star-edge-line ${bNode.isBridge ? "bridge-path" : "direct"} ${state.selectedEdgeKey === k1 ? "selected" : ""}" x1="${lx}" y1="306" x2="${mx}" y2="306" data-edge-pair="${k1}" />`);
      pills.push({ key: k1, x: (lx + mx) / 2, y: 266, pill: edgePillText(focal, bAth, cmp1) });

      const m = children.length;
      const yMin = m <= 2 ? 185 : 115;
      const yMax = m <= 2 ? 430 : 495;
      children.forEach((cid, i) => {
        const ty = m === 1 ? 306 : yMin + ((yMax - yMin) * i) / (m - 1);
        const cAth = athleteById.get(cid);
        treeNodes.push({ athlete: cAth, x: rx, y: ty, mode: "layer2", isBridge: false });
        const k2 = `${bAth.id}|${cid}`;
        const cmp2 = comparePair(bAth.id, cid);
        svgLines.push(`<path class="star-edge-line bridge-path ${state.selectedEdgeKey === k2 ? "selected" : ""}" d="M ${mx} 306 Q ${(mx + rx) / 2} ${ty} ${rx} ${ty}" data-edge-pair="${k2}" />`);
        pills.push({ key: k2, x: mx + (rx - mx) * 0.54, y: 306 + (ty - 306) * 0.72, pill: edgePillText(bAth, cAth, cmp2) });
      });

      stageEl.innerHTML = `
        <div class="star-canvas" style="--focal-color:${focal.color}">
          <div class="star-watermark">
            <div class="star-wm-school">${focal.school}大学</div>
            <div class="star-wm-name">${focal.name_ja}</div>
          </div>
          <div class="layer-badge">
            <span class="tag">第 1 层 · ${bNode.isBridge ? "自动中间人" : "直接交手"}</span>
            <span class="tag accent">第 2 层 · 间接连通</span>
          </div>
          <svg class="star-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${svgLines.join("")}</svg>
          ${pills
            .map(
              (e) => `<div class="edge-pill ${state.selectedEdgeKey === e.key ? "selected" : ""}" style="left:${(e.x / W) * 100}%;top:${(e.y / H) * 100}%" data-edge-pair="${e.key}">
                <div class="edge-pill-main">${e.pill.main}</div>
                ${e.pill.sub ? `<div class="edge-pill-sub">${e.pill.sub}</div>` : ""}
              </div>`
            )
            .join("")}
          ${treeNodes
            .map(
              (n) => `<div class="star-node ${n.mode === "focal" ? "is-focal" : ""} ${n.isBridge ? "is-bridge" : ""}" style="left:${(n.x / W) * 100}%;top:${(n.y / H) * 100}%" data-star-focus="${n.athlete.id}" data-is-bridge="${n.isBridge ? "1" : "0"}">
                ${renderPedestal(n.athlete, n.mode, n.isBridge)}
              </div>`
            )
            .join("")}
          ${renderRosterDockHtml()}
        </div>
      `;
      return;
    }

    // Standard 2-Ring Radial Layout (Mixed Direct + Indirect)
    const flankSlots = [0, Math.PI, -0.34, Math.PI - 0.34, 0.34, Math.PI + 0.34];
    const upperLowerSlots = [-2.28, 2.28, -0.92, 0.92, -1.57, 1.57];

    const rx1 = 278, ry1 = 166;
    const rx2 = 508, ry2 = 232;

    // Assign angles to bridged Layer 1 nodes + their Layer 2 children
    bridgedL1.forEach((n, idx) => {
      const ang = flankSlots[idx % flankSlots.length];
      const x1 = cx + rx1 * Math.cos(ang);
      const y1 = cy + ry1 * Math.sin(ang);
      const ath1 = athleteById.get(n.id);
      nodes.push({ athlete: ath1, x: x1, y: y1, mode: "layer1", isBridge: n.isBridge });

      const cmp1 = comparePair(focal.id, n.id);
      const k1 = `${focal.id}|${n.id}`;
      svgLines.push(`<line class="star-edge-line ${n.isBridge ? "bridge-path" : "direct"} ${state.selectedEdgeKey === k1 ? "selected" : ""}" x1="${cx}" y1="${cy}" x2="${x1}" y2="${y1}" data-edge-pair="${k1}" />`);
      pills.push({ key: k1, x: cx + (x1 - cx) * 0.56, y: cy + (y1 - cy) * 0.56 - (Math.abs(Math.sin(ang)) < 0.25 ? 56 : 0), pill: edgePillText(focal, ath1, cmp1) });

      const m = n.children.length;
      n.children.forEach((cid, ci) => {
        const spread = m === 1 ? 0 : (ci - (m - 1) / 2) * 0.52;
        const ang2 = ang + spread;
        const x2 = cx + rx2 * Math.cos(ang2);
        const y2 = cy + ry2 * Math.sin(ang2);
        const ath2 = athleteById.get(cid);
        nodes.push({ athlete: ath2, x: x2, y: y2, mode: "layer2", isBridge: false });

        const cmp2 = comparePair(n.id, cid);
        const k2 = `${n.id}|${cid}`;
        svgLines.push(`<line class="star-edge-line bridge-path ${state.selectedEdgeKey === k2 ? "selected" : ""}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" data-edge-pair="${k2}" />`);
        pills.push({ key: k2, x: x1 + (x2 - x1) * 0.50, y: y1 + (y2 - y1) * 0.50 - (Math.abs(Math.sin(ang2)) < 0.25 ? 68 : 0), pill: edgePillText(ath1, ath2, cmp2) });
      });
    });

    const pureSlots =
      bridgedL1.length === 1
        ? [-2.35, 2.35, -1.05, 1.05, Math.PI]
        : upperLowerSlots;

    pureL1.forEach((n, idx) => {
      const ang = pureSlots[idx % pureSlots.length];
      const x = cx + 360 * Math.cos(ang);
      const y = cy + 206 * Math.sin(ang);
      const ath = athleteById.get(n.id);
      nodes.push({ athlete: ath, x, y, mode: "outer", isBridge: false });

      const cmp = comparePair(focal.id, n.id);
      const k = `${focal.id}|${n.id}`;
      svgLines.push(`<line class="star-edge-line direct ${state.selectedEdgeKey === k ? "selected" : ""}" x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" data-edge-pair="${k}" />`);
      pills.push({ key: k, x: cx + (x - cx) * 0.56, y: cy + (y - cy) * 0.56, pill: edgePillText(focal, ath, cmp) });
    });

    // Any completely isolated Layer 2 runner (no 2-hop bridge in DB under current filter)
    isolatedL2.forEach((tid, idx) => {
      const ang = Math.PI + (idx + 1) * 0.45;
      const x = cx + rx2 * Math.cos(ang);
      const y = cy + ry2 * Math.sin(ang);
      const ath = athleteById.get(tid);
      nodes.push({ athlete: ath, x, y, mode: "layer2", isBridge: false });
      const k = `${focal.id}|${tid}`;
      svgLines.push(`<line class="star-edge-line empty" x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" data-edge-pair="${k}" />`);
      pills.push({ key: k, x: cx + (x - cx) * 0.62, y: cy + (y - cy) * 0.62, pill: { muted: true, main: "暂无连通", sub: "" } });
    });

    const autoBridgeCount = layer1Nodes.filter((n) => n.isBridge).length;

    stageEl.innerHTML = `
      <div class="star-canvas" style="--focal-color:${focal.color}">
        <div class="star-watermark">
          <div class="star-wm-school">${focal.school}大学</div>
          <div class="star-wm-name">${focal.name_ja}</div>
        </div>
        <div class="layer-badge">
          <span class="tag">内圈 · 直接交手${autoBridgeCount ? ` + ${autoBridgeCount}位中间人` : ""}</span>
          <span class="tag accent">外圈 · 间接连通</span>
        </div>
        <svg class="star-svg" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
          <ellipse class="star-orbit" cx="${cx}" cy="${cy}" rx="${rx2}" ry="${ry2}" />
          <ellipse class="star-orbit-inner" cx="${cx}" cy="${cy}" rx="${rx1}" ry="${ry1}" />
          ${svgLines.join("")}
        </svg>
        ${pills
          .map(
            (e) => `<div class="edge-pill ${e.pill.muted ? "muted" : ""} ${state.selectedEdgeKey === e.key ? "selected" : ""}" style="left:${(e.x / W) * 100}%;top:${(e.y / H) * 100}%" data-edge-pair="${e.key}">
              <div class="edge-pill-main">${e.pill.main}</div>
              ${e.pill.sub ? `<div class="edge-pill-sub">${e.pill.sub}</div>` : ""}
            </div>`
          )
          .join("")}
        ${nodes
          .map(
            (n) => `<div class="star-node ${n.mode === "focal" ? "is-focal" : ""} ${n.isBridge ? "is-bridge" : ""}" style="left:${(n.x / W) * 100}%;top:${(n.y / H) * 100}%" data-star-focus="${n.athlete.id}" data-is-bridge="${n.isBridge ? "1" : "0"}">
              ${renderPedestal(n.athlete, n.mode, n.isBridge)}
            </div>`
          )
          .join("")}
        ${renderRosterDockHtml()}
      </div>
    `;
  }

  // 4) BY-RACE VIEW (赛事)
  function raceMatchesType(u) {
    if (state.raceType === "all") return true;
    if (state.raceType === "ekiden") return u.nature === "三大驿传" || u.nature === "高中驿传";
    if (state.raceType === "meet") return u.nature === "对抗赛" || u.nature === "记录会" || u.nature === "全国锦标赛";
    if (state.raceType === "road") return u.category === "road_half";
    if (state.raceType === "ic") return u.nature === "校际赛" || u.nature === "选考会";
    return true;
  }

  function renderRacesCardsHtml() {
    const q = (state.raceQuery || "").trim().toLowerCase();
    const poolSet = new Set(state.pool);

    if (state.raceScope === "pool") {
      const byUnit = new Map();
      const byEv = new Map();
      for (const id of state.pool) {
        for (const { app, unit } of filteredApps(id)) {
          if (!byUnit.has(unit.id)) byUnit.set(unit.id, { unit, entries: [] });
          byUnit.get(unit.id).entries.push({ athlete: athleteById.get(id), app });
          if (!byEv.has(unit.event)) byEv.set(unit.event, []);
          byEv.get(unit.event).push({ athlete: athleteById.get(id), app, unit });
        }
      }
      const cards = [...byUnit.values()]
        .filter((x) => x.entries.length >= 2 && raceMatchesType(x.unit) && (!q || x.unit.name.toLowerCase().includes(q) || x.unit.short.toLowerCase().includes(q)))
        .sort((a, b) => b.unit.date.localeCompare(a.unit.date));
      return (
        cards
          .map(({ unit, entries }) => {
            entries.sort((a, b) => a.app.time_sec - b.app.time_sec);
            const seen = new Set(entries.map((e) => e.athlete.id));
            const others = (byEv.get(unit.event) || []).filter((x) => !seen.has(x.athlete.id) && x.unit.leg !== unit.leg);
            const t0 = entries[0].app.time_sec;
            return `
              <div class="race-card" data-open-race="${unit.id}">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
                  <div style="display:flex;align-items:center;gap:8px;font-weight:800;font-size:14.5px;flex-wrap:wrap">
                    <span>${unit.name}</span>
                    <span class="tag">${entries.length}/${state.pool.length}人</span>
                  </div>
                  <span class="num" style="font-size:12px;color:var(--text-muted);flex-shrink:0">${unit.date}</span>
                </div>
                <div class="race-runners-row">
                  ${entries
                    .map((e, i) => `
                      <div class="race-chip ${i === 0 ? "first" : ""}" style="--ring-color:${e.athlete.color}">
                        <span class="school-dot" style="background:${e.athlete.color}"></span>
                        <span>${e.athlete.name_ja}</span>
                        <span class="num">${e.app.time_str}</span>
                        ${i > 0 ? `<span style="font-size:11px;color:var(--text-muted)">+${fmtDiff(e.app.time_sec - t0)}</span>` : ""}
                      </div>`)
                    .join("")}
                </div>
                ${others.length ? `<div style="margin-top:8px;font-size:11.5px;color:var(--text-muted)">同届其他区间：${others.map((o) => `${o.athlete.name_ja} ${o.unit.leg_label} ${o.app.time_str}`).join(" · ")}</div>` : ""}
              </div>`;
          })
          .join("") || `<div class="card" style="text-align:center;color:var(--text-secondary)">当前选手池暂无同场交手，可切至「全部赛事」浏览全部 ${DATA.units.length} 场赛事</div>`
      );
    }

    const list = DATA.units.filter((u) => unitOk(u) && raceMatchesType(u) && (!q || u.name.toLowerCase().includes(q) || u.short.toLowerCase().includes(q) || (u.nature || "").toLowerCase().includes(q)));
    const shown = list.slice(0, 80);
    return (
      shown
        .map((u) => {
          const apps = appsByUnit.get(u.id) || [];
          const poolHits = apps.filter((x) => poolSet.has(x.athlete_id));
          const top3 = apps.slice(0, 3);
          const preview = [...poolHits, ...top3.filter((x) => !poolSet.has(x.athlete_id))].slice(0, 4);
          return `
            <div class="race-card" data-open-race="${u.id}">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
                <div style="display:flex;align-items:center;gap:8px;font-weight:800;font-size:14.5px;flex-wrap:wrap">
                  <span>${u.name}</span>
                  <span class="tag">${u.nature}</span>
                  <span style="font-size:11.5px;font-weight:600;color:var(--text-muted)">${apps.length}人</span>
                </div>
                <span class="num" style="font-size:12px;color:var(--text-muted);flex-shrink:0">${u.date}</span>
              </div>
              <div class="race-runners-row">
                ${preview
                  .map((app, i) => {
                    const ath = athleteById.get(app.athlete_id);
                    const inPool = poolSet.has(ath.id);
                    return `
                      <div class="race-chip ${inPool || i === 0 ? "first" : ""}" style="--ring-color:${ath.color}">
                        <span class="school-dot" style="background:${ath.color}"></span>
                        <span>${ath.name_ja}</span>
                        <span style="font-size:11px;color:var(--text-muted)">${ath.school_short}</span>
                        <span class="num">${app.time_str}</span>
                      </div>`;
                  })
                  .join("")}
              </div>
            </div>`;
        })
        .join("") +
      (list.length > shown.length ? `<div style="text-align:center;font-size:12px;color:var(--text-muted);padding:8px 0">共 ${list.length} 场，已展示最新 ${shown.length} 场 · 输入关键词可精准定位</div>` : "") ||
      `<div class="card" style="text-align:center;color:var(--text-secondary)">无匹配赛事</div>`
    );
  }

  function renderRaces() {
    const totalFiltered = DATA.units.filter((u) => unitOk(u)).length;
    const types = [
      ["all", "全部"],
      ["ekiden", "驿传"],
      ["meet", "对抗/记录会"],
      ["road", "半马/公路"],
      ["ic", "校际/选考"],
    ];
    stageEl.innerHTML = `
      <div class="races-list">
        <div class="races-toolbar">
          <div class="segmented">
            <button type="button" data-race-scope="all" class="${state.raceScope === "all" ? "active" : ""}">全部赛事 (${totalFiltered})</button>
            <button type="button" data-race-scope="pool" class="${state.raceScope === "pool" ? "active" : ""}">当前同场</button>
          </div>
          <div class="races-type-chips">
            ${types.map(([k, lbl]) => `<button type="button" class="chip ${state.raceType === k ? "active" : ""}" data-race-type="${k}">${lbl}</button>`).join("")}
          </div>
          <input type="text" id="raceSearchInput" class="race-search-input" placeholder="筛赛事：MARCH / 八王子 / 日体大…" value="${state.raceQuery.replace(/"/g, "&quot;")}" autocomplete="off" />
        </div>
        <div id="racesGrid" class="races-grid">${renderRacesCardsHtml()}</div>
      </div>
    `;
    const rInput = document.getElementById("raceSearchInput");
    if (rInput) {
      rInput.addEventListener("input", (e) => {
        state.raceQuery = e.target.value;
        const grid = document.getElementById("racesGrid");
        if (grid) grid.innerHTML = renderRacesCardsHtml();
      });
    }
  }

  // DRAWER
  function renderDrawer() {
    if (!state.drawer) {
      drawerEl.classList.remove("open");
      drawerEl.setAttribute("aria-hidden", "true");
      return;
    }
    drawerEl.classList.add("open");
    drawerEl.setAttribute("aria-hidden", "false");

    if (state.drawer.type === "pair") {
      const a = athleteById.get(state.drawer.aId);
      const b = athleteById.get(state.drawer.bId);
      const cmp = comparePair(a.id, b.id);

      drawerInnerEl.innerHTML = `
        <div class="drawer-head">
          <div>
            <div style="font-size:16px;font-weight:800">${a.name_ja} × ${b.name_ja}</div>
            <div style="font-size:12px;color:var(--text-secondary);margin-top:2px">
              ${cmp.total ? [cmp.ekF + cmp.ekS ? `驿传 ${cmp.ekF}:${cmp.ekS}` : "", cmp.indW + cmp.indL ? `个人 ${cmp.indW}:${cmp.indL}` : ""].filter(Boolean).join(" · ") : "暂无直接交手"}
            </div>
          </div>
          <button type="button" class="close-btn" id="closeDrawerBtn">×</button>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button type="button" class="add-btn" data-enter-duel="${a.id}|${b.id}">只看两人</button>
          <button type="button" class="add-btn" data-solo-athlete="${a.id}">${a.name_ja}档案</button>
          <button type="button" class="add-btn" data-solo-athlete="${b.id}">${b.name_ja}档案</button>
        </div>
        ${cmp.matches
          .map((m) => {
            const aWin = m.diff < -0.001, bWin = m.diff > 0.001;
            return `
              <div class="drawer-item">
                <div style="display:flex;justify-content:space-between;font-size:13px">
                  <strong>${m.unit.name}</strong>
                  <span class="num" style="color:var(--text-muted);font-size:11.5px">${m.unit.date}</span>
                </div>
                <div style="display:flex;justify-content:space-between;font-size:13px">
                  <span>${a.name_ja} <strong class="num" style="${aWin ? `color:${a.color}` : ""}">${m.aApp.time_str}</strong></span>
                  <span>${b.name_ja} <strong class="num" style="${bWin ? `color:${b.color}` : ""}">${m.bApp.time_str}</strong></span>
                </div>
                <div style="display:flex;justify-content:space-between;font-size:11.5px;color:var(--text-secondary)">
                  <span>${aWin ? `${a.name_ja.slice(0, 2)}快 ${fmtDiff(m.diff)}` : bWin ? `${b.name_ja.slice(0, 2)}快 ${fmtDiff(m.diff)}` : "同秒"}</span>
                  <div style="display:flex;gap:10px">
                    <button type="button" class="link-btn" data-open-race="${m.unit.id}" data-pair-ctx="${a.id}|${b.id}">详情</button>
                    ${m.unit.source_url ? `<a href="${m.unit.source_url}" target="_blank" rel="noopener">原表 ↗</a>` : ""}
                  </div>
                </div>
              </div>`;
          })
          .join("")}
        ${cmp.diffLegNotes
          .map((n) => `<div class="drawer-item" style="font-size:12px"><strong>同届不同区 · ${n.event}</strong><span>${a.name_ja} ${n.aUnit.leg_label} ${n.aApp.time_str} · ${b.name_ja} ${n.bUnit.leg_label} ${n.bApp.time_str}</span></div>`)
          .join("")}
      `;
      return;
    }

    if (state.drawer.type === "race") {
      const u = unitById.get(state.drawer.unitId);
      const list = appsByUnit.get(u.id) || [];
      const poolSet = new Set(state.pool);
      const pair = state.drawer.pair || (state.pool.length === 2 ? [state.pool[0], state.pool[1]] : null);
      let extra = "";

      if (pair) {
        const [aId, bId] = pair;
        const a = athleteById.get(aId), b = athleteById.get(bId);
        const aApp = list.find((x) => x.athlete_id === aId);
        const bApp = list.find((x) => x.athlete_id === bId);
        if (aApp && bApp && aApp.splits && bApp.splits) {
          const spLabels = ["5km", "10km", "15km", "20km", "终点"];
          const getSp = (arr, i) => (typeof arr[i] === "string" ? arr[i] : arr[i]?.time || "");
          extra += `
            <div class="drawer-item">
              <strong style="font-size:12.5px">5km 分段</strong>
              <table class="split-table">
                <thead><tr><th>点位</th><th>${a.name_ja.slice(0, 2)}</th><th>${b.name_ja.slice(0, 2)}</th><th>差</th></tr></thead>
                <tbody>
                  ${spLabels
                    .map((lbl, i) => {
                      const tA = getSp(aApp.splits, i);
                      const tB = getSp(bApp.splits, i);
                      if (!tA || !tB) return "";
                      const p = (t) => { const v = t.split(":").map(Number); return v.length === 3 ? v[0] * 3600 + v[1] * 60 + v[2] : v[0] * 60 + v[1]; };
                      const d = p(tA) - p(tB);
                      return `<tr><td>${lbl}</td><td class="num">${tA}</td><td class="num">${tB}</td><td>${d === 0 ? "同秒" : d < 0 ? `${a.name_ja.slice(0, 2)}-${Math.abs(d)}s` : `${b.name_ja.slice(0, 2)}-${Math.abs(d)}s`}</td></tr>`;
                    })
                    .join("")}
                </tbody>
              </table>
            </div>`;
        }
        const rel = DATA.relay_pairs[`${u.id}__${aId}__${bId}`] || DATA.relay_pairs[`${u.id}__${bId}__${aId}`];
        if (rel) {
          extra += `
            <div class="drawer-item">
              <strong style="font-size:12.5px">接棒与净用时</strong>
              <div class="baton-row"><span style="width:54px">接棒差</span><div class="baton-track"><div class="baton-fill" style="width:${(rel.start_gap_sec / rel.end_gap_sec) * 100}%;opacity:.45"></div></div><span class="num">${rel.start_gap_sec}s</span></div>
              <div class="baton-row"><span style="width:54px">个人净快</span><div class="baton-track"><div class="baton-fill" style="width:${(rel.net_diff_sec / rel.end_gap_sec) * 100}%"></div></div><span class="num">+${rel.net_diff_sec}s</span></div>
              <div class="baton-row"><span style="width:54px">交棒差</span><div class="baton-track"><div class="baton-fill" style="width:100%"></div></div><strong class="num">${rel.end_gap_sec}s</strong></div>
            </div>`;
        }
      }

      drawerInnerEl.innerHTML = `
        <div class="drawer-head">
          <div>
            <div style="font-size:15.5px;font-weight:800">${u.name}</div>
            <div style="font-size:12px;color:var(--text-secondary);margin-top:2px">${u.date} · ${u.distance_km}km · ${u.field_size}人</div>
          </div>
          <button type="button" class="close-btn" id="closeDrawerBtn">×</button>
        </div>
        ${u.source_url ? `<a href="${u.source_url}" target="_blank" rel="noopener" style="font-size:12.5px;font-weight:600">官方成绩原表 ↗</a>` : ""}
        ${extra}
        <div style="display:flex;flex-direction:column;gap:4px">
          ${list
            .slice(0, 24)
            .map((x) => {
              const ath = athleteById.get(x.athlete_id);
              const inP = poolSet.has(ath.id);
              return `
                <div style="display:flex;justify-content:space-between;align-items:center;padding:6px 8px;border-radius:8px;font-size:12.5px;${inP ? "background:var(--accent-soft);font-weight:700" : ""}">
                  <span style="display:flex;align-items:center;gap:7px"><span class="num" style="width:24px;color:var(--text-muted)">${x.rank || x.sample_rank}</span><span class="school-dot" style="background:${ath.color}"></span>${ath.name_ja}</span>
                  <span style="display:flex;align-items:center;gap:8px"><span class="num">${x.time_str}</span>${!inP && state.pool.length < 8 ? `<button type="button" class="add-btn" style="padding:2px 7px;font-size:11px" data-promote-athlete="${ath.id}">+</button>` : ""}</span>
                </div>`;
            })
            .join("")}
        </div>
      `;
    }
  }

  function render() {
    if (!state.pool.includes(state.focalId)) state.focalId = state.pool[0];
    if (state.pool.length === 1 && state.activeView !== "profile") {
      state.activeView = "profile";
    }
    renderTopbar();
    if (state.activeView === "profile") {
      renderProfile(state.focalId);
    } else if (state.activeView === "races") {
      renderRaces();
    } else {
      renderStarGraph();
    }
    renderDrawer();
  }

  function applyQuickSet(qid) {
    const p = QUICK_SETS.find((x) => x.id === qid);
    if (!p) return;
    state.pool = [...p.ids];
    state.focalId = p.focal;
    state.activeView = "star";
    state.category = "all";
    state.window = "all";
    state.drawer = null;
    state.selectedEdgeKey = null;
    render();
  }

  function addToPool(id, makeFocal = false) {
    if (state.activeView === "profile") {
      if (!state.pool.includes(id)) {
        if (state.pool.length < 8) state.pool.push(id);
      }
      state.focalId = id;
      state.drawer = null;
      render();
      return;
    }
    if (!state.pool.includes(id)) {
      if (state.pool.length >= 8) return;
      state.pool.push(id);
      if (state.pool.length === 1 || makeFocal) state.focalId = id;
    } else if (makeFocal) {
      state.focalId = id;
    }
    state.activeView = state.pool.length >= 2 ? "star" : "profile";
    render();
  }

  // Search (across all 2,068 athletes: Simplified Chinese, Traditional, Japanese, School, Foreign aliases)
  const searchInput = document.getElementById("searchInput");
  searchInput.placeholder = `+ 搜 ${DATA.athletes.length} 位选手或学校…`;
  const searchDropdown = document.getElementById("searchDropdown");

  function renderSearchDropdown(rawQuery) {
    const q = (rawQuery || "").trim().toLowerCase().replace(/\s+/g, "");
    if (!q) {
      // Show quick combos + featured studio-cutout athletes immediately on focus!
      const featured = DATA.athletes.filter((a) => a.portrait).slice(0, 12);
      searchDropdown.innerHTML = `
        <div style="padding:6px 10px 4px;font-size:10.5px;font-weight:700;color:var(--text-muted)">快捷组合</div>
        ${QUICK_SETS.map((qs) => `<div class="search-item" data-quick-set="${qs.id}"><span style="font-size:12.5px;font-weight:600">${qs.label}</span><span class="tag">切换</span></div>`).join("")}
        <div style="padding:8px 10px 4px;font-size:10.5px;font-weight:700;color:var(--text-muted);border-top:1px solid var(--border);margin-top:4px">热门抠像选手（共 ${DATA.athletes.filter((a) => a.portrait).length} 位抠像 · ${DATA.athletes.length} 人可搜）</div>
        ${featured
          .map((a) => {
            const cnt = appsByAthlete.get(a.id)?.length || 0;
            return `<div class="search-item" data-search-pick="${a.id}"><span style="display:flex;align-items:center;gap:8px">${renderMiniThumb(a)}<strong>${a.name_ja}</strong><span style="font-size:11px;color:var(--text-muted)">${a.school_short} · ${cnt}场</span></span><span class="tag">${state.pool.includes(a.id) ? "已在" : "+ 加入"}</span></div>`;
          })
          .join("")}
      `;
      searchDropdown.hidden = false;
      return;
    }

    const hits = DATA.athletes
      .filter((a) => {
        const hay = `${a.name_ja}|${a.name_zh}|${a.school}|${a.school_zh}|${a.school_short}|${a.alias || ""}`.toLowerCase();
        return hay.includes(q);
      })
      .sort((x, y) => {
        const xExact = x.name_ja.toLowerCase().startsWith(q) || x.name_zh.toLowerCase().startsWith(q) ? 1 : 0;
        const yExact = y.name_ja.toLowerCase().startsWith(q) || y.name_zh.toLowerCase().startsWith(q) ? 1 : 0;
        if (xExact !== yExact) return yExact - xExact;
        const px = portraitUrl(x, true) ? 1 : 0;
        const py = portraitUrl(y, true) ? 1 : 0;
        if (px !== py) return py - px;
        return (appsByAthlete.get(y.id)?.length || 0) - (appsByAthlete.get(x.id)?.length || 0);
      })
      .slice(0, 14);

    searchDropdown.innerHTML = hits.length
      ? hits
          .map((a) => {
            const cnt = appsByAthlete.get(a.id)?.length || 0;
            return `<div class="search-item" data-search-pick="${a.id}"><span style="display:flex;align-items:center;gap:8px;white-space:nowrap;overflow:hidden">${portraitUrl(a, true) ? renderMiniThumb(a) : `<span class="school-dot" style="background:${a.color}"></span>`}<strong>${a.name_ja}</strong><span style="font-size:11px;color:var(--text-muted)">${a.school_short} · ${cnt}场</span></span><span class="tag" style="flex-shrink:0">${state.pool.includes(a.id) ? "已在" : "+ 加入"}</span></div>`;
          })
          .join("")
      : `<div style="padding:10px;font-size:12px;color:var(--text-muted)">无匹配选手</div>`;
    searchDropdown.hidden = false;
  }

  searchInput.addEventListener("input", (e) => renderSearchDropdown(e.target.value));
  searchInput.addEventListener("focus", (e) => renderSearchDropdown(e.target.value));

  // Unified Click Router
  document.addEventListener("click", (e) => {
    if (!e.target.closest("#searchWrap")) searchDropdown.hidden = true;
    if (!e.target.closest("#filterAnchor") && state.filterOpen) {
      state.filterOpen = false;
      document.getElementById("filterPopover").hidden = true;
    }

    const pick = e.target.closest("[data-search-pick]");
    if (pick) { addToPool(pick.dataset.searchPick, false); searchInput.value = ""; searchDropdown.hidden = true; return; }

    if (e.target.closest("#dockAddBtn")) {
      searchInput.focus();
      searchInput.select();
      return;
    }

    if (e.target.closest("#filterToggleBtn")) {
      state.filterOpen = !state.filterOpen;
      document.getElementById("filterPopover").hidden = !state.filterOpen;
      return;
    }

    const qset = e.target.closest("[data-quick-set]");
    if (qset) { applyQuickSet(qset.dataset.quickSet); searchInput.value = ""; searchDropdown.hidden = true; return; }

    const viewBtn = e.target.closest("[data-view]");
    if (viewBtn) {
      const v = viewBtn.dataset.view;
      if ((v === "star" || v === "races") && state.pool.length < 2) {
        // If only 1 athlete in pool, auto-add top rival so star/races has a matchup
        const topRival = filteredApps(state.focalId)
          .flatMap(({ unit }) => appsByUnit.get(unit.id) || [])
          .find((x) => x.athlete_id !== state.focalId);
        if (topRival) state.pool.push(topRival.athlete_id);
      }
      state.activeView = v;
      state.drawer = null;
      state.selectedEdgeKey = null;
      render();
      return;
    }

    const rem = e.target.closest("[data-remove-pill]");
    if (rem) {
      e.stopPropagation();
      if (state.pool.length <= 1) return;
      const id = rem.dataset.removePill;
      state.pool = state.pool.filter((x) => x !== id);
      if (state.focalId === id) state.focalId = state.pool[0];
      state.drawer = null;
      state.selectedEdgeKey = null;
      state.activePresetId = null;
      render();
      return;
    }

    const focusPill = e.target.closest("[data-focus-pill]");
    if (focusPill) {
      const id = focusPill.dataset.focusPill;
      state.focalId = id;
      state.selectedEdgeKey = null;
      render();
      return;
    }

    const cat = e.target.closest("#categoryFilter button");
    if (cat) { state.category = cat.dataset.cat; state.drawer = null; state.selectedEdgeKey = null; render(); return; }

    const win = e.target.closest("#windowFilter button");
    if (win) { state.window = win.dataset.win; render(); return; }

    const mode = e.target.closest("[data-mode]");
    if (mode) { state.multiMode = mode.dataset.mode; state.drawer = null; state.selectedEdgeKey = null; render(); return; }

    const tmode = e.target.closest("[data-two-mode]");
    if (tmode) { state.twoMode = tmode.dataset.twoMode; state.drawer = null; state.selectedEdgeKey = null; render(); return; }

    const fr = e.target.closest("#frameToggle button");
    if (fr) { state.frame = fr.dataset.frame; render(); return; }

    if (e.target.closest("#themeToggle")) { state.theme = state.theme === "dark" ? "light" : "dark"; render(); return; }
    if (e.target.closest("#brandHome")) { applyQuickSet("star-main"); return; }

    // Clicking ANY node in Star Graph:
    // - If auto-bridge -> promote into user's pool AND make focal center!
    // - If Layer 1 or Layer 2 selected node -> make focal center and dynamically rebuild multi-layer graph!
    const sf = e.target.closest("[data-star-focus]");
    if (sf) {
      const id = sf.dataset.starFocus;
      const isBridge = sf.dataset.isBridge === "1";
      if (isBridge) {
        addToPool(id, true);
      } else if (id !== state.focalId) {
        state.focalId = id;
        state.selectedEdgeKey = null;
        if (state.drawer && state.drawer.type === "pair") state.drawer = null;
        render();
      }
      return;
    }

    const ep = e.target.closest("[data-edge-pair]");
    if (ep) {
      const key = ep.dataset.edgePair;
      const [aId, bId] = key.split("|");
      state.selectedEdgeKey = key;
      state.drawer = { type: "pair", aId, bId };
      render();
      return;
    }

    const dr = e.target.closest("[data-duel-race]");
    if (dr) { state.drawer = { type: "race", unitId: dr.dataset.duelRace, pair: [state.pool[0], state.pool[1]] }; render(); return; }

    const or = e.target.closest("[data-open-race]");
    if (or) { state.drawer = { type: "race", unitId: or.dataset.openRace, pair: or.dataset.pairCtx ? or.dataset.pairCtx.split("|") : null }; render(); return; }

    const od = e.target.closest("[data-open-duel]");
    if (od) {
      const a = state.focalId, b = od.dataset.openDuel;
      state.pool = [a, b];
      state.focalId = a;
      state.activeView = "star";
      state.drawer = null;
      render();
      return;
    }

    const ed = e.target.closest("[data-enter-duel]");
    if (ed) {
      const [a, b] = ed.dataset.enterDuel.split("|");
      state.pool = [a, b];
      state.focalId = a;
      state.activeView = "star";
      state.drawer = null;
      state.selectedEdgeKey = null;
      render();
      return;
    }

    const solo = e.target.closest("[data-solo-athlete]");
    if (solo) { state.focalId = solo.dataset.soloAthlete; if (!state.pool.includes(state.focalId)) state.pool.push(state.focalId); state.activeView = "profile"; state.drawer = null; render(); return; }

    const prom = e.target.closest("[data-promote-athlete]");
    if (prom) { addToPool(prom.dataset.promoteAthlete, false); return; }

    const rScope = e.target.closest("[data-race-scope]");
    if (rScope) { state.raceScope = rScope.dataset.raceScope; renderRaces(); return; }

    const rType = e.target.closest("[data-race-type]");
    if (rType) { state.raceType = rType.dataset.raceType; renderRaces(); return; }

    if (e.target.closest("#closeDrawerBtn")) { state.drawer = null; state.selectedEdgeKey = null; render(); }
  });

  // Double-click any portrait to test a custom cutout
  const uploadInput = document.getElementById("portraitUploadInput");
  document.addEventListener("dblclick", (e) => {
    const t = e.target.closest("[data-portrait-athlete]");
    if (!t) return;
    e.stopPropagation();
    state.uploadingAthleteId = t.dataset.portraitAthlete;
    uploadInput.value = "";
    uploadInput.click();
  });
  uploadInput.addEventListener("change", (e) => {
    const f = e.target.files && e.target.files[0];
    if (!f || !state.uploadingAthleteId) return;
    const r = new FileReader();
    r.onload = () => {
      customPortraits[state.uploadingAthleteId] = r.result;
      try { localStorage.setItem(LS_KEY, JSON.stringify(customPortraits)); } catch (_) {}
      render();
    };
    r.readAsDataURL(f);
  });

  render();
})();
