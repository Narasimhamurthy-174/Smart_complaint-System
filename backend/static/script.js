const API_URL = `${window.location.origin}/api`;

function escapeHtml(str) {
  if (str == null || str === "") return "";
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function sel(selected, value) {
  return selected === value ? " selected" : "";
}

async function parseApiResponse(res) {
  const rawText = await res.text();
  let data = {};
  try {
    data = rawText ? JSON.parse(rawText) : {};
  } catch (_) {
    data = { message: rawText || "Server returned non-JSON response." };
  }
  return data;
}

async function checkConnection() {
  const statusEl = document.getElementById("connectionStatus");
  try {
    const res = await fetch(`${API_URL}/health`);
    const data = await parseApiResponse(res);
    if (res.ok) {
      if (statusEl) statusEl.textContent = "Backend connected successfully.";
      alert(data.status === "ok" ? "Backend connected." : "Backend responded.");
    } else {
      const msg = data.message || `Backend returned status ${res.status}`;
      if (statusEl) statusEl.textContent = msg;
      alert(msg);
    }
  } catch (error) {
    const msg =
      "Cannot reach backend. Start Flask on " + window.location.origin;
    if (statusEl) statusEl.textContent = msg;
    alert(msg);
    console.error("Connection check error:", error);
  }
}

function saveUser(user) {
  localStorage.setItem("user", JSON.stringify(user));
}

function getUser() {
  try {
    const raw = localStorage.getItem("user");
    if (!raw) return null;
    return JSON.parse(raw);
  } catch (_) {
    return null;
  }
}

async function logout() {
  try {
    await fetch(`${API_URL}/logout`, {
      method: "POST",
      credentials: "same-origin",
    });
  } catch (_) {
    // Ignore network error during logout cleanup
  }
  localStorage.removeItem("user");
  window.location.href = "/";
}

function toggleAdminCodeField() {
  const role = document.getElementById("regRole")?.value;
  const group = document.getElementById("adminCodeGroup");
  if (group) {
    group.style.display = role === "admin" ? "block" : "none";
  }
}

async function register() {
  const name = document.getElementById("regName")?.value.trim();
  const email = document.getElementById("regEmail")?.value.trim();
  const password = document.getElementById("regPassword")?.value;
  const role = document.getElementById("regRole")?.value;
  const admin_code = document.getElementById("regAdminCode")?.value.trim() || "";
  const consent = Boolean(document.getElementById("regConsent")?.checked);

  if (!name || !email || !password) {
    alert("Please fill all registration fields.");
    return;
  }
  if (!consent) {
    alert("Please accept the privacy consent checkbox to register.");
    return;
  }
  if (role === "admin" && !admin_code) {
    alert("Please enter the admin invite code.");
    return;
  }

  try {
    const res = await fetch(`${API_URL}/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify({ name, email, password, role, admin_code, consent }),
    });
    const data = await parseApiResponse(res);
    alert(data.message || "Registration response received.");
    if (res.ok) window.location.href = "/";
  } catch (error) {
    alert("Unable to connect to backend.");
    console.error("Register error:", error);
  }
}

function showLoginMessage(text, type) {
  const el = document.getElementById("loginMessage");
  if (!el) return;
  el.textContent = text || "";
  el.className = "login-message" + (type ? ` login-message-${type}` : "");
}

async function login() {
  const email = document.getElementById("loginEmail")?.value.trim();
  const password = document.getElementById("loginPassword")?.value;
  const btn = document.getElementById("loginBtn");

  if (!email || !password) {
    showLoginMessage("Please enter email and password.", "error");
    return;
  }

  showLoginMessage("");
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Signing in…";
  }

  try {
    const res = await fetch(`${API_URL}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const data = await parseApiResponse(res);

    if (res.ok && data.user) {
      saveUser(data.user);
      const target =
        data.user.role === "admin" ? "/admin.html" : "/dashboard.html";
      window.location.replace(target);
      return;
    }

    showLoginMessage(data.message || "Invalid email or password.", "error");
  } catch (error) {
    showLoginMessage("Unable to connect to backend. Start Flask server first.", "error");
    console.error("Login error:", error);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = "Sign in securely";
    }
  }
}

let staffCache = [];

async function loadCategories(selectId, includeAllOption) {
  const el = document.getElementById(selectId);
  if (!el) return;
  try {
    const res = await fetch(`${API_URL}/categories`);
    const cats = await res.json();
    el.innerHTML = includeAllOption
      ? '<option value="">All categories</option>'
      : '<option value="">Select category</option>';
    cats.forEach((c) => {
      if (includeAllOption) {
        el.innerHTML += `<option value="${escapeHtml(c.category_name)}">${escapeHtml(c.category_name)}</option>`;
      } else {
        el.innerHTML += `<option value="${c.id}">${escapeHtml(c.category_name)} (${escapeHtml(c.department)})</option>`;
      }
    });
  } catch (e) {
    el.innerHTML = '<option value="">Could not load categories</option>';
    console.error(e);
  }
}

async function loadStaffCache() {
  try {
    const res = await fetch(`${API_URL}/staff`);
    staffCache = await res.json();
  } catch (e) {
    staffCache = [];
    console.error(e);
  }
}

function staffOptionsHtml(selectedId) {
  let html = '<option value="">Assign staff…</option>';
  staffCache.forEach((s) => {
    const sel = selectedId === s.id ? " selected" : "";
    html += `<option value="${s.id}"${sel}>${escapeHtml(s.name)} — ${escapeHtml(s.designation)}</option>`;
  });
  return html;
}

async function submitComplaint() {
  const user = getUser();
  if (!user) return alert("Please login first.");

  const title = document.getElementById("title")?.value.trim();
  const category_id = document.getElementById("category")?.value;
  const description = document.getElementById("description")?.value.trim();
  const priority = document.getElementById("priority")?.value || "Medium";
  const fileEl = document.getElementById("complaintFile");

  if (!title || !category_id || !description) {
    alert("Please fill title, category, and description.");
    return;
  }

  const fd = new FormData();
  fd.append("student_id", String(user.id));
  fd.append("category_id", category_id);
  fd.append("title", title);
  fd.append("description", description);
  fd.append("priority", priority);
  if (fileEl && fileEl.files && fileEl.files[0]) {
    fd.append("file", fileEl.files[0]);
  }

  try {
    const res = await fetch(`${API_URL}/complaints`, {
      method: "POST",
      body: fd,
    });
    const data = await parseApiResponse(res);
    alert(data.message || "Done");
    if (res.ok) {
      document.getElementById("title").value = "";
      document.getElementById("category").value = "";
      document.getElementById("description").value = "";
      if (fileEl) fileEl.value = "";
      loadStudentComplaints();
      loadCampusComplaints();
    }
  } catch (e) {
    alert("Network error while submitting.");
    console.error(e);
  }
}

function attachmentLink(path, label) {
  if (!path) return "";
  const url = `${window.location.origin}/uploads/${encodeURIComponent(path)}`;
  const text = escapeHtml(label || path);
  return `<p class="attach-row"><a href="${url}" target="_blank" rel="noopener">📎 ${text}</a></p>`;
}

function priorityBadge(p) {
  const cls =
    p === "Urgent"
      ? "prio prio-urgent"
      : p === "High"
        ? "prio prio-high"
        : p === "Low"
          ? "prio prio-low"
          : "prio prio-medium";
  return `<span class="${cls}">${escapeHtml(p || "Medium")}</span>`;
}

async function fetchJson(url, options) {
  const res = await fetch(url, { credentials: "same-origin", ...options });
  const data = await parseApiResponse(res);
  if (res.status === 401) {
    localStorage.removeItem("user");
    window.location.href = "/";
    throw new Error("Session expired. Please sign in again.");
  }
  if (!res.ok) {
    throw new Error(data.message || `Request failed (${res.status})`);
  }
  return data;
}

async function loadStudentComplaints() {
  const user = getUser();
  if (!user) return (window.location.href = "/");

  let complaints;
  try {
    complaints = await fetchJson(`${API_URL}/complaints/student/${user.id}`);
  } catch (e) {
    console.error(e);
    const list = document.getElementById("complaintList");
    if (list) {
      list.innerHTML = `<p class="empty-hint">Could not load complaints. Restart Flask server and refresh (Ctrl+F5).</p>`;
    }
    return;
  }

  const list = document.getElementById("complaintList");
  if (!list) return;
  list.innerHTML = "";

  if (!complaints.length) {
    list.innerHTML = `<p class="empty-hint">No complaints yet. Submit one on the left, or support an open issue below.</p>`;
    return;
  }

  complaints.forEach((c) => {
    const att = attachmentLink(c.attachment_path, c.attachment_original);
    const canFeedback =
      (c.status === "Resolved" || c.status === "Closed") && !c.feedback_rating;
    const feedbackBlock = canFeedback
      ? `<div class="feedback-box">
           <label for="rating-${c.id}">Rate resolution (1–5)</label>
           <select id="rating-${c.id}">
             <option value="5">5 — Excellent</option>
             <option value="4">4 — Good</option>
             <option value="3">3 — OK</option>
             <option value="2">2 — Poor</option>
             <option value="1">1 — Very poor</option>
           </select>
           <input type="text" id="fbcomment-${c.id}" placeholder="Optional comments">
           <button type="button" class="btn-secondary" onclick="submitFeedback(${c.id})">Submit feedback</button>
         </div>`
      : c.feedback_rating
        ? `<p class="support-line">⭐ Your rating: <strong>${c.feedback_rating}/5</strong></p>`
        : "";
    list.innerHTML += `
      <div class="card">
        <h3>${escapeHtml(c.title)}</h3>
        <p><b>Category:</b> ${escapeHtml(c.category)} · ${escapeHtml(c.department || "")} ${priorityBadge(c.priority)}</p>
        <p>${escapeHtml(c.description)}</p>
        ${att}
        <p class="support-line">👍 Support: <strong>${c.support_count ?? 0}</strong></p>
        <p class="status">Status: ${escapeHtml(c.status)}</p>
        ${feedbackBlock}
        <small>${escapeHtml(c.created_at)}</small>
      </div>
    `;
  });
}

async function submitFeedback(complaintId) {
  const user = getUser();
  if (!user) return alert("Please login.");
  const rating = document.getElementById(`rating-${complaintId}`)?.value;
  const comments = document.getElementById(`fbcomment-${complaintId}`)?.value || "";
  const res = await fetch(`${API_URL}/complaints/${complaintId}/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ student_id: user.id, rating: Number(rating), comments }),
  });
  const data = await parseApiResponse(res);
  alert(data.message || "Done");
  if (res.ok) loadStudentComplaints();
}

async function loadCampusComplaints() {
  const user = getUser();
  const el = document.getElementById("campusComplaintList");
  if (!el || !user) return;

  const res = await fetch(
    `${API_URL}/complaints/browse?student_id=${encodeURIComponent(user.id)}`
  );
  const items = await res.json();
  el.innerHTML = "";

  if (!items.length) {
    el.innerHTML = `<p class="empty-hint">No open issues from other students right now.</p>`;
    return;
  }

  items.forEach((c) => {
    const supported = c.user_has_supported;
    const btnLabel = supported ? "Supported ✓" : "Same issue — support";
    const btnDisabled = supported ? "disabled" : "";
    el.innerHTML += `
      <div class="card card-compact">
        <h3>${escapeHtml(c.title)} ${priorityBadge(c.priority)}</h3>
        <p><b>${escapeHtml(c.category)}</b> · ${escapeHtml(c.status)}</p>
        <p>${escapeHtml(c.description_preview)}</p>
        <p class="support-line">👍 <strong>${c.support_count ?? 0}</strong> students support this</p>
        <button type="button" class="btn-support" ${btnDisabled} onclick="supportComplaint(${c.id}, this)">${btnLabel}</button>
      </div>
    `;
  });
}

async function supportComplaint(id, btn) {
  const user = getUser();
  if (!user) return alert("Please login.");
  try {
    const res = await fetch(`${API_URL}/complaints/${id}/support`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: user.id }),
    });
    const data = await parseApiResponse(res);
    alert(data.message || "OK");
    if (res.ok) {
      if (btn) {
        btn.disabled = true;
        btn.textContent = "Supported ✓";
      }
      loadCampusComplaints();
      loadStudentComplaints();
    }
  } catch (e) {
    alert("Network error.");
    console.error(e);
  }
}

function adminFilterQuery() {
  const p = new URLSearchParams();
  const cat = document.getElementById("filterCategory")?.value || "";
  const name = document.getElementById("filterStudent")?.value.trim();
  const st = document.getElementById("filterStatus")?.value;
  const pr = document.getElementById("filterPriority")?.value;
  if (cat) p.set("category", cat);
  if (name) p.set("student_name", name);
  if (st) p.set("status", st);
  if (pr) p.set("priority", pr);
  const qs = p.toString();
  return qs ? `?${qs}` : "";
}

function clearAdminFilters() {
  const cat = document.getElementById("filterCategory");
  if (cat) cat.value = "";
  const name = document.getElementById("filterStudent");
  if (name) name.value = "";
  const st = document.getElementById("filterStatus");
  const pr = document.getElementById("filterPriority");
  if (st) st.value = "";
  if (pr) pr.value = "";
  loadAllComplaints();
}

async function loadAllComplaints() {
  const user = getUser();
  if (!user || user.role !== "admin") return (window.location.href = "/");

  const qs = adminFilterQuery();
  let complaints;
  try {
    complaints = await fetchJson(`${API_URL}/complaints${qs}`);
  } catch (e) {
    console.error(e);
    const list = document.getElementById("allComplaintList");
    if (list) {
      list.innerHTML = `<p class="empty-hint">Could not load complaints. Restart Flask and refresh (Ctrl+F5).</p>`;
    }
    return;
  }

  const list = document.getElementById("allComplaintList");
  if (!list) return;
  list.innerHTML = "";

  if (!complaints.length) {
    list.innerHTML = `<p class="empty-hint">No complaints match these filters.</p>`;
    return;
  }

  complaints.forEach((c) => {
    const att = attachmentLink(c.attachment_path, c.attachment_original);
    const assigned = c.assigned_staff
      ? `<p class="support-line">👤 Assigned: <strong>${escapeHtml(c.assigned_staff)}</strong></p>`
      : "";
    const rating = c.feedback_rating
      ? `<p class="support-line">⭐ Student rating: <strong>${c.feedback_rating}/5</strong></p>`
      : "";
    list.innerHTML += `
      <div class="card">
        <h3>${escapeHtml(c.title)} <span class="byline">— ${escapeHtml(c.student_name)}</span></h3>
        <p><b>Category:</b> ${escapeHtml(c.category)} · ${escapeHtml(c.department || "")} ${priorityBadge(c.priority)}</p>
        <p>${escapeHtml(c.description)}</p>
        ${att}
        <p class="support-line">👍 Support count: <strong>${c.support_count ?? 0}</strong></p>
        ${assigned}${rating}
        <p class="status">Status: ${escapeHtml(c.status)}</p>
        <div class="admin-actions">
          <select id="status-${c.id}" class="admin-status-select">
            <option${sel(c.status, "Submitted")}>Submitted</option>
            <option${sel(c.status, "In Progress")}>In Progress</option>
            <option${sel(c.status, "Resolved")}>Resolved</option>
            <option${sel(c.status, "Closed")}>Closed</option>
          </select>
          <button type="button" class="btn-update-status" onclick="updateStatus(${c.id})">Update status</button>
        </div>
        <div class="admin-actions">
          <select id="staff-${c.id}" class="admin-status-select">${staffOptionsHtml()}</select>
          <button type="button" class="btn-update-status" onclick="assignStaff(${c.id})">Assign staff</button>
          <button type="button" class="btn-secondary btn-inline" onclick="viewHistory(${c.id})">View history</button>
        </div>
        <small>${escapeHtml(c.created_at)}</small>
      </div>
    `;
  });
}

async function assignStaff(complaintId) {
  const user = getUser();
  const staffId = document.getElementById(`staff-${complaintId}`)?.value;
  if (!staffId) return alert("Select a staff member.");
  const res = await fetch(`${API_URL}/complaints/${complaintId}/assign`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ staff_id: Number(staffId), assigned_by: user.id }),
  });
  const data = await parseApiResponse(res);
  alert(data.message || "Assigned");
  if (res.ok) loadAllComplaints();
}

async function viewHistory(complaintId) {
  const res = await fetch(`${API_URL}/complaints/${complaintId}/history`);
  const rows = await res.json();
  if (!rows.length) {
    alert("No status changes recorded yet.");
    return;
  }
  const lines = rows
    .map(
      (h) =>
        `${h.changed_at}: ${h.old_status} → ${h.new_status} (by ${h.changed_by})`
    )
    .join("\n");
  alert("Status history:\n\n" + lines);
}

async function updateStatus(complaintId) {
  const user = getUser();
  const selEl = document.getElementById(`status-${complaintId}`);
  const status = selEl?.value;
  if (!status) return;

  const res = await fetch(`${API_URL}/complaints/${complaintId}/status`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status, changed_by: user.id }),
  });
  const data = await parseApiResponse(res);
  alert(data.message || "Updated");
  if (res.ok) {
    loadAllComplaints();
    if (typeof loadAdminCharts === "function") loadAdminCharts();
  }
}

let chartStatusInstance = null;
let chartCategoryInstance = null;

async function loadAdminCharts() {
  if (typeof Chart === "undefined") return;

  const ovRes = await fetch(`${API_URL}/analytics/overview`);
  const ov = await ovRes.json();
  const totalEl = document.getElementById("statTotal");
  const resEl = document.getElementById("statResolved");
  const pendEl = document.getElementById("statPending");
  if (totalEl) totalEl.textContent = ov.total ?? "—";
  if (resEl) resEl.textContent = ov.resolved ?? "—";
  if (pendEl) pendEl.textContent = ov.pending ?? "—";

  const byStatus = ov.by_status || {};
  const labelsS = Object.keys(byStatus);
  const dataS = labelsS.map((k) => byStatus[k]);

  const catRes = await fetch(`${API_URL}/analytics/by-category`);
  const cat = await catRes.json();

  const ctx1 = document.getElementById("chartStatus");
  const ctx2 = document.getElementById("chartCategory");
  if (!ctx1 || !ctx2) return;

  const commonOpts = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { labels: { color: "#cbd5e1" } },
    },
  };

  if (chartStatusInstance) chartStatusInstance.destroy();
  chartStatusInstance = new Chart(ctx1, {
    type: "doughnut",
    data: {
      labels: labelsS.length ? labelsS : ["No data"],
      datasets: [
        {
          data: labelsS.length ? dataS : [1],
          backgroundColor: ["#06b6d4", "#8b5cf6", "#f59e0b", "#10b981"],
          borderWidth: 0,
        },
      ],
    },
    options: {
      ...commonOpts,
      plugins: {
        ...commonOpts.plugins,
        title: {
          display: true,
          text: "Complaints by status",
          color: "#e2e8f0",
          font: { size: 14 },
        },
      },
    },
  });

  if (chartCategoryInstance) chartCategoryInstance.destroy();
  const clabels = (cat.labels && cat.labels.length) ? cat.labels : ["—"];
  const cvals = (cat.values && cat.values.length) ? cat.values : [0];
  chartCategoryInstance = new Chart(ctx2, {
    type: "bar",
    data: {
      labels: clabels,
      datasets: [
        {
          label: "Count",
          data: cvals,
          backgroundColor: "rgba(6, 182, 212, 0.65)",
          borderRadius: 6,
        },
      ],
    },
    options: {
      ...commonOpts,
      scales: {
        x: {
          ticks: { color: "#94a3b8", maxRotation: 45, minRotation: 0 },
          grid: { color: "rgba(148,163,184,0.1)" },
        },
        y: {
          beginAtZero: true,
          ticks: { color: "#94a3b8", stepSize: 1 },
          grid: { color: "rgba(148,163,184,0.1)" },
        },
      },
      plugins: {
        ...commonOpts.plugins,
        title: {
          display: true,
          text: "Complaints by category",
          color: "#e2e8f0",
          font: { size: 14 },
        },
      },
    },
  });
}

async function initAdminPage() {
  await loadCategories("filterCategory", true);
  await loadStaffCache();
  loadAdminCharts();
  loadAllComplaints();
}

async function initStudentPage() {
  await loadCategories("category", false);
  loadStudentComplaints();
  loadCampusComplaints();
}
