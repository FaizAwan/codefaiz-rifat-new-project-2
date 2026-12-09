/* ==========================================================================
   FitTrack Gym - Shared Data, Auth, Expiry Flagging & Helpers
   ========================================================================== */

const STORAGE_KEY = "fittrack_gym_data_v1";
const SESSION_KEY = "fittrack_gym_session_v1";

// Helper: SHA-256 hash so passwords are never stored in plain text
async function hashPassword(password) {
  const data = new TextEncoder().encode(password);
  const hashBuffer = await crypto.subtle.digest("SHA-256", data);
  return Array.from(new Uint8Array(hashBuffer))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

// Helper: Escape HTML to prevent XSS when rendering user data into innerHTML
function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

// Helper: Format local YYYY-MM-DD
function formatLocalISO(dateObj) {
  const y = dateObj.getFullYear();
  const m = String(dateObj.getMonth() + 1).padStart(2, "0");
  const d = String(dateObj.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

function todayISO() {
  return formatLocalISO(new Date());
}

function addDaysISO(days) {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return formatLocalISO(d);
}

// Seed initial data if localStorage is empty
async function ensureSeedData() {
  if (localStorage.getItem(STORAGE_KEY)) return;

  const defaultPassHash = await hashPassword("1234");
  const seed = {
    users: [
      { id: 1, username: "owner", passwordHash: defaultPassHash, role: "owner", name: "Alex (Owner)" },
      { id: 2, username: "trainer", passwordHash: defaultPassHash, role: "trainer", name: "Sam (Trainer)" },
      { id: 3, username: "member", passwordHash: defaultPassHash, role: "member", name: "Ali Khan", memberId: 101 }
    ],
    members: [
      { id: 101, name: "Ali Khan", phone: "0300-1234567", plan: "Gold Monthly", fee: 5000, expiryDate: addDaysISO(18), status: "Active" },
      { id: 102, name: "Sara Ahmed", phone: "0321-9876543", plan: "Silver Monthly", fee: 3500, expiryDate: addDaysISO(-3), status: "Expired" },
      { id: 103, name: "Usman Tariq", phone: "0333-5551122", plan: "Annual Pro", fee: 45000, expiryDate: addDaysISO(4), status: "Expiring Soon" }
    ],
    plans: [
      { id: 1, name: "Silver Monthly", durationDays: 30, price: 3500, goal: "General Fitness & Cardio" },
      { id: 2, name: "Gold Monthly", durationDays: 30, price: 5000, goal: "Strength + Group Classes" },
      { id: 3, name: "Annual Pro", durationDays: 365, price: 45000, goal: "Full Access + Personal Trainer" }
    ],
    payments: [
      { id: 1, memberId: 101, memberName: "Ali Khan", amount: 5000, date: addDaysISO(-12), method: "Cash", note: "Monthly fee" },
      { id: 2, memberId: 102, memberName: "Sara Ahmed", amount: 3500, date: addDaysISO(-33), method: "Bank Transfer", note: "Previous month" },
      { id: 3, memberId: 103, memberName: "Usman Tariq", amount: 45000, date: addDaysISO(-361), method: "Card", note: "Annual renewal due soon" }
    ],
    attendance: [
      { id: 1, memberId: 101, memberName: "Ali Khan", date: todayISO(), status: "Present" },
      { id: 2, memberId: 102, memberName: "Sara Ahmed", date: todayISO(), status: "Absent" },
      { id: 3, memberId: 103, memberName: "Usman Tariq", date: todayISO(), status: "Present" }
    ],
    workouts: [
      { id: 1, memberId: 101, memberName: "Ali Khan", title: "Upper Body Strength", schedule: "Mon / Wed / Fri", exercises: "Bench Press 3x10, Pull-ups 3x8, Shoulder Press 3x12" },
      { id: 2, memberId: 103, memberName: "Usman Tariq", title: "Fat Loss HIIT", schedule: "Tue / Thu / Sat", exercises: "20m Treadmill Intervals, Kettlebell Swings 4x15, Plank 3x60s" }
    ],
    reminders: [
      { id: 1, memberId: 102, memberName: "Sara Ahmed", dueDate: addDaysISO(-3), amount: 3500, status: "Overdue" },
      { id: 2, memberId: 103, memberName: "Usman Tariq", dueDate: addDaysISO(4), amount: 45000, status: "Due Soon" }
    ]
  };

  localStorage.setItem(STORAGE_KEY, JSON.stringify(seed));
}

function getData() {
  return JSON.parse(localStorage.getItem(STORAGE_KEY));
}

function saveData(data) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
}

// Check membership expiry status dynamically
function getMembershipFlag(expiryDate) {
  const today = new Date(todayISO());
  const exp = new Date(expiryDate);
  const diffDays = Math.ceil((exp - today) / (1000 * 60 * 60 * 24));

  if (diffDays < 0) return { label: "Expired", badge: "badge-danger", isExpired: true };
  if (diffDays <= 5) return { label: `Expiring (${diffDays}d)`, badge: "badge-warning", isExpired: false };
  return { label: "Active", badge: "badge-success", isExpired: false };
}

// Auth & Role Guard
function getSession() {
  const raw = sessionStorage.getItem(SESSION_KEY);
  return raw ? JSON.parse(raw) : null;
}

function requireRole(allowedRole) {
  const session = getSession();
  if (!session || session.role !== allowedRole) {
    window.location.href = "login.html";
    return null;
  }
  return session;
}

function logout() {
  sessionStorage.removeItem(SESSION_KEY);
  window.location.href = "login.html";
}

function initLoginPage() {
  ensureSeedData();
  const form = document.getElementById("loginForm");
  const errorBox = document.getElementById("loginError");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    await ensureSeedData();
    const username = document.getElementById("username").value.trim().toLowerCase();
    const password = document.getElementById("password").value;
    const passHash = await hashPassword(password);

    const data = getData();
    const user = data.users.find((u) => u.username === username && u.passwordHash === passHash);

    if (!user) {
      errorBox.textContent = "Invalid username or password.";
      errorBox.style.display = "block";
      return;
    }

    sessionStorage.setItem(SESSION_KEY, JSON.stringify(user));
    if (user.role === "owner") window.location.href = "owner.html";
    else if (user.role === "trainer") window.location.href = "trainer.html";
    else window.location.href = "member.html";
  });
}

// Simple tab switcher for single-page portals
function setupTabs() {
  const buttons = document.querySelectorAll("[data-tab]");
  const sections = document.querySelectorAll(".tab-section");

  buttons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.getAttribute("data-tab");
      buttons.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      sections.forEach((sec) => {
        sec.style.display = sec.id === target ? "block" : "none";
      });
    });
  });
}
