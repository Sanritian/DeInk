const statusEl = document.querySelector("#status");
const userBar = document.querySelector("#userBar");
const currentUserEl = document.querySelector("#currentUser");
const logoutBtn = document.querySelector("#logoutBtn");
const gatePanel = document.querySelector("#gatePanel");
const deniedPanel = document.querySelector("#deniedPanel");
const adminApp = document.querySelector("#adminApp");
const adminNavButtons = Array.from(document.querySelectorAll(".admin-nav-btn"));
const adminViews = Array.from(document.querySelectorAll("[data-admin-view]"));
const adminTabs = adminNavButtons.map((button) => button.dataset.adminTab);

const statUsers = document.querySelector("#statUsers");
const statUsersSub = document.querySelector("#statUsersSub");
const statJobs = document.querySelector("#statJobs");
const statJobsSub = document.querySelector("#statJobsSub");
const statPages = document.querySelector("#statPages");
const statQuestions = document.querySelector("#statQuestions");
const statStorage = document.querySelector("#statStorage");

const settingsForm = document.querySelector("#settingsForm");
const settingSignupCredits = document.querySelector("#settingSignupCredits");
const settingFakaUrl = document.querySelector("#settingFakaUrl");
const settingSignupHint = document.querySelector("#settingSignupHint");
const settingTencentStatus = document.querySelector("#settingTencentStatus");
const settingTencentId = document.querySelector("#settingTencentId");
const settingTencentKey = document.querySelector("#settingTencentKey");
const settingTencentIdHint = document.querySelector("#settingTencentIdHint");
const settingTencentKeyHint = document.querySelector("#settingTencentKeyHint");
const settingTencentClear = document.querySelector("#settingTencentClear");
const settingCleanProvider = document.querySelector("#settingCleanProvider");
const settingQuestionProvider = document.querySelector("#settingQuestionProvider");
const settingCleanProviderHint = document.querySelector("#settingCleanProviderHint");
const settingQuestionProviderHint = document.querySelector("#settingQuestionProviderHint");
const settingBaiduStatus = document.querySelector("#settingBaiduStatus");
const settingBaiduKey = document.querySelector("#settingBaiduKey");
const settingBaiduSecret = document.querySelector("#settingBaiduSecret");
const settingBaiduKeyHint = document.querySelector("#settingBaiduKeyHint");
const settingBaiduSecretHint = document.querySelector("#settingBaiduSecretHint");
const settingBaiduClear = document.querySelector("#settingBaiduClear");
const settingBaiduDetect = document.querySelector("#settingBaiduDetect");
const settingBaiduOri = document.querySelector("#settingBaiduOri");
const settingTcEraseCrop = document.querySelector("#settingTcEraseCrop");
const settingTcEraseDeskew = document.querySelector("#settingTcEraseDeskew");
const settingTcEraseSharpen = document.querySelector("#settingTcEraseSharpen");
const settingTcEraseColor = document.querySelector("#settingTcEraseColor");
const settingTcQImageCrop = document.querySelector("#settingTcQImageCrop");
const settingTcQOnlyBorder = document.querySelector("#settingTcQOnlyBorder");
const settingTcQNewModel = document.querySelector("#settingTcQNewModel");
const settingTcQCrossColumn = document.querySelector("#settingTcQCrossColumn");
const settingBaiduQDetectDirection = document.querySelector("#settingBaiduQDetectDirection");
const settingBaiduQEnhance = document.querySelector("#settingBaiduQEnhance");
const settingBaiduQSpliceText = document.querySelector("#settingBaiduQSpliceText");
const settingBaiduQWordsType = document.querySelector("#settingBaiduQWordsType");
const settingsError = document.querySelector("#settingsError");
const submitSettingsBtn = document.querySelector("#submitSettingsBtn");
const settingsSavedHint = document.querySelector("#settingsSavedHint");

const usageUpdatedHint = document.querySelector("#usageUpdatedHint");
const refreshUsageBtn = document.querySelector("#refreshUsageBtn");
const usageCards = document.querySelector("#usageCards");
const usageDailyBody = document.querySelector("#usageDailyBody");
const usageRecords = document.querySelector("#usageRecords");

const userCount = document.querySelector("#userCount");
const jobCount = document.querySelector("#jobCount");
const userList = document.querySelector("#userList");
const jobList = document.querySelector("#jobList");
const refreshUsersBtn = document.querySelector("#refreshUsersBtn");
const refreshJobsBtn = document.querySelector("#refreshJobsBtn");
const addUserBtn = document.querySelector("#addUserBtn");

const keyCount = document.querySelector("#keyCount");
const refreshKeysBtn = document.querySelector("#refreshKeysBtn");
const addKeyBtn = document.querySelector("#addKeyBtn");
const keyList = document.querySelector("#keyList");
const keyModal = document.querySelector("#keyModal");
const keyForm = document.querySelector("#keyForm");
const keyName = document.querySelector("#keyName");
const keyOwner = document.querySelector("#keyOwner");
const keyScope = document.querySelector("#keyScope");
const keyExpires = document.querySelector("#keyExpires");
const keyDailyLimit = document.querySelector("#keyDailyLimit");
const keyModalTitle = document.querySelector("#keyModalTitle");
const keyError = document.querySelector("#keyError");
const submitKeyBtn = document.querySelector("#submitKeyBtn");
const closeKeyModal = document.querySelector("#closeKeyModal");
const cancelKeyModal = document.querySelector("#cancelKeyModal");
const secretModal = document.querySelector("#secretModal");
const secretValue = document.querySelector("#secretValue");
const copySecretBtn = document.querySelector("#copySecretBtn");
const closeSecretModal = document.querySelector("#closeSecretModal");

const userModal = document.querySelector("#userModal");
const userModalTitle = document.querySelector("#userModalTitle");
const userForm = document.querySelector("#userForm");
const newUsername = document.querySelector("#newUsername");
const newPhone = document.querySelector("#newPhone");
const newPassword = document.querySelector("#newPassword");
const newRole = document.querySelector("#newRole");
const modalError = document.querySelector("#modalError");
const submitUserBtn = document.querySelector("#submitUserBtn");
const closeUserModal = document.querySelector("#closeUserModal");
const cancelUserModal = document.querySelector("#cancelUserModal");

const resetModal = document.querySelector("#resetModal");
const resetForm = document.querySelector("#resetForm");
const resetTarget = document.querySelector("#resetTarget");
const resetPassword = document.querySelector("#resetPassword");
const resetError = document.querySelector("#resetError");
const submitResetBtn = document.querySelector("#submitResetBtn");
const closeResetModal = document.querySelector("#closeResetModal");
const cancelResetModal = document.querySelector("#cancelResetModal");
const generatePasswordBtn = document.querySelector("#generatePasswordBtn");

const creditsModal = document.querySelector("#creditsModal");
const creditsForm = document.querySelector("#creditsForm");
const creditsTarget = document.querySelector("#creditsTarget");
const creditsMode = document.querySelector("#creditsMode");
const creditsAmount = document.querySelector("#creditsAmount");
const creditsReason = document.querySelector("#creditsReason");
const creditsError = document.querySelector("#creditsError");
const submitCreditsBtn = document.querySelector("#submitCreditsBtn");
const closeCreditsModal = document.querySelector("#closeCreditsModal");
const cancelCreditsModal = document.querySelector("#cancelCreditsModal");

