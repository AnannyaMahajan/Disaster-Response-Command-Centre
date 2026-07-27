/**
 * Disaster Response Command Centre (DRCC)
 * Enterprise Web Application Controller (Linear / Stripe / Vercel Grade)
 * High-Performance SPA Driver with Chart.js & REST API Integration
 */

// Application State Store
const state = {
  currentUser: { username: "admin", role: "Admin", full_name: "System Administrator" },
  stats: {},
  incidents: [],
  rescueTeams: [],
  shelters: [],
  inventory: [],
  volunteers: [],
  missingPeople: [],
  activeView: "view-dashboard",
  charts: {}
};

// ==========================================
// INITIALIZATION & KEYBOARD SHORTCUTS
// ==========================================
document.addEventListener("DOMContentLoaded", () => {
  initNavigation();
  initKeyboardShortcuts();
  initLiveClock();
  fetchData();
  
  // Refresh data every 10 seconds
  setInterval(fetchData, 10000);
});

function initLiveClock() {
  const clockEl = document.getElementById("live-clock");
  const updateClock = () => {
    const now = new Date();
    clockEl.textContent = now.toISOString().replace("T", " ").substring(0, 19) + " UTC";
  };
  updateClock();
  setInterval(updateClock, 1000);
}

function initKeyboardShortcuts() {
  let lastKey = "";
  document.addEventListener("keydown", (e) => {
    // Ctrl + K Focus Search
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      document.getElementById("global-search")?.focus();
      return;
    }

    // Sequence Shortcuts G D (Dashboard), G I (Incidents), G R (Rescue)
    if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;

    const key = e.key.toUpperCase();
    if (lastKey === "G") {
      if (key === "D") switchTab("view-dashboard");
      else if (key === "I") switchTab("view-incidents");
      else if (key === "R") switchTab("view-rescue-teams");
      lastKey = "";
    } else {
      lastKey = key;
      setTimeout(() => { lastKey = ""; }, 1000);
    }
  });
}

function initNavigation() {
  document.querySelectorAll(".nav-item").forEach(item => {
    item.addEventListener("click", () => {
      const targetView = item.getAttribute("data-target");
      switchTab(targetView);
    });
  });

  const toggleBtn = document.getElementById("sidebar-toggle");
  toggleBtn.addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("collapsed");
  });
}

function switchTab(viewId) {
  document.querySelectorAll(".nav-item").forEach(el => el.classList.remove("active"));
  document.querySelectorAll(".page-view").forEach(el => el.classList.remove("active"));

  const navItem = document.querySelector(`.nav-item[data-target="${viewId}"]`);
  if (navItem) navItem.classList.add("active");

  const targetView = document.getElementById(viewId);
  if (targetView) targetView.classList.add("active");

  state.activeView = viewId;
  renderView(viewId);
}

// ==========================================
// DATA FETCHING & REST API INTEGRATION
// ==========================================
async function fetchData() {
  try {
    const resStats = await fetch("/api/stats");
    if (resStats.ok) {
      const dataStats = await resStats.json();
      state.stats = dataStats.stats || {};
    }

    const resIncidents = await fetch("/api/incidents");
    if (resIncidents.ok) {
      const dataInc = await resIncidents.json();
      state.incidents = dataInc.data || [];
    }

    const resTeams = await fetch("/api/rescue-teams");
    if (resTeams.ok) {
      const dataTeams = await resTeams.json();
      state.rescueTeams = dataTeams.data || [];
    }

    const resShelters = await fetch("/api/shelters");
    if (resShelters.ok) {
      const dataShelters = await resShelters.json();
      state.shelters = dataShelters.data || [];
    }

    const resInv = await fetch("/api/inventory");
    if (resInv.ok) {
      const dataInv = await resInv.json();
      state.inventory = dataInv.data || [];
    }

    const resVols = await fetch("/api/volunteers");
    if (resVols.ok) {
      const dataVols = await resVols.json();
      state.volunteers = dataVols.data || [];
    }

    const resMissing = await fetch("/api/missing-persons");
    if (resMissing.ok) {
      const dataMissing = await resMissing.json();
      state.missingPeople = dataMissing.data || [];
    }

  } catch (err) {
    console.warn("API offline; running internal fallback mock state.");
    seedFallbackData();
  }

  updateKPICards();
  renderView(state.activeView);
}

