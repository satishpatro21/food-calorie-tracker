// script.js — wires the UI to the Flask API. No framework, no build step.

const $ = (id) => document.getElementById(id);
const RING_CIRCUMFERENCE = 540; // 2*pi*86, matches the SVG radius

let userId = null;
let goalKcal = 0;
let currentMode = "serving";
let lastResult = null;

/* ---------- onboarding ---------- */
$("saveProfile").addEventListener("click", async () => {
  const body = {
    name: $("name").value,
    weight_kg: $("weight_kg").value,
    height_cm: $("height_cm").value,
    age: $("age").value,
    sex: $("sex").value,
    activity: $("activity").value,
    goal: $("goal").value,
  };
  const res = await fetch("/api/user", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }).then((r) => r.json());

  userId = res.user_id;
  goalKcal = res.goal_kcal;
  $("onboarding").hidden = true;
  $("app").hidden = false;
  refreshDashboard();
});

/* ---------- portion mode toggle ---------- */
$("modeToggle").querySelectorAll("button").forEach((btn) => {
  btn.addEventListener("click", () => {
    currentMode = btn.dataset.mode;
    $("modeToggle").querySelectorAll("button").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
  });
});

/* ---------- image select + preview ---------- */
$("fileInput").addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const url = URL.createObjectURL(file);
  const img = $("preview");
  img.src = url;
  img.hidden = false;
  $("dropText").hidden = true;
  $("analyzeBtn").disabled = false;
});

/* ---------- analyze ---------- */
$("analyzeBtn").addEventListener("click", async () => {
  const file = $("fileInput").files[0];
  if (!file) return;
  $("analyzeBtn").textContent = "Analysing…";
  $("analyzeBtn").disabled = true;

  const fd = new FormData();
  fd.append("image", file);
  fd.append("mode", currentMode);

  try {
    const res = await fetch("/api/analyze", { method: "POST", body: fd }).then((r) => r.json());
    if (res.error) throw new Error(res.error);
    lastResult = res;
    renderResults(res);
    $("modelBadge").textContent = "model: " + res.model;
  } catch (err) {
    alert("Couldn't analyse that image: " + err.message);
  } finally {
    $("analyzeBtn").textContent = "Analyse meal";
    $("analyzeBtn").disabled = false;
  }
});

function renderResults(res) {
  const list = $("resultList");
  list.innerHTML = "";
  res.items.forEach((it) => {
    const li = document.createElement("li");
    const conf = it.confidence != null ? ` · ${Math.round(it.confidence * 100)}%` : "";
    const scale = it.portion_scale !== 1 ? ` · ${it.portion_scale}×` : "";
    li.innerHTML =
      `<span><span class="food">${it.label}</span>` +
      `<span class="meta">${it.serving}${scale}${conf}</span></span>` +
      `<span class="kcal">${it.kcal} kcal</span>`;
    list.appendChild(li);
  });

  $("resultKcal").textContent = `${res.totals.kcal} kcal`;
  const um = $("unmatched");
  if (res.unmatched.length) {
    um.hidden = false;
    um.textContent = `Not in the nutrition table: ${res.unmatched.join(", ")}. Add them to nutrition_data.json.`;
  } else {
    um.hidden = true;
  }
  $("results").hidden = res.items.length === 0 && res.unmatched.length === 0;
  if (res.items.length === 0) {
    list.innerHTML = `<li><span class="meta">No known foods detected. Try another photo or train a custom model.</span></li>`;
    $("results").hidden = false;
  }
}

/* ---------- log to today ---------- */
$("logBtn").addEventListener("click", async () => {
  if (!lastResult || !lastResult.items.length) return;
  await fetch("/api/log", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_id: userId, items: lastResult.items }),
  });
  $("results").hidden = true;
  $("preview").hidden = true;
  $("dropText").hidden = false;
  $("fileInput").value = "";
  $("analyzeBtn").disabled = true;
  lastResult = null;
  refreshDashboard();
});

/* ---------- dashboard ---------- */
async function refreshDashboard() {
  const d = await fetch(`/api/dashboard?user_id=${userId}`).then((r) => r.json());
  goalKcal = d.goal_kcal;

  const eaten = d.totals.kcal;
  $("eatenKcal").textContent = Math.round(eaten);
  $("goalKcal").textContent = `/ ${goalKcal} kcal`;
  $("mProtein").textContent = `${Math.round(d.totals.protein)}g`;
  $("mCarbs").textContent = `${Math.round(d.totals.carbs)}g`;
  $("mFat").textContent = `${Math.round(d.totals.fat)}g`;

  // ring fill
  const pct = Math.min(eaten / goalKcal, 1);
  const fill = $("ringFill");
  fill.style.strokeDashoffset = RING_CIRCUMFERENCE * (1 - pct);
  fill.classList.toggle("over", eaten > goalKcal);

  // tips
  const tips = $("tips");
  tips.innerHTML = "";
  d.recommendation.tips.forEach((t) => {
    const div = document.createElement("div");
    div.className = "tip" + (d.recommendation.status === "over" ? " over" : "");
    div.textContent = t;
    tips.appendChild(div);
  });

  // weekly bars
  const maxK = Math.max(goalKcal, ...d.weekly.map((w) => w.kcal), 1);
  const week = $("week");
  week.innerHTML = "";
  d.weekly.forEach((w, i) => {
    const isToday = i === d.weekly.length - 1;
    const bar = document.createElement("div");
    bar.className = "bar" + (isToday ? " today" : "");
    const h = Math.round((w.kcal / maxK) * 100);
    const day = new Date(w.date).toLocaleDateString(undefined, { weekday: "short" })[0];
    bar.innerHTML = `<i style="height:${h}%"></i><span>${day}</span>`;
    bar.title = `${w.date}: ${w.kcal} kcal`;
    week.appendChild(bar);
  });

  // meals
  const meals = $("meals");
  if (!d.meals.length) {
    meals.innerHTML = `<li class="empty">Nothing logged yet.</li>`;
  } else {
    meals.innerHTML = "";
    d.meals.forEach((m) => {
      const t = new Date(m.logged_at).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
      const li = document.createElement("li");
      li.innerHTML = `<span class="food">${m.food} <span class="meta">${t}</span></span><span class="kcal">${Math.round(m.kcal)} kcal</span>`;
      meals.appendChild(li);
    });
  }
}