const codeCount = document.querySelector("#codeCount");
const codeList = document.querySelector("#codeList");
const refreshCodesBtn = document.querySelector("#refreshCodesBtn");
const exportCodesBtn = document.querySelector("#exportCodesBtn");
const addCodeBtn = document.querySelector("#addCodeBtn");
const codeModal = document.querySelector("#codeModal");
const codeForm = document.querySelector("#codeForm");
const codeCountInput = document.querySelector("#codeCountInput");
const codeCreditsInput = document.querySelector("#codeCreditsInput");
const codePrefixInput = document.querySelector("#codePrefixInput");
const codeError = document.querySelector("#codeError");
const submitCodeBtn = document.querySelector("#submitCodeBtn");
const closeCodeModal = document.querySelector("#closeCodeModal");
const cancelCodeModal = document.querySelector("#cancelCodeModal");
const codesResultModal = document.querySelector("#codesResultModal");
const codesResultNote = document.querySelector("#codesResultNote");
const codesResultText = document.querySelector("#codesResultText");
const copyCodesBtn = document.querySelector("#copyCodesBtn");
const closeCodesResultBtn = document.querySelector("#closeCodesResultBtn");

const confirmModal = document.querySelector("#confirmModal");
const confirmTitle = document.querySelector("#confirmTitle");
const confirmText = document.querySelector("#confirmText");
const confirmCancel = document.querySelector("#confirmCancel");
const confirmOk = document.querySelector("#confirmOk");

let currentUser = null;
let users = [];
let jobs = [];
let apiKeys = [];
let resetPhone = "";
let creditsPhone = "";
let confirmAction = null;
let editingPhone = "";
let editingKeyId = "";
let redeemCodes = [];

document.addEventListener("DOMContentLoaded", init);

async function init() {
  bindEvents();
  setAdminTab(location.hash.slice(1) || "overview", { syncHash: false });
  await loadMe();
}

function setAdminTab(tab, options = {}) {
  const target = adminTabs.includes(tab) ? tab : "overview";
  adminNavButtons.forEach((button) => {
    const active = button.dataset.adminTab === target;
    button.classList.toggle("is-active", active);
    if (active) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  if (options.scroll && !adminApp.classList.contains("hidden")) {
    // 先瞬时回到内容区顶部，再切换视图；避免视图高度突变后浏览器强制截断滚动导致抖动
    const top = Math.max(adminApp.getBoundingClientRect().top + window.scrollY - 12, 0);
    if (window.scrollY > top) window.scrollTo(0, top);
  }
  adminViews.forEach((view) => {
    view.classList.toggle("hidden", view.dataset.adminView !== target);
  });
  if (options.syncHash !== false) {
    const url = `${location.pathname}${location.search}${target === "overview" ? "" : `#${target}`}`;
    history.replaceState(null, "", url);
  }
}

function activateAdminTab(tab) {
  setAdminTab(tab, { scroll: true });
}

function bindEvents() {
  logoutBtn.addEventListener("click", logout);
  adminNavButtons.forEach((button) => {
    button.addEventListener("click", () => activateAdminTab(button.dataset.adminTab));
  });
  document.querySelectorAll("[data-goto-tab]").forEach((button) => {
    button.addEventListener("click", () => activateAdminTab(button.dataset.gotoTab));
  });
  window.addEventListener("hashchange", () => setAdminTab(location.hash.slice(1), { syncHash: false }));
  settingsForm.addEventListener("submit", submitSettingsForm);
  settingTencentClear.addEventListener("change", syncTencentInputs);
  settingBaiduClear.addEventListener("change", syncBaiduInputs);
  refreshUsageBtn.addEventListener("click", () => loadApiUsage());
  refreshUsersBtn.addEventListener("click", () => loadUsers());
  refreshJobsBtn.addEventListener("click", () => {
    loadJobs();
    loadOverview();
  });
  addUserBtn.addEventListener("click", () => openUserModal());
  userForm.addEventListener("submit", submitUserForm);
  closeUserModal.addEventListener("click", () => closeModal(userModal));
  cancelUserModal.addEventListener("click", () => closeModal(userModal));
  creditsForm.addEventListener("submit", submitCreditsForm);
  closeCreditsModal.addEventListener("click", () => closeModal(creditsModal));
  cancelCreditsModal.addEventListener("click", () => closeModal(creditsModal));
  refreshCodesBtn.addEventListener("click", () => loadRedeemCodes());
  addCodeBtn.addEventListener("click", openCodeModal);
  exportCodesBtn.addEventListener("click", exportCodesCsv);
  codeForm.addEventListener("submit", submitCodeForm);
  closeCodeModal.addEventListener("click", () => closeModal(codeModal));
  cancelCodeModal.addEventListener("click", () => closeModal(codeModal));
  copyCodesBtn.addEventListener("click", copyCodesResult);
  closeCodesResultBtn.addEventListener("click", () => closeModal(codesResultModal));
  codeList.addEventListener("click", onCodeListClick);
  resetForm.addEventListener("submit", submitResetForm);
  closeResetModal.addEventListener("click", () => closeModal(resetModal));
  cancelResetModal.addEventListener("click", () => closeModal(resetModal));
  generatePasswordBtn.addEventListener("click", generatePassword);
  confirmCancel.addEventListener("click", () => closeModal(confirmModal));
  confirmOk.addEventListener("click", async () => {
    const action = confirmAction;
    confirmAction = null;
    closeModal(confirmModal);
    if (action) await action();
  });
  userList.addEventListener("click", onUserListClick);
  jobList.addEventListener("click", onJobListClick);
  refreshKeysBtn.addEventListener("click", () => loadKeys());
  addKeyBtn.addEventListener("click", () => openKeyModal());
  keyForm.addEventListener("submit", submitKeyForm);
  closeKeyModal.addEventListener("click", () => closeModal(keyModal));
  cancelKeyModal.addEventListener("click", () => closeModal(keyModal));
  keyList.addEventListener("click", onKeyListClick);
  copySecretBtn.addEventListener("click", copySecret);
  closeSecretModal.addEventListener("click", () => closeModal(secretModal));
  const closableModals = [userModal, resetModal, creditsModal, codeModal, confirmModal, keyModal];
  const lockedModals = [codesResultModal, secretModal];
  closableModals.forEach((modal) => {
    modal.addEventListener("click", (event) => {
      if (event.target === modal) closeModal(modal);
    });
  });
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    const openModal = [...closableModals, ...lockedModals].find((modal) => !modal.classList.contains("hidden"));
    if (openModal && !lockedModals.includes(openModal)) closeModal(openModal);
  });
}

async function loadMe() {
  try {
    const response = await fetch("/api/auth/me");
    if (!response.ok) throw new Error("not authenticated");
    const data = await response.json();
    currentUser = data.user;
    showSignedIn(currentUser);
    if (currentUser.role !== "admin") {
      showDenied();
      return;
    }
    showAdmin();
    await refreshAll();
  } catch (error) {
    showGate();
  }
}

function showGate() {
  gatePanel.classList.remove("hidden");
  deniedPanel.classList.add("hidden");
  adminApp.classList.add("hidden");
  userBar.classList.add("hidden");
  statusEl.textContent = "请先登录";
}