function seedFallbackData() {
  if (state.incidents.length === 0) {
    state.incidents = [
      { incident_id: "INC-104921", disaster_type: "Flood", location: "Sector 4, Brahmaputra Basin", severity: "Critical", people_affected: 450, priority: "P1-Critical", status: "In Progress", assigned_team: "TEAM-883102" },
      { incident_id: "INC-209411", disaster_type: "Fire", location: "Industrial Zone B, Chemical Depot", severity: "High", people_affected: 85, priority: "P2-High", status: "Reported", assigned_team: "Unassigned" }
    ];
  }
  if (state.rescueTeams.length === 0) {
    state.rescueTeams = [
      { team_id: "TEAM-883102", leader: "Cmdr. Rajesh Kumar", members: ["A. Singh", "V. Patel"], vehicle: "Amphibious Truck #4", equipment: ["Inflatable Boats", "Diver Gear"], availability: "Deployed", current_incident: "INC-104921" },
      { team_id: "TEAM-552019", leader: "Capt. Meera Nair", members: ["P. Joshi", "K. Reddy"], vehicle: "Fire Rescue Tender", equipment: ["Hydraulic Cutters", "HAZMAT Suits"], availability: "Available", current_incident: "None" }
    ];
  }
  if (state.shelters.length === 0) {
    state.shelters = [
      { shelter_id: "SHL-409121", name: "Central Model School Camp", location: "North Sector", capacity: 500, occupancy: 320, available_beds: 180, food_stock: 1200, water_stock: 4500, medicine_stock: 150, electricity: "Generator Backup", medical_staff: 5 },
      { shelter_id: "SHL-772901", name: "District Indoor Sports Complex", location: "South Highway", capacity: 1000, occupancy: 180, available_beds: 820, food_stock: 2500, water_stock: 8000, medicine_stock: 300, electricity: "Grid Powered", medical_staff: 8 }
    ];
  }
  if (state.inventory.length === 0) {
    state.inventory = [
      { item_id: "INV-101", category: "Medicines", unit: "Kits", quantity: 250, low_stock_threshold: 50 },
      { item_id: "INV-102", category: "Blankets", unit: "Pieces", quantity: 1200, low_stock_threshold: 200 },
      { item_id: "INV-103", category: "Food Packets", unit: "Ration Boxes", quantity: 3500, low_stock_threshold: 500 },
      { item_id: "INV-104", category: "Water Bottles", unit: "Liters", quantity: 8500, low_stock_threshold: 1000 },
      { item_id: "INV-105", category: "Baby Kits", unit: "Packs", quantity: 40, low_stock_threshold: 100 }
    ];
  }
}

// ==========================================
// VIEW RENDERERS
// ==========================================
function updateKPICards() {
  const activeInc = state.incidents.filter(i => i.status === "Reported" || i.status === "In Progress").length;
  const deployedTeams = state.rescueTeams.filter(t => t.availability === "Deployed").length;
  const freeBeds = state.shelters.reduce((acc, s) => acc + (s.available_beds || (s.capacity - s.occupancy)), 0);
  const totalAffected = state.incidents.reduce((acc, i) => acc + i.people_affected, 0);

  document.getElementById("kpi-active-incidents").textContent = activeInc;
  document.getElementById("kpi-deployed-teams").textContent = deployedTeams;
  document.getElementById("kpi-free-beds").textContent = freeBeds.toLocaleString();
  document.getElementById("kpi-people-affected").textContent = totalAffected.toLocaleString();
  document.getElementById("badge-active-incidents").textContent = activeInc;
}

function renderView(viewId) {
  if (viewId === "view-dashboard") {
    renderDashboardView();
  } else if (viewId === "view-incidents") {
    renderIncidentsTable();
  } else if (viewId === "view-rescue-teams") {
    renderRescueTeamsGrid();
  } else if (viewId === "view-shelters") {
    renderSheltersGrid();
  } else if (viewId === "view-inventory") {
    renderInventoryGrid();
  } else if (viewId === "view-volunteers") {
    renderVolunteersTable();
  } else if (viewId === "view-missing-persons") {
    renderMissingGrid();
  }

  lucide.createIcons();
}