function showDenied() {
  gatePanel.classList.add("hidden");
  deniedPanel.classList.remove("hidden");
  adminApp.classList.add("hidden");
  statusEl.textContent = "没有权限";
}

function showAdmin() {
  gatePanel.classList.add("hidden");
  deniedPanel.classList.add("hidden");
  adminApp.classList.remove("hidden");
  statusEl.textContent = "后台管理";
}

function showSignedIn(user) {
  userBar.classList.remove("hidden");
  currentUserEl.textContent = `${user.username} · ${maskPhone(user.phone)}`;
  logoutBtn.classList.remove("hidden");
}

async function logout() {
  logoutBtn.disabled = true;
  try {
    await fetch("/api/auth/logout", { method: "POST" });
  } finally {
    logoutBtn.disabled = false;
    currentUser = null;
    users = [];
    jobs = [];
    apiKeys = [];
    showGate();
  }
}

async function apiFetch(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401) {
      showGate();
      const error = new Error("登录已失效，请重新登录");
      error.status = 401;
      throw error;
    }
    if (response.status === 403) {
      showDenied();
      const error = new Error(data.detail || "没有管理员权限");
      error.status = 403;
      throw error;
    }
    const error = new Error(data.detail || "请求失败");
    error.status = response.status;
    throw error;
  }
  return data;
}

function isAuthError(error) {
  if (!error) return false;
  if (error.status === 401 || error.status === 403) return true;
  const message = String(error.message || "");
  return message.includes("登录已失效") || message.includes("请重新登录");
}

async function refreshAll() {
  await Promise.all([
    loadOverview(),
    loadSettings(),
    loadUsers(),
    loadJobs(),
    loadKeys(),
    loadRedeemCodes(),
    loadApiUsage(),
  ]);
}

function usageCountsText(counts) {
  const item = counts || {};
  return `清痕 ${Number(item.erase?.total ?? 0)} · 切题 ${Number(item.detect?.total ?? 0)}`;
}

function renderUsageCard(label, range, totals) {
  const today = range.today || {};
  const last7 = range.last7d || {};
  const last30 = range.last30d || {};
  const total = totals || {};
  const renderCell = (name, counts) => {
    const item = counts || {};
    return `<div class="usage-cell"><span>${name}</span><strong>${Number(item.total ?? 0)}</strong><small>${usageCountsText(item)}${Number(item.failed ?? 0) ? ` · 失败 ${Number(item.failed)}` : ""}</small></div>`;
  };
  return `<article class="usage-card" data-provider="${escapeHtml(label.key)}">
    <div class="usage-card-head">
      <strong>${escapeHtml(label.name)}</strong>
      <span class="count-chip">累计 ${Number(total.total ?? 0)} 次 · 失败 ${Number(total.failed ?? 0)}</span>
    </div>
    <div class="usage-cell-grid">
      ${renderCell("今日", today)}
      ${renderCell("近 7 日", last7)}
      ${renderCell("近 30 日", last30)}
      ${renderCell("累计", total)}
    </div>
  </article>`;
}

function renderApiUsage(usage) {
  const data = usage || {};
  const providerOf = (key) => ({
    today: (data.today_counts || {})[key],
    last7d: (data.last7d || {})[key],
    last30d: (data.last30d || {})[key],
  });
  const totals = data.totals || {};
  usageCards.innerHTML = [
    renderUsageCard({ key: "tencent", name: "腾讯云 OCR" }, providerOf("tencent"), totals.tencent),
    renderUsageCard({ key: "baidu", name: "百度智能云 OCR" }, providerOf("baidu"), totals.baidu),
  ].join("");

  const dailyRows = data.daily || [];
  if (!dailyRows.length) {
    usageDailyBody.innerHTML = `<tr><td colspan="6" class="usage-empty">暂无每日统计</td></tr>`;
  } else {
    usageDailyBody.innerHTML = dailyRows.map((row) => {
      const tc = row.tencent || {};
      const bd = row.baidu || {};
      const failed = Number(tc.failed ?? 0) + Number(bd.failed ?? 0);
      return `<tr>
        <th scope="row">${escapeHtml(row.date || "")}</th>
        <td>${Number(tc.erase ?? 0)}</td>
        <td>${Number(tc.detect ?? 0)}</td>
        <td>${Number(bd.erase ?? 0)}</td>
        <td>${Number(bd.detect ?? 0)}</td>
        <td${failed ? ' class="is-failed"' : ""}>${failed}</td>
      </tr>`;
    }).join("");
  }

  const records = data.records || [];
  if (!records.length) {
    usageRecords.innerHTML = `<p class="usage-empty">尚无调用记录。用户成功发起清痕或题目识别后会显示在这里。</p>`;
  } else {
    usageRecords.innerHTML = records.slice(0, 30).map((record) => {
      const providerName = record.provider === "baidu" ? "百度" : "腾讯";
      const actionName = record.action === "detect" ? "切题" : "清痕";
      const ok = record.status === "ok";
      const target = [
        record.job_id ? `任务 ${String(record.job_id).slice(0, 8)}` : "",
        record.page ? `第 ${record.page} 页` : "",
        record.owner_phone ? maskPhone(record.owner_phone) : "",
      ].filter(Boolean).join(" · ");
      const detail = ok
        ? (record.request_id ? `请求 ${escapeHtml(record.request_id)}` : "")
        : escapeHtml(String(record.error || "调用失败")).slice(0, 140);
      return `<div class="usage-record">
        <span class="usage-record-time">${escapeHtml(formatDateTime(record.at))}</span>
        <span class="usage-record-type">${providerName} · ${actionName}</span>
        <span class="state-chip ${ok ? "state-on" : "state-off"}">${ok ? "成功" : "失败"}</span>
        <span class="usage-record-meta">${escapeHtml(target)}${detail ? ` · ${detail}` : ""}</span>
      </div>`;
    }).join("");
  }
  usageUpdatedHint.textContent = data.updated_at
    ? `最近调用 ${formatDateTime(data.updated_at)}`
    : "尚无调用记录";
}

async function loadApiUsage() {
  try {
    const data = await apiFetch("/api/admin/api-usage?days=14");
    renderApiUsage(data.usage);
  } catch (error) {
    if (!isAuthError(error)) statusEl.textContent = error.message;
  }
}

async function loadSettings() {
  setSettingsBusy(true);
  try {
    const data = await apiFetch("/api/admin/settings");
    const settings = data.settings || {};
    settingSignupCredits.value = String(Number(settings.signup_credits ?? 10));
    settingFakaUrl.value = settings.faka_purchase_url || "";
    settingSignupHint.textContent = `仅影响之后注册的新用户，已有用户次数不变。环境变量默认值：${Number(settings.env_signup_credits ?? 10)} 次。`;
    settingTencentId.value = "";
    settingTencentKey.value = "";
    settingTencentClear.checked = false;
    syncTencentInputs();
    renderTencentSettings(settings);
    settingBaiduKey.value = "";
    settingBaiduSecret.value = "";
    settingBaiduClear.checked = false;
    syncBaiduInputs();
    renderProviderSettings(settings);
    renderBaiduSettings(settings);
    renderProviderParams(settings);
    settingsSavedHint.textContent = settings.updated_at
      ? `上次保存 ${formatDateTime(settings.updated_at)}`
      : "保存后立即生效";
    settingsError.textContent = "";
    settingsError.classList.add("hidden");
  } catch (error) {
    if (!isAuthError(error)) statusEl.textContent = error.message;
  } finally {
    setSettingsBusy(false);
  }
}

function setSettingsBusy(busy) {
  settingsForm.dataset.busy = busy ? "1" : "";
  submitSettingsBtn.disabled = busy;
  settingsForm.querySelectorAll("input, select, textarea").forEach((field) => {
    if (busy) {
      field.dataset.prevDisabled = field.disabled ? "1" : "";
      field.disabled = true;
    } else if (field.dataset.prevDisabled !== "1") {
      field.disabled = false;
    }
    delete field.dataset.prevDisabled;
  });
  if (!busy) {
    syncTencentInputs();
    syncBaiduInputs();
  }
}

function syncTencentInputs() {
  const clearing = settingTencentClear.checked;
  settingTencentId.disabled = clearing;
  settingTencentKey.disabled = clearing;
}

function syncBaiduInputs() {
  const clearing = settingBaiduClear.checked;
  settingBaiduKey.disabled = clearing;
  settingBaiduSecret.disabled = clearing;
}

function providerLabel(provider) {
  return provider === "baidu" ? "百度智能云" : "腾讯云";
}

function renderProviderSettings(settings) {
  const cleanProvider = settings.clean_provider === "baidu" ? "baidu" : "tencent";
  const questionProvider = settings.question_provider === "baidu" ? "baidu" : "tencent";
  settingCleanProvider.value = cleanProvider;
  settingQuestionProvider.value = questionProvider;
  const envClean = providerLabel(settings.env_clean_provider);
  const envQuestion = providerLabel(settings.env_question_provider);
  settingCleanProviderHint.textContent = `当前：${providerLabel(cleanProvider)} · 环境变量默认值：${envClean}`;
  settingQuestionProviderHint.textContent = `当前：${providerLabel(questionProvider)} · 环境变量默认值：${envQuestion}`;
}

function renderProviderParams(settings) {
  settingTcEraseCrop.checked = Boolean(settings.tencent_erase_crop);
  settingTcEraseDeskew.checked = Boolean(settings.tencent_erase_deskew);
  settingTcEraseSharpen.checked = Boolean(settings.tencent_erase_sharpen);
  settingTcEraseColor.checked = settings.tencent_erase_color !== false;
  settingTcQImageCrop.checked = settings.tencent_q_enable_image_crop !== false;
  settingTcQOnlyBorder.checked = Boolean(settings.tencent_q_only_border);
  settingTcQNewModel.checked = settings.tencent_q_use_new_model !== false;
  settingTcQCrossColumn.checked = Boolean(settings.tencent_q_allow_cross_column);
  settingBaiduQDetectDirection.checked = Boolean(settings.baidu_q_detect_direction);
  settingBaiduQEnhance.checked = Boolean(settings.baidu_q_enhance);
  settingBaiduQSpliceText.checked = settings.baidu_q_splice_text !== false;
  settingBaiduQWordsType.value = settings.baidu_q_words_type === "handwring_only" ? "handwring_only" : "handprint_mix";
}

function renderBaiduSettings(settings) {
  const keySource = settings.baidu_api_key_source;
  const secretSource = settings.baidu_secret_key_source;
  const configured = Boolean(settings.baidu_configured);
  settingBaiduStatus.textContent = configured
    ? `当前状态：已配置（API Key ${tencentSourceLabel(keySource)} · Secret Key ${tencentSourceLabel(secretSource)}）`
    : "当前状态：未配置（选择百度引擎前需先填写 API Key 与 Secret Key）";
  settingBaiduStatus.classList.toggle("is-ok", configured);
  settingBaiduStatus.classList.toggle("is-warn", !configured);
  settingBaiduKeyHint.textContent = settings.baidu_api_key_masked
    ? `当前 API Key：${settings.baidu_api_key_masked}（${tencentSourceLabel(keySource)}）；留空保存表示保持不变。`
    : "在百度智能云控制台创建应用后获取 API Key。";
  settingBaiduSecretHint.textContent = settings.baidu_secret_key_masked
    ? `当前 Secret Key：${settings.baidu_secret_key_masked}（${tencentSourceLabel(secretSource)}）；留空保存表示保持不变。`
    : "保存在服务器 data/app_settings.json，不会回显完整密钥。";
  settingBaiduDetect.checked = Boolean(settings.baidu_enable_detect);
  settingBaiduOri.checked = Boolean(settings.baidu_enable_ori);
}

function tencentSourceLabel(source) {
  if (source === "admin") return "后台配置";
  if (source === "env") return "环境变量 .env";
  return "未配置";
}

function renderTencentSettings(settings) {
  const idSource = settings.tencent_secret_id_source || "none";
  const keySource = settings.tencent_secret_key_source || "none";
  const configured = Boolean(settings.tencent_configured);
  settingTencentStatus.textContent = configured
    ? `当前状态：已配置（SecretId ${tencentSourceLabel(idSource)} · SecretKey ${tencentSourceLabel(keySource)}）`
    : "当前状态：未配置，清痕与识别不可用";
  settingTencentStatus.classList.toggle("is-ok", configured);
  settingTencentStatus.classList.toggle("is-warn", !configured);
  settingTencentIdHint.textContent = settings.tencent_secret_id_masked
    ? `当前 SecretId：${settings.tencent_secret_id_masked}（${tencentSourceLabel(idSource)}）；留空保存表示保持不变。`
    : "尚未配置 SecretId；填写后保存即可立即用于清痕与识别。";
  settingTencentKeyHint.textContent = settings.tencent_secret_key_masked
    ? `当前 SecretKey：${settings.tencent_secret_key_masked}（${tencentSourceLabel(keySource)}）；留空保存表示保持不变。`
    : "尚未配置 SecretKey；仅保存在服务器 data/app_settings.json，不会回显完整密钥。";
}