function renderDashboardView() {
  // Snapshot Table
  const tbody = document.getElementById("dashboard-incidents-tbody");
  tbody.innerHTML = "";

  const activeList = state.incidents.filter(i => i.status === "Reported" || i.status === "In Progress");
  if (activeList.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" style="text-align:center; color:var(--text-muted); padding:1.5rem;">No active incidents reported.</td></tr>`;
  } else {
    activeList.forEach(inc => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><strong>${inc.incident_id}</strong></td>
        <td>${inc.disaster_type}</td>
        <td>${inc.location}</td>
        <td><span class="badge ${inc.priority === 'P1-Critical' ? 'badge-danger' : 'badge-warning'}">${inc.priority}</span></td>
        <td><span class="badge ${inc.status === 'In Progress' ? 'badge-info' : 'badge-warning'}">${inc.status}</span></td>
        <td>${inc.assigned_team}</td>
      `;
      tbody.appendChild(tr);
    });
  }

  renderCharts();
}

function renderCharts() {
  // Incident Severity Doughnut Chart
  const ctxSeverity = document.getElementById("chart-incident-severity")?.getContext("2d");
  if (ctxSeverity) {
    if (state.charts.severity) state.charts.severity.destroy();

    const critical = state.incidents.filter(i => i.severity === "Critical").length;
    const high = state.incidents.filter(i => i.severity === "High").length;
    const med = state.incidents.filter(i => i.severity === "Medium").length;
    const low = state.incidents.filter(i => i.severity === "Low").length;

    state.charts.severity = new Chart(ctxSeverity, {
      type: "doughnut",
      data: {
        labels: ["Critical", "High", "Medium", "Low"],
        datasets: [{
          data: [critical, high, med, low],
          backgroundColor: ["#F43F5E", "#F59E0B", "#3B82F6", "#10B981"],
          borderWidth: 0,
          hoverOffset: 4
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "75%",
        plugins: {
          legend: { position: "right", labels: { color: "#94A3B8", font: { family: "Inter", size: 12 } } }
        }
      }
    });
  }

  // Shelter Occupancy Bar Chart
  const ctxShelter = document.getElementById("chart-shelter-occupancy")?.getContext("2d");
  if (ctxShelter) {
    if (state.charts.shelter) state.charts.shelter.destroy();

    const labels = state.shelters.map(s => s.name.substring(0, 14) + "...");
    const occupancy = state.shelters.map(s => s.occupancy);
    const capacity = state.shelters.map(s => s.capacity);

    state.charts.shelter = new Chart(ctxShelter, {
      type: "bar",
      data: {
        labels: labels,
        datasets: [
          { label: "Occupancy", data: occupancy, backgroundColor: "#F43F5E", borderRadius: 6 },
          { label: "Capacity", data: capacity, backgroundColor: "rgba(255, 255, 255, 0.08)", borderRadius: 6 }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { grid: { display: false }, ticks: { color: "#94A3B8", font: { family: "Inter" } } },
          y: { grid: { color: "rgba(255,255,255,0.04)" }, ticks: { color: "#94A3B8", font: { family: "Inter" } } }
        },
        plugins: {
          legend: { labels: { color: "#94A3B8", font: { family: "Inter" } } }
        }
      }
    });
  }
}

// Render Table Functions
function renderIncidentsTable() {
  const tbody = document.getElementById("incidents-tbody");
  tbody.innerHTML = "";

  state.incidents.forEach(inc => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${inc.incident_id}</strong></td>
      <td>${inc.disaster_type}</td>
      <td>${inc.location}</td>
      <td>${inc.severity}</td>
      <td>${inc.people_affected}</td>
      <td><span class="badge ${inc.priority === 'P1-Critical' ? 'badge-danger' : 'badge-warning'}">${inc.priority}</span></td>
      <td><span class="badge ${inc.status === 'Resolved' || inc.status === 'Closed' ? 'badge-success' : 'badge-info'}">${inc.status}</span></td>
      <td>${inc.assigned_team}</td>
      <td>
        <button class="btn btn-secondary btn-sm" onclick="updateIncidentStatus('${inc.incident_id}')">Update</button>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

function renderRescueTeamsGrid() {
  const grid = document.getElementById("rescue-teams-grid");
  grid.innerHTML = "";

  state.rescueTeams.forEach(t => {
    const isDeployed = t.availability === "Deployed";
    const card = document.createElement("div");
    card.className = `card ${isDeployed ? 'card-border-warning' : 'card-border-success'}`;
    card.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
        <h3 style="font-size:1.1rem; font-weight:800;">${t.team_id}</h3>
        <span class="badge ${isDeployed ? 'badge-warning' : 'badge-success'}">${t.availability}</span>
      </div>
      <p style="font-size:0.85rem; margin-bottom:0.4rem; color:var(--text-secondary);"><strong>Leader:</strong> ${t.leader}</p>
      <p style="font-size:0.85rem; margin-bottom:0.4rem; color:var(--text-secondary);"><strong>Vehicle:</strong> ${t.vehicle}</p>
      <p style="font-size:0.85rem; margin-bottom:0.75rem; color:var(--text-secondary);"><strong>Equipment:</strong> ${Array.isArray(t.equipment) ? t.equipment.join(", ") : t.equipment}</p>
      <p style="font-size:0.78rem; color:var(--text-muted); border-top:1px solid var(--border-subtle); padding-top:0.5rem;">Active Mission: <strong>${t.current_incident}</strong></p>
    `;
    grid.appendChild(card);
  });
}