async function submitSettingsForm(event) {
  event.preventDefault();
  if (settingsForm.dataset.busy === "1") return;
  settingsError.classList.add("hidden");
  const credits = Number(settingSignupCredits.value);
  if (!Number.isInteger(credits) || credits < 0 || credits > 1000000) {
    settingsError.textContent = "注册赠送次数需为 0 到 1000000 的整数";
    settingsError.classList.remove("hidden");
    return;
  }
  const payload = {
    signup_credits: credits,
    faka_purchase_url: settingFakaUrl.value.trim(),
    clear_tencent_credentials: settingTencentClear.checked,
    clean_provider: settingCleanProvider.value,
    question_provider: settingQuestionProvider.value,
    clear_baidu_credentials: settingBaiduClear.checked,
    baidu_enable_detect: settingBaiduDetect.checked,
    baidu_enable_ori: settingBaiduOri.checked,
    tencent_erase_crop: settingTcEraseCrop.checked,
    tencent_erase_deskew: settingTcEraseDeskew.checked,
    tencent_erase_sharpen: settingTcEraseSharpen.checked,
    tencent_erase_color: settingTcEraseColor.checked,
    tencent_q_enable_image_crop: settingTcQImageCrop.checked,
    tencent_q_only_border: settingTcQOnlyBorder.checked,
    tencent_q_use_new_model: settingTcQNewModel.checked,
    tencent_q_allow_cross_column: settingTcQCrossColumn.checked,
    baidu_q_detect_direction: settingBaiduQDetectDirection.checked,
    baidu_q_enhance: settingBaiduQEnhance.checked,
    baidu_q_splice_text: settingBaiduQSpliceText.checked,
    baidu_q_words_type: settingBaiduQWordsType.value,
  };
  if (!payload.clear_tencent_credentials) {
    const tencentId = settingTencentId.value.trim();
    const tencentKey = settingTencentKey.value.trim();
    if (tencentId) payload.tencent_secret_id = tencentId;
    if (tencentKey) payload.tencent_secret_key = tencentKey;
  }
  if (!payload.clear_baidu_credentials) {
    const baiduKey = settingBaiduKey.value.trim();
    const baiduSecret = settingBaiduSecret.value.trim();
    if (baiduKey) payload.baidu_api_key = baiduKey;
    if (baiduSecret) payload.baidu_secret_key = baiduSecret;
  }
  submitSettingsBtn.disabled = true;
  try {
    const data = await apiFetch("/api/admin/settings", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    const saved = data.settings || {};
    settingSignupCredits.value = String(Number(saved.signup_credits ?? credits));
    settingFakaUrl.value = saved.faka_purchase_url || "";
    settingTencentId.value = "";
    settingTencentKey.value = "";
    settingTencentClear.checked = false;
    syncTencentInputs();
    renderTencentSettings(saved);
    settingBaiduKey.value = "";
    settingBaiduSecret.value = "";
    settingBaiduClear.checked = false;
    syncBaiduInputs();
    renderProviderSettings(saved);
    renderBaiduSettings(saved);
    renderProviderParams(saved);
    settingsSavedHint.textContent = `已保存 ${formatDateTime(saved.updated_at)}`;
    statusEl.textContent = "系统设置已保存，立即生效";
  } catch (error) {
    settingsError.textContent = error.message;
    settingsError.classList.remove("hidden");
  } finally {
    submitSettingsBtn.disabled = false;
  }
}

async function loadOverview() {
  try {
    const data = await apiFetch("/api/admin/overview");
    const stats = data.stats || data;
    statUsers.textContent = String(stats.users_total ?? 0);
    statUsersSub.textContent = `管理员 ${stats.users_admin ?? 0} · 启用 ${stats.users_active ?? 0}`;
    statJobs.textContent = String(stats.jobs_total ?? 0);
    statJobsSub.textContent = `已导出 ${stats.jobs_exported ?? 0} · 今日 ${stats.jobs_today ?? 0}`;
    statPages.textContent = String(stats.pages_total ?? 0);
    statQuestions.textContent = String(stats.questions_total ?? 0);
    statStorage.textContent = formatBytes(stats.storage_bytes ?? 0);
  } catch (error) {
    if (!isAuthError(error)) statusEl.textContent = error.message;
  }
}

async function loadUsers() {
  try {
    const data = await apiFetch("/api/admin/users");
    users = data.users || [];
    userCount.textContent = `${users.length} 位`;
    renderUsers();
    keyOwner.dataset.filled = "";
    if (apiKeys.length) renderKeys();
    if (!keyModal.classList.contains("hidden")) fillKeyOwnerOptions();
  } catch (error) {
    if (!isAuthError(error)) statusEl.textContent = error.message;
  }
}

async function loadJobs() {
  try {
    const data = await apiFetch("/api/admin/jobs");
    jobs = data.jobs || [];
    jobCount.textContent = `${jobs.length} 个`;
    renderJobs();
  } catch (error) {
    if (!isAuthError(error)) statusEl.textContent = error.message;
  }
}

function renderUsers() {
  userList.innerHTML = "";
  if (!users.length) {
    const empty = document.createElement("div");
    empty.className = "admin-empty";
    empty.textContent = "暂无用户";
    userList.appendChild(empty);
    return;
  }
  users.forEach((user) => {
    const row = document.createElement("article");
    row.className = "admin-row user-row";
    row.dataset.phone = user.phone;
    const roleClass = user.role === "admin" ? "role-admin" : "role-user";
    const roleLabel = user.role === "admin" ? "管理员" : "普通用户";
    const active = user.active !== false;
    const stateClass = active ? "state-on" : "state-off";
    const stateLabel = active ? "启用" : "已停用";
    const isSelf = currentUser && currentUser.phone === user.phone;
    const creditLabel = user.role === "admin" ? "不限次" : `${Number(user.credits ?? 0)} 次`;
    row.innerHTML = `
      <div class="row-main">
        <strong class="row-title">${escapeHtml(user.username)} <span class="role-badge ${roleClass}">${roleLabel}</span></strong>
        <span class="row-sub">${escapeHtml(maskPhone(user.phone))} · 剩余 ${escapeHtml(creditLabel)} · 创建于 ${formatDate(user.created_at)} · ${user.jobs_count || 0} 个任务</span>
      </div>
      <span class="state-chip ${stateClass}">${stateLabel}</span>
      <div class="row-actions">
        <button type="button" class="row-btn" data-action="toggle" data-phone="${escapeHtml(user.phone)}" ${isSelf ? "disabled" : ""}>${active ? "停用" : "启用"}</button>
        <button type="button" class="row-btn" data-action="edit" data-phone="${escapeHtml(user.phone)}">编辑</button>
        <button type="button" class="row-btn" data-action="credits" data-phone="${escapeHtml(user.phone)}">改次数</button>
        <button type="button" class="row-btn" data-action="reset" data-phone="${escapeHtml(user.phone)}">重置密码</button>
        <button type="button" class="row-btn danger" data-action="delete" data-phone="${escapeHtml(user.phone)}" ${isSelf ? "disabled" : ""}>删除</button>
      </div>
    `;
    userList.appendChild(row);
  });
}

function renderJobs() {
  jobList.innerHTML = "";
  if (!jobs.length) {
    const empty = document.createElement("div");
    empty.className = "admin-empty";
    empty.textContent = "暂无任务";
    jobList.appendChild(empty);
    return;
  }
  jobs.forEach((job) => {
    const row = document.createElement("article");
    row.className = "admin-row job-row";
    let stateClass = "state-clean";
    let stateLabel = "已清痕";
    if (job.has_output) {
      stateClass = "state-done";
      stateLabel = "已导出";
    } else if (job.questions_detected) {
      stateClass = "state-split";
      stateLabel = "已识别题目";
    }
    const preview = job.has_output
      ? `<a class="row-btn" href="/api/admin/jobs/${encodeURIComponent(job.owner_phone)}/${encodeURIComponent(job.job_id)}/preview.pdf" target="_blank" rel="noopener">预览</a>
         <a class="row-btn" href="/api/admin/jobs/${encodeURIComponent(job.owner_phone)}/${encodeURIComponent(job.job_id)}/download.pdf" download="deink.pdf">下载</a>`
      : "";
    row.innerHTML = `
      <div class="row-main">
        <strong class="row-title">${escapeHtml(job.filename || "未命名")}</strong>
        <span class="row-sub">${escapeHtml(job.owner_username || "未知用户")} · ${escapeHtml(maskPhone(job.owner_phone))} · ${formatDateTime(job.created_at)}</span>
      </div>
      <span class="job-meta">${job.pages_count || 0} 页 · ${job.questions_count || 0} 题 · OCR ${job.ocr_calls || 0} 次${job.ocr_failed_calls ? `（失败 ${job.ocr_failed_calls} 次）` : ""}</span>
      <span class="state-chip ${stateClass}">${stateLabel}</span>
      <div class="row-actions">
        ${preview}
        <button type="button" class="row-btn danger" data-action="delete-job" data-phone="${escapeHtml(job.owner_phone)}" data-job="${escapeHtml(job.job_id)}">删除</button>
      </div>
    `;
    jobList.appendChild(row);
  });
}

async function loadKeys() {
  try {
    const data = await apiFetch("/api/admin/api-keys");
    apiKeys = data.keys || [];
    keyCount.textContent = `${apiKeys.length} 个`;
    renderKeys();
    if (!keyOwner.dataset.filled) fillKeyOwnerOptions();
  } catch (error) {
    if (!isAuthError(error)) statusEl.textContent = error.message;
  }
}

function fillKeyOwnerOptions() {
  const previous = keyOwner.value;
  keyOwner.innerHTML = `<option value="">请选择所属用户</option>`;
  const activeUsers = users.filter((user) => user.active !== false);
  activeUsers.forEach((user) => {
    const option = document.createElement("option");
    option.value = user.phone;
    option.textContent = `${user.username} · ${maskPhone(user.phone)}${user.role === "admin" ? "（管理员）" : ""}`;
    keyOwner.appendChild(option);
  });
  if (previous && activeUsers.some((user) => user.phone === previous)) keyOwner.value = previous;
  keyOwner.dataset.filled = "1";
}

function renderKeys() {
  keyList.innerHTML = "";
  if (!apiKeys.length) {
    const empty = document.createElement("div");
    empty.className = "admin-empty";
    empty.textContent = "暂无密钥";
    keyList.appendChild(empty);
    return;
  }
  apiKeys.forEach((key) => {
    const row = document.createElement("article");
    row.className = "admin-row key-row";
    row.dataset.id = key.id;
    const owner = users.find((user) => user.phone === key.owner_phone);
    const ownerLabel = owner ? owner.username : maskPhone(key.owner_phone);
    const scopeClass = key.scope === "admin" ? "role-admin" : "role-user";
    const scopeLabel = key.scope === "admin" ? "全部接口" : "仅任务";
    const active = key.active !== false;
    const expired = key.expires_at && key.expires_at * 1000 < Date.now();
    const stateClass = active && !expired ? "state-on" : "state-off";
    const stateLabel = !active ? "已停用" : expired ? "已过期" : "启用";
    const usedLabel = key.last_used_at ? formatDateTime(key.last_used_at) : "从未使用";
    const expireLabel = !key.expires_at ? "永不过期" : `${formatDate(key.expires_at)} 过期`;
    const dailyLimit = Number(key.daily_limit || 0);
    const usageToday = Number(key.usage_today || 0);
    const limitLabel = dailyLimit > 0 ? `每日限额 ${dailyLimit} 次（今日已用 ${usageToday}）` : `每日不限（今日已用 ${usageToday}）`;
    row.innerHTML = `
      <div class="row-main">
        <strong class="row-title">${escapeHtml(key.name)} <span class="role-badge ${scopeClass}">${scopeLabel}</span></strong>
        <span class="row-sub">${escapeHtml(key.prefix)}… · 所属 ${escapeHtml(ownerLabel)} · ${limitLabel} · 最近使用 ${usedLabel} · ${expireLabel}</span>
      </div>
      <span class="state-chip ${stateClass}">${stateLabel}</span>
      <div class="row-actions">
        <button type="button" class="row-btn" data-action="edit-key" data-id="${escapeHtml(key.id)}">限额</button>
        <button type="button" class="row-btn" data-action="toggle" data-id="${escapeHtml(key.id)}">${active ? "停用" : "启用"}</button>
        <button type="button" class="row-btn danger" data-action="delete-key" data-id="${escapeHtml(key.id)}">删除</button>
      </div>
    `;
    keyList.appendChild(row);
  });
}

function onKeyListClick(event) {
  const button = event.target.closest("button[data-action]");
  if (!button || button.disabled) return;
  const key = apiKeys.find((item) => item.id === button.dataset.id);
  if (!key) return;
  if (button.dataset.action === "edit-key") openKeyModal(key);
  if (button.dataset.action === "toggle") toggleKey(key);
  if (button.dataset.action === "delete-key") confirmDeleteKey(key);
}

function openKeyModal(key = null) {
  keyError.classList.add("hidden");
  keyError.textContent = "";
  const editing = Boolean(key && key.id);
  editingKeyId = editing ? key.id : "";
  keyModalTitle.textContent = editing ? "编辑密钥限额" : "新增外部调用密钥";
  submitKeyBtn.textContent = editing ? "保存" : "生成密钥";
  keyModal.querySelectorAll(".key-create-field").forEach((field) => field.classList.toggle("hidden", editing));
  keyName.value = editing ? key.name || "" : "";
  keyDailyLimit.value = editing && Number(key.daily_limit || 0) > 0 ? String(key.daily_limit) : "";
  keyScope.value = "jobs";
  keyExpires.value = "";
  if (!editing) {
    keyOwner.dataset.filled = "";
    fillKeyOwnerOptions();
    keyOwner.value = currentUser ? currentUser.phone : "";
  }
  keyModal.classList.remove("hidden");
  keyName.focus();
}

async function submitKeyForm(event) {
  event.preventDefault();
  keyError.classList.add("hidden");
  const rawLimit = String(keyDailyLimit.value ?? "").trim();
  const dailyLimit = rawLimit === "" ? 0 : Number(rawLimit);
  if (!Number.isInteger(dailyLimit) || dailyLimit < 0) {
    keyError.textContent = "每日调用上限必须是不小于 0 的整数（0 表示不限）";
    keyError.classList.remove("hidden");
    keyDailyLimit.focus();
    return;
  }
  submitKeyBtn.disabled = true;
  try {
    if (editingKeyId) {
      await apiFetch(`/api/admin/api-keys/${encodeURIComponent(editingKeyId)}`, {
        method: "PATCH",
        body: JSON.stringify({ name: keyName.value.trim(), daily_limit: dailyLimit }),
      });
      closeModal(keyModal);
      await loadKeys();
      statusEl.textContent = dailyLimit > 0 ? `已设置每日限额 ${dailyLimit} 次` : "已取消每日限额";
      return;
    }
    const payload = {
      name: keyName.value.trim(),
      owner_phone: keyOwner.value,
      scope: keyScope.value,
      daily_limit: dailyLimit,
    };
    if (keyExpires.value) payload.expires_days = Number(keyExpires.value);
    const data = await apiFetch("/api/admin/api-keys", { method: "POST", body: JSON.stringify(payload) });
    closeModal(keyModal);
    secretValue.textContent = data.secret;
    secretModal.classList.remove("hidden");
    await loadKeys();
  } catch (error) {
    keyError.textContent = error.message;
    keyError.classList.remove("hidden");
  } finally {
    submitKeyBtn.disabled = false;
  }
}

async function copySecret() {
  const value = secretValue.textContent || "";
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(value);
    } else {
      const range = document.createRange();
      range.selectNodeContents(secretValue);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      document.execCommand("copy");
    }
    copySecretBtn.textContent = "已复制";
    setTimeout(() => {
      copySecretBtn.textContent = "复制";
    }, 1800);
    statusEl.textContent = "密钥已复制";
  } catch (error) {
    statusEl.textContent = "复制失败，请长按密钥手动复制";
  }
}

async function toggleKey(key) {
  const active = key.active === false;
  try {
    await apiFetch(`/api/admin/api-keys/${encodeURIComponent(key.id)}`, {
      method: "PATCH",
      body: JSON.stringify({ active }),
    });
    await loadKeys();
  } catch (error) {
    statusEl.textContent = error.message;
  }
}

function confirmDeleteKey(key) {
  confirmTitle.textContent = "删除密钥";
  confirmText.textContent = `确定删除密钥「${key.name}」吗？删除后使用该密钥的外部调用会立即失效，无法恢复。`;
  confirmAction = async () => {
    try {
      await apiFetch(`/api/admin/api-keys/${encodeURIComponent(key.id)}`, { method: "DELETE" });
      await loadKeys();
      statusEl.textContent = "密钥已删除";
    } catch (error) {
      statusEl.textContent = error.message;
    }
  };
  confirmModal.classList.remove("hidden");
}

function onUserListClick(event) {
  const button = event.target.closest("button[data-action]");
  if (!button || button.disabled) return;
  const phone = button.dataset.phone;
  const user = users.find((item) => item.phone === phone);
  if (!user) return;
  if (button.dataset.action === "toggle") toggleUser(user);
  if (button.dataset.action === "edit") openUserModal(user);
  if (button.dataset.action === "credits") openCreditsModal(user);
  if (button.dataset.action === "reset") openResetModal(user);
  if (button.dataset.action === "delete") confirmDeleteUser(user);
}