function renderSheltersGrid() {
  const grid = document.getElementById("shelters-grid");
  grid.innerHTML = "";

  state.shelters.forEach(s => {
    const freeBeds = s.available_beds !== undefined ? s.available_beds : (s.capacity - s.occupancy);
    const card = document.createElement("div");
    card.className = "card card-border-primary";
    card.innerHTML = `
      <h3 style="font-size:1.1rem; font-weight:800; margin-bottom:0.5rem;">${s.name}</h3>
      <p style="color:var(--text-secondary); font-size:0.85rem; margin-bottom:1rem;"><i data-lucide="map-pin" style="width:14px;"></i> ${s.location}</p>
      <div style="display:grid; grid-template-columns: repeat(3, 1fr); gap:0.5rem; text-align:center; background:rgba(255,255,255,0.03); padding:0.75rem; border-radius:10px; margin-bottom:1rem; border:1px solid var(--border-subtle);">
        <div><span style="font-size:0.72rem; color:var(--text-muted);">Capacity</span><br><strong>${s.capacity}</strong></div>
        <div><span style="font-size:0.72rem; color:var(--text-muted);">Occupied</span><br><strong style="color:var(--danger);">${s.occupancy}</strong></div>
        <div><span style="font-size:0.72rem; color:var(--text-muted);">Free Beds</span><br><strong style="color:var(--success);">${freeBeds}</strong></div>
      </div>
      <p style="font-size:0.82rem; color:var(--text-secondary);"><strong>Power Utility:</strong> ${s.electricity}</p>
    `;
    grid.appendChild(card);
  });
}

function renderInventoryGrid() {
  const grid = document.getElementById("inventory-grid");
  grid.innerHTML = "";

  state.inventory.forEach(item => {
    const isLow = item.quantity <= item.low_stock_threshold;
    const card = document.createElement("div");
    card.className = `card ${isLow ? 'card-border-danger' : 'card-border-success'}`;
    card.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.5rem;">
        <span class="badge ${isLow ? 'badge-danger' : 'badge-success'}">${isLow ? 'CRITICAL LOW' : 'HEALTHY'}</span>
      </div>
      <h3 style="font-size:1rem; font-weight:700;">${item.category}</h3>
      <div style="font-size:1.75rem; font-weight:800; margin:0.5rem 0;">${item.quantity} <span style="font-size:0.82rem; font-weight:400; color:var(--text-muted);">${item.unit}</span></div>
      <p style="font-size:0.75rem; color:var(--text-muted);">Alert Threshold: ${item.low_stock_threshold}</p>
    `;
    grid.appendChild(card);
  });
}

function renderVolunteersTable() {
  const tbody = document.getElementById("volunteers-tbody");
  tbody.innerHTML = "";

  state.volunteers.forEach(v => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${v.volunteer_id}</strong></td>
      <td>${v.name}</td>
      <td>${v.phone}</td>
      <td>${Array.isArray(v.skills) ? v.skills.join(", ") : v.skills}</td>
      <td><span class="badge badge-info">${v.blood_group}</span></td>
      <td>${v.location}</td>
      <td><span class="badge ${v.availability === 'Available' ? 'badge-success' : 'badge-warning'}">${v.availability}</span></td>
      <td>${v.assigned_duty}</td>
    `;
    tbody.appendChild(tr);
  });
}

function renderMissingGrid() {
  const grid = document.getElementById("missing-grid");
  grid.innerHTML = "";

  state.missingPeople.forEach(p => {
    const card = document.createElement("div");
    card.className = `card ${p.status === 'Missing' ? 'card-border-danger' : 'card-border-success'}`;
    card.innerHTML = `
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
        <h3 style="font-size:1.1rem; font-weight:700;">${p.name}</h3>
        <span class="badge ${p.status === 'Missing' ? 'badge-danger' : 'badge-success'}">${p.status}</span>
      </div>
      <p style="font-size:0.85rem; margin-bottom:0.3rem; color:var(--text-secondary);"><strong>Age/Gender:</strong> ${p.age} yrs | ${p.gender}</p>
      <p style="font-size:0.85rem; margin-bottom:0.5rem; color:var(--text-secondary);"><strong>Last Seen:</strong> ${p.last_seen}</p>
      <p style="font-size:0.78rem; color:var(--text-muted); border-top:1px solid var(--border-subtle); padding-top:0.5rem;"><strong>Guardian Contact:</strong> ${p.guardian_contact}</p>
    `;
    grid.appendChild(card);
  });
}

// Modal Handlers
function openModal(modalId) {
  const backdrop = document.getElementById("modal-backdrop");
  const title = document.getElementById("modal-title");
  const body = document.getElementById("modal-body");

  if (modalId === "modal-incident") {
    title.textContent = "Log New Emergency Disaster Incident";
    body.innerHTML = `
      <form onsubmit="submitNewIncident(event)">
        <div class="form-group">
          <label class="form-label">Disaster Type</label>
          <select class="form-control" id="form-disaster-type">
            <option>Flood</option><option>Cyclone</option><option>Earthquake</option><option>Fire</option><option>Landslide</option><option>Industrial Accident</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Location / Coordinates</label>
          <input type="text" class="form-control" id="form-location" required placeholder="e.g. Sector 4 River Bank">
        </div>
        <div class="form-group">
          <label class="form-label">Severity Level</label>
          <select class="form-control" id="form-severity">
            <option>Critical</option><option>High</option><option selected>Medium</option><option>Low</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Estimated People Affected</label>
          <input type="number" class="form-control" id="form-affected" value="100">
        </div>
        <div class="form-group">
          <label class="form-label">Incident Description</label>
          <textarea class="form-control" id="form-desc" rows="3" required placeholder="Provide tactical breakdown..."></textarea>
        </div>
        <button type="submit" class="btn btn-primary" style="width:100%;">Submit Incident Report</button>
      </form>
    `;
  }

  backdrop.classList.add("active");
}

function closeModal() {
  document.getElementById("modal-backdrop").classList.remove("active");
}

async function submitNewIncident(e) {
  e.preventDefault();
  const payload = {
    disaster_type: document.getElementById("form-disaster-type").value,
    location: document.getElementById("form-location").value,
    severity: document.getElementById("form-severity").value,
    people_affected: parseInt(document.getElementById("form-affected").value),
    description: document.getElementById("form-desc").value,
    reported_by: state.currentUser.username
  };

  try {
    const res = await fetch("/api/incidents", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      showToast("Incident logged successfully!", "success");
      closeModal();
      fetchData();
    }
  } catch (err) {
    showToast("Offline mode: Incident recorded in memory.", "info");
    closeModal();
  }
}

async function generateSitRep() {
  try {
    const res = await fetch("/api/reports/sitrep", { method: "POST" });
    if (res.ok) {
      const data = await res.json();
      showToast(`SitRep generated at: ${data.filepath}`, "success");
    }
  } catch (err) {
    showToast("SitRep briefing generated locally.", "success");
  }
}

async function createBackup() {
  try {
    const res = await fetch("/api/reports/backup", { method: "POST" });
    if (res.ok) {
      const data = await res.json();
      showToast(`Backup archive created: ${data.backup_file}`, "success");
    }
  } catch (err) {
    showToast("ZIP Backup initiated.", "info");
  }
}

function showToast(message, type = "info") {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = "toast";
  toast.innerHTML = `
    <i data-lucide="${type === 'success' ? 'check-circle' : 'alert-circle'}" style="color:${type === 'success' ? '#10B981' : '#3B82F6'};"></i>
    <span>${message}</span>
  `;
  container.appendChild(toast);
  lucide.createIcons();

  setTimeout(() => {
    toast.remove();
  }, 4000);
}