function onJobListClick(event) {
  const button = event.target.closest("button[data-action='delete-job']");
  if (!button) return;
  confirmDeleteJob(button.dataset.phone, button.dataset.job);
}

function openUserModal(user = null) {
  modalError.classList.add("hidden");
  modalError.textContent = "";
  editingPhone = user ? user.phone : "";
  userModalTitle.textContent = user ? "编辑用户" : "新增用户";
  newUsername.value = user ? user.username : "";
  newPhone.value = user ? user.phone : "";
  newPhone.readOnly = Boolean(user);
  newPassword.value = "";
  newPassword.required = !user;
  newPassword.placeholder = user ? "留空表示不修改" : "至少 6 位";
  newRole.value = user ? user.role : "user";
  userModal.classList.remove("hidden");
  newUsername.focus();
}

async function submitUserForm(event) {
  event.preventDefault();
  modalError.classList.add("hidden");
  submitUserBtn.disabled = true;
  try {
    let payload;
    let url;
    let method;
    if (editingPhone) {
      payload = {
        username: newUsername.value.trim(),
        role: newRole.value,
      };
      if (newPassword.value) payload.password = newPassword.value;
      url = `/api/admin/users/${encodeURIComponent(editingPhone)}`;
      method = "PATCH";
    } else {
      payload = {
        username: newUsername.value.trim(),
        phone: newPhone.value.trim(),
        password: newPassword.value,
        role: newRole.value,
      };
      url = "/api/admin/users";
      method = "POST";
    }
    await apiFetch(url, { method, body: JSON.stringify(payload) });
    const wasSelf = Boolean(currentUser && editingPhone && currentUser.phone === editingPhone);
    closeModal(userModal);
    await loadUsers();
    await loadOverview();
    if (wasSelf) {
      const me = await fetch("/api/auth/me").then((response) => response.json()).catch(() => null);
      if (me && me.user) {
        currentUser = me.user;
        showSignedIn(currentUser);
        if (currentUser.role !== "admin") showDenied();
      }
    }
  } catch (error) {
    modalError.textContent = error.message;
    modalError.classList.remove("hidden");
  } finally {
    submitUserBtn.disabled = false;
  }
}

function openResetModal(user) {
  resetPhone = user.phone;
  resetError.classList.add("hidden");
  resetError.textContent = "";
  resetPassword.value = "";
  resetTarget.textContent = `为 ${user.username}（${maskPhone(user.phone)}）设置新密码`;
  resetModal.classList.remove("hidden");
  resetPassword.focus();
}

async function submitResetForm(event) {
  event.preventDefault();
  resetError.classList.add("hidden");
  submitResetBtn.disabled = true;
  try {
    await apiFetch(`/api/admin/users/${encodeURIComponent(resetPhone)}`, {
      method: "PATCH",
      body: JSON.stringify({ password: resetPassword.value }),
    });
    closeModal(resetModal);
    statusEl.textContent = "密码已重置";
  } catch (error) {
    resetError.textContent = error.message;
    resetError.classList.remove("hidden");
  } finally {
    submitResetBtn.disabled = false;
  }
}

function generatePassword() {
  const alphabet = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789";
  const bytes = new Uint8Array(12);
  if (window.crypto && window.crypto.getRandomValues) {
    window.crypto.getRandomValues(bytes);
  } else {
    for (let index = 0; index < bytes.length; index += 1) {
      bytes[index] = Math.floor(Math.random() * 256);
    }
  }
  resetPassword.value = Array.from(bytes, (value) => alphabet[value % alphabet.length]).join("");
  resetPassword.focus();
  resetPassword.select();
}

async function toggleUser(user) {
  const active = user.active === false;
  try {
    await apiFetch(`/api/admin/users/${encodeURIComponent(user.phone)}`, {
      method: "PATCH",
      body: JSON.stringify({ active }),
    });
    await loadUsers();
    await loadOverview();
  } catch (error) {
    statusEl.textContent = error.message;
  }
}

function confirmDeleteUser(user) {
  confirmTitle.textContent = "删除用户";
  confirmText.textContent = `确定删除 ${user.username}（${maskPhone(user.phone)}）吗？该用户的账号将无法登录，历史任务不会自动删除。`;
  confirmAction = async () => {
    try {
      await apiFetch(`/api/admin/users/${encodeURIComponent(user.phone)}`, { method: "DELETE" });
      await loadUsers();
      await loadOverview();
      statusEl.textContent = "用户已删除";
    } catch (error) {
      statusEl.textContent = error.message;
    }
  };
  confirmModal.classList.remove("hidden");
}

function confirmDeleteJob(phone, jobId) {
  confirmTitle.textContent = "删除任务";
  confirmText.textContent = "确定删除这个任务及其全部生成文件吗？删除后无法恢复。";
  confirmAction = async () => {
    try {
      await apiFetch(`/api/admin/jobs/${encodeURIComponent(phone)}/${encodeURIComponent(jobId)}`, { method: "DELETE" });
      await loadJobs();
      await loadOverview();
      statusEl.textContent = "任务已删除";
    } catch (error) {
      statusEl.textContent = error.message;
    }
  };
  confirmModal.classList.remove("hidden");
}

function openCreditsModal(user) {
  creditsPhone = user.phone;
  const currentText = user.role === "admin" ? "管理员不限次" : `${Number(user.credits ?? 0)} 次`;
  creditsTarget.textContent = `为 ${user.username}（${maskPhone(user.phone)}）调整次数，当前 ${currentText}`;
  creditsMode.value = "set";
  creditsAmount.value = String(Number(user.credits ?? 0));
  creditsReason.value = "";
  creditsError.textContent = "";
  creditsError.classList.add("hidden");
  creditsModal.classList.remove("hidden");
  creditsAmount.focus();
  creditsAmount.select();
}

async function submitCreditsForm(event) {
  event.preventDefault();
  creditsError.classList.add("hidden");
  const amount = Number(creditsAmount.value);
  if (!Number.isInteger(amount) || amount < 0) {
    creditsError.textContent = "请输入不小于 0 的整数次数";
    creditsError.classList.remove("hidden");
    return;
  }
  if (creditsMode.value !== "set" && amount <= 0) {
    creditsError.textContent = "增加或扣除的次数必须大于 0";
    creditsError.classList.remove("hidden");
    return;
  }
  submitCreditsBtn.disabled = true;
  try {
    const data = await apiFetch(`/api/admin/users/${encodeURIComponent(creditsPhone)}/credits`, {
      method: "POST",
      body: JSON.stringify({
        mode: creditsMode.value,
        amount,
        reason: creditsReason.value.trim(),
      }),
    });
    closeModal(creditsModal);
    await loadUsers();
    const updated = data.user || {};
    statusEl.textContent = `已调整 ${updated.username || "用户"} 的次数，当前 ${Number(updated.credits ?? 0)} 次`;
  } catch (error) {
    creditsError.textContent = error.message;
    creditsError.classList.remove("hidden");
  } finally {
    submitCreditsBtn.disabled = false;
  }
}

async function loadRedeemCodes() {
  try {
    const data = await apiFetch("/api/admin/redeem-codes");
    redeemCodes = data.codes || [];
    codeCount.textContent = `${redeemCodes.length} 张`;
    renderRedeemCodes();
  } catch (error) {
    if (!isAuthError(error)) statusEl.textContent = error.message;
  }
}

function renderRedeemCodes() {
  codeList.innerHTML = "";
  if (!redeemCodes.length) {
    const empty = document.createElement("div");
    empty.className = "admin-empty";
    empty.textContent = "暂无卡密，点击「生成卡密」批量创建";
    codeList.appendChild(empty);
    return;
  }
  redeemCodes.forEach((item) => {
    const row = document.createElement("article");
    row.className = "admin-row code-row";
    const unused = !item.used_by;
    const usage = unused
      ? "未使用"
      : `已由 ${maskPhone(item.used_by)} 于 ${formatDateTime(item.used_at)} 兑换`;
    row.innerHTML = `
      <div class="row-main">
        <strong class="row-title code-value">${escapeHtml(item.code)}</strong>
        <span class="row-sub">${Number(item.credits || 0)} 次 · 批次 ${escapeHtml(item.batch || "-")} · 生成 ${formatDateTime(item.created_at)} · ${escapeHtml(usage)}</span>
      </div>
      <span class="state-chip ${unused ? "state-clean" : "state-off"}">${unused ? "未使用" : "已使用"}</span>
      <div class="row-actions">
        <button type="button" class="row-btn" data-copy-code="${escapeHtml(item.code)}">复制</button>
      </div>
    `;
    codeList.appendChild(row);
  });
}

async function onCodeListClick(event) {
  const button = event.target.closest("button[data-copy-code]");
  if (!button) return;
  const code = button.dataset.copyCode || "";
  try {
    await navigator.clipboard.writeText(code);
    statusEl.textContent = `已复制卡密 ${code}`;
  } catch (error) {
    statusEl.textContent = "复制失败，请手动选择卡密复制";
  }
}

function openCodeModal() {
  codeError.textContent = "";
  codeError.classList.add("hidden");
  codeCountInput.value = "10";
  codeCreditsInput.value = "10";
  codePrefixInput.value = "DINK";
  codeModal.classList.remove("hidden");
  codeCountInput.focus();
  codeCountInput.select();
}

async function submitCodeForm(event) {
  event.preventDefault();
  codeError.classList.add("hidden");
  const count = Number(codeCountInput.value);
  const credits = Number(codeCreditsInput.value);
  if (!Number.isInteger(count) || count < 1 || count > 200) {
    codeError.textContent = "生成数量需在 1 到 200 之间";
    codeError.classList.remove("hidden");
    return;
  }
  if (!Number.isInteger(credits) || credits < 1 || credits > 100000) {
    codeError.textContent = "每张次数需在 1 到 100000 之间";
    codeError.classList.remove("hidden");
    return;
  }
  submitCodeBtn.disabled = true;
  try {
    const data = await apiFetch("/api/admin/redeem-codes", {
      method: "POST",
      body: JSON.stringify({
        count,
        credits,
        prefix: codePrefixInput.value.trim() || "DINK",
      }),
    });
    closeModal(codeModal);
    codesResultNote.textContent = `已生成 ${data.count} 张卡密（批次 ${data.batch}，每张 ${data.credits} 次）。复制或导出后上传到发卡网商品库存。`;
    codesResultText.value = (data.codes || []).join("\n");
    codesResultModal.classList.remove("hidden");
    statusEl.textContent = `已生成 ${data.count} 张卡密`;
    await loadRedeemCodes();
  } catch (error) {
    codeError.textContent = error.message;
    codeError.classList.remove("hidden");
  } finally {
    submitCodeBtn.disabled = false;
  }
}

async function copyCodesResult() {
  const text = codesResultText.value || "";
  if (!text) return;
  try {
    await navigator.clipboard.writeText(text);
    statusEl.textContent = "已复制全部卡密";
  } catch (error) {
    codesResultText.focus();
    codesResultText.select();
    statusEl.textContent = "请手动复制文本框中的卡密";
  }
}

function exportCodesCsv() {
  if (!redeemCodes.length) {
    statusEl.textContent = "暂无可导出的卡密";
    return;
  }
  const quote = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
  const header = ["卡密", "次数", "批次", "生成时间", "状态", "使用者", "使用时间"].map(quote).join(",");
  const lines = redeemCodes.map((item) => [
    item.code,
    item.credits,
    item.batch,
    formatDateTime(item.created_at),
    item.used_by ? "已使用" : "未使用",
    item.used_by || "",
    item.used_at ? formatDateTime(item.used_at) : "",
  ].map(quote).join(","));
  const blob = new Blob([`\ufeff${header}\n${lines.join("\n")}\n`], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `deink-redeem-codes-${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
  statusEl.textContent = `已导出 ${redeemCodes.length} 张卡密`;
}

function closeModal(modal) {
  modal.classList.add("hidden");
  if (modal === userModal) editingPhone = "";
  if (modal === creditsModal) creditsPhone = "";
  if (modal === confirmModal) confirmAction = null;
}

function formatDate(timestamp) {
  if (!timestamp) return "未知";
  const date = new Date(Number(timestamp) * 1000);
  const pad = (value) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

function formatDateTime(timestamp) {
  if (!timestamp) return "未知时间";
  const date = new Date(Number(timestamp) * 1000);
  const pad = (value) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function formatBytes(bytes) {
  const value = Number(bytes) || 0;
  if (value < 1024) return `${value} B`;
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`;
  if (value < 1024 * 1024 * 1024) return `${(value / 1024 / 1024).toFixed(1)} MB`;
  return `${(value / 1024 / 1024 / 1024).toFixed(2)} GB`;
}

function maskPhone(phone) {
  const value = String(phone || "");
  if (value.length < 7) return value;
  return `${value.slice(0, 3)}****${value.slice(-4)}`;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character]);
}
