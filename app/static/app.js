let currentJob = null;
let showOriginalPages = false;
let questions = [];
let currentSelectPage = 1;
let currentAdjustPage = 1;
let printRegions = [];
let activeRegionId = null;
let dragState = null;
let currentPdfUrl = "";
let currentDownloadUrl = "";
let currentStep = "clean";
let addingQuestion = false;
let newQuestionDrag = null;
let currentUser = null;
let creditsSummary = null;
const selected = new Set();
let publicConfig = {
  signup_credits: 10,
  job_retention_days: 7,
  needs_setup: false,
};
let creditsResumePending = false;
let authEpoch = 0;
let creditsRequestSeq = 0;
const JOB_STEP_PREFIX = "deink:job-step:";
const VALID_JOB_STEPS = ["clean", "select", "adjust", "preview", "download"];

const loginPanel = document.querySelector("#loginPanel");
const loginForm = document.querySelector("#loginForm");
const phoneInput = document.querySelector("#phoneInput");
const passwordInput = document.querySelector("#passwordInput");
const loginTabBtn = document.querySelector("#loginTabBtn");
const registerTabBtn = document.querySelector("#registerTabBtn");
const registerForm = document.querySelector("#registerForm");
const registerUsername = document.querySelector("#registerUsername");
const registerPhone = document.querySelector("#registerPhone");
const registerPassword = document.querySelector("#registerPassword");
const registerConfirm = document.querySelector("#registerConfirm");
const registerSubmitLabel = document.querySelector("#registerSubmitLabel");
const signupTip = document.querySelector("#signupTip");
const setupForm = document.querySelector("#setupForm");
const setupUsername = document.querySelector("#setupUsername");
const setupPhone = document.querySelector("#setupPhone");
const setupPassword = document.querySelector("#setupPassword");
const setupConfirm = document.querySelector("#setupConfirm");
const userBar = document.querySelector("#userBar");
const currentUserEl = document.querySelector("#currentUser");
const creditsBtn = document.querySelector("#creditsBtn");
const creditsBadge = document.querySelector("#creditsBadge");
const creditsHomeText = document.querySelector("#creditsHomeText");
const openCreditsBtn = document.querySelector("#openCreditsBtn");
const creditsOverlay = document.querySelector("#creditsOverlay");
const creditsModalBalance = document.querySelector("#creditsModalBalance");
const fakaPurchaseLink = document.querySelector("#fakaPurchaseLink");
const fakaPurchaseMissing = document.querySelector("#fakaPurchaseMissing");
const redeemForm = document.querySelector("#redeemForm");
const redeemInput = document.querySelector("#redeemInput");
const creditsMessage = document.querySelector("#creditsMessage");
const creditLogs = document.querySelector("#creditLogs");
const closeCreditsBtn = document.querySelector("#closeCreditsBtn");
const doneCreditsBtn = document.querySelector("#doneCreditsBtn");
const creditsResumeBtn = document.querySelector("#creditsResumeBtn");
const confirmOverlay = document.querySelector("#confirmOverlay");
const confirmTitle = document.querySelector("#confirmTitle");
const confirmMessage = document.querySelector("#confirmMessage");
const confirmIcon = document.querySelector("#confirmIcon");
const confirmOkBtn = document.querySelector("#confirmOkBtn");
const confirmCancelBtn = document.querySelector("#confirmCancelBtn");
const adminLink = document.querySelector("#adminLink");
const homeBtn = document.querySelector("#homeBtn");
const uploadCard = document.querySelector("#uploadCard");
const uploadForm = document.querySelector("#uploadForm");
const fileInput = document.querySelector("#fileInput");
const fileSummary = document.querySelector("#fileSummary");
const uploadEstimate = document.querySelector("#uploadEstimate");
const uploadEngineHint = document.querySelector("#uploadEngineHint");
const uploadFeedback = document.querySelector("#uploadFeedback");
const continueCard = document.querySelector("#continueCard");
const continueStage = document.querySelector("#continueStage");
const continueSummary = document.querySelector("#continueSummary");
const continueJobBtn = document.querySelector("#continueJobBtn");
const discardJobBtn = document.querySelector("#discardJobBtn");
const historyCard = document.querySelector("#historyCard");
const historyList = document.querySelector("#historyList");
const historyRetentionTip = document.querySelector("#historyRetentionTip");
const refreshHistoryBtn = document.querySelector("#refreshHistoryBtn");
const logoutBtn = document.querySelector("#logoutBtn");
const cleanFeedback = document.querySelector("#cleanFeedback");
const selectFeedback = document.querySelector("#selectFeedback");
const selectOverview = document.querySelector("#selectOverview");
const adjustFeedback = document.querySelector("#adjustFeedback");
const previewFeedback = document.querySelector("#previewFeedback");
const downloadFeedback = document.querySelector("#downloadFeedback");
const cleanTip = document.querySelector("#cleanTip");
const previewOpenPdfLink = document.querySelector("#previewOpenPdfLink");
const downloadModifySelectionBtn = document.querySelector("#downloadModifySelectionBtn");
const downloadRedetectBtn = document.querySelector("#downloadRedetectBtn");
const statusEl = document.querySelector("#status");
const workspace = document.querySelector("#workspace");
const cleanPanel = document.querySelector("#cleanPanel");
const selectPanel = document.querySelector("#selectPanel");
const adjustPanel = document.querySelector("#adjustPanel");
const previewPanel = document.querySelector("#previewPanel");
const downloadPanel = document.querySelector("#downloadPanel");
const cleanPages = document.querySelector("#cleanPages");
const selectPages = document.querySelector("#selectPages");
const adjustPages = document.querySelector("#adjustPages");
const questionChips = document.querySelector("#questionChips");
const selectPageTabs = document.querySelector("#selectPageTabs");
const adjustPageTabs = document.querySelector("#adjustPageTabs");
const cleanCount = document.querySelector("#cleanCount");
const selectCount = document.querySelector("#selectCount");
const cleanUsage = document.querySelector("#cleanUsage");
const selectUsage = document.querySelector("#selectUsage");
const selectFullExportBtn = document.querySelector("#selectFullExportBtn");
const addQuestionBtn = document.querySelector("#addQuestionBtn");
const mergeQuestionsBtn = document.querySelector("#mergeQuestionsBtn");
const deleteQuestionsBtn = document.querySelector("#deleteQuestionsBtn");
const selectEditHint = document.querySelector("#selectEditHint");
const activeLabelEl = document.querySelector("#activeLabel");
const fullExportBtn = document.querySelector("#fullExportBtn");
const chooseQuestionsBtn = document.querySelector("#chooseQuestionsBtn");
const compareOriginalBtn = document.querySelector("#compareOriginalBtn");
const selectAllBtn = document.querySelector("#selectAll");
const clearAllBtn = document.querySelector("#clearAll");
const nextAdjustBtn = document.querySelector("#nextAdjustBtn");
const nextAdjustLabel = nextAdjustBtn.querySelector("span");
const mergeBtn = document.querySelector("#mergeBtn");
const resetBtn = document.querySelector("#resetBtn");
const regionExportBtn = document.querySelector("#regionExportBtn");
const pdfPreview = document.querySelector("#pdfPreview");
const goDownloadBtn = document.querySelector("#goDownloadBtn");
const openPdfLink = document.querySelector("#openPdfLink");
const downloadLink = document.querySelector("#downloadLink");
const imageDownloadList = document.querySelector("#imageDownloadList");
const backAdjustBtn = document.querySelector("#backAdjustBtn");
const backAdjustLabel = backAdjustBtn.querySelector("span");
const backPreviewBtn = document.querySelector("#backPreviewBtn");
const busyOverlay = document.querySelector("#busyOverlay");
const busyText = document.querySelector("#busyText");
const busySub = document.querySelector("#busySub");
const toastHost = document.querySelector("#toastHost");
const eraseOverlay = document.querySelector("#eraseOverlay");
const eraseCanvas = document.querySelector("#eraseCanvas");
const erasePageLabel = document.querySelector("#erasePageLabel");
const eraseSizeButtons = document.querySelectorAll(".erase-size-btn");
const eraseUndoBtn = document.querySelector("#eraseUndoBtn");
const eraseClearBtn = document.querySelector("#eraseClearBtn");
const saveEraseBtn = document.querySelector("#saveEraseBtn");
const eraseStage = document.querySelector("#eraseStage");
const eraseZoomOutBtn = document.querySelector("#eraseZoomOutBtn");
const eraseZoomInBtn = document.querySelector("#eraseZoomInBtn");
const eraseZoomResetBtn = document.querySelector("#eraseZoomResetBtn");
const erasePanBtn = document.querySelector("#erasePanBtn");
let eraseState = null;

compareOriginalBtn.addEventListener("click", () => {
  showOriginalPages = !showOriginalPages;
  renderCleanStep();
});

setupForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (setupPassword.value !== setupConfirm.value) {
    notify("两次输入的密码不一致", { tone: "error", panel: null });
    setupConfirm.focus();
    return;
  }
  if (setupPassword.value.length < 6) {
    notify("密码至少 6 位", { tone: "error", panel: null });
    setupPassword.focus();
    return;
  }
  const button = setupForm.querySelector("button[type=submit]");
  button.disabled = true;
  setProcessing(true, "创建管理员中", "正在初始化系统管理员账号");
  try {
    const response = await fetch("/api/auth/setup", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: setupUsername.value.trim(),
        phone: setupPhone.value,
        password: setupPassword.value,
        confirm_password: setupConfirm.value,
      }),
    });
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "创建管理员失败");
    publicConfig.needs_setup = false;
    setupPassword.value = "";
    setupConfirm.value = "";
    loginPanel.classList.remove("is-setup");
    setupForm.classList.add("hidden");
    showAuthenticated(data.user);
    notify("管理员已创建，可点击右上角「后台」进入管理后台", { tone: "ok", panel: null });
  } catch (error) {
    notify(error.message, { tone: "error", panel: null });
    if (/已完成初始化/.test(error.message)) {
      publicConfig.needs_setup = false;
      await loadPublicConfig();
      showLogin("已完成初始化，请直接登录");
    }
  } finally {
    button.disabled = false;
    setProcessing(false);
  }
});

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  setLoginBusy(true);
  try {
    const response = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        phone: phoneInput.value,
        password: passwordInput.value,
      }),
    });
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "登录失败");
    passwordInput.value = "";
    showAuthenticated(data.user);
  } catch (error) {
    notify(error.message, { tone: "error", panel: null });
  } finally {
    setLoginBusy(false);
  }
});

loginTabBtn.addEventListener("click", () => setAuthMode("login"));
registerTabBtn.addEventListener("click", () => setAuthMode("register"));
registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (registerPassword.value !== registerConfirm.value) {
    notify("两次输入的密码不一致", { tone: "error", panel: null });
    registerConfirm.focus();
    return;
  }
  setLoginBusy(true);
  try {
    const response = await fetch("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: registerUsername.value.trim(),
        phone: registerPhone.value.trim(),
        password: registerPassword.value,
        confirm_password: registerConfirm.value,
      }),
    });
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "注册失败");
    registerPassword.value = "";
    registerConfirm.value = "";
    showAuthenticated(data.user);
    notify(`注册成功，已赠送 ${data.user?.credits ?? 10} 次清痕与识别`, { tone: "ok", panel: null });
  } catch (error) {
    notify(error.message, { tone: "error", panel: null });
  } finally {
    setLoginBusy(false);
  }
});
creditsBtn.addEventListener("click", () => openCreditsModal());
openCreditsBtn.addEventListener("click", () => openCreditsModal());
if (creditsResumeBtn) creditsResumeBtn.addEventListener("click", resumeUploadAfterCredits);
closeCreditsBtn.addEventListener("click", closeCreditsModal);
doneCreditsBtn.addEventListener("click", closeCreditsModal);
creditsOverlay.addEventListener("click", (event) => {
  if (event.target === creditsOverlay) closeCreditsModal();
});
confirmOkBtn.addEventListener("click", () => settleConfirm(true));
confirmCancelBtn.addEventListener("click", () => settleConfirm(false));
confirmOverlay.addEventListener("click", (event) => {
  if (event.target === confirmOverlay) settleConfirm(false);
});
document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;
  if (!confirmOverlay.classList.contains("hidden")) {
    event.preventDefault();
    settleConfirm(false);
    return;
  }
  if (!creditsOverlay.classList.contains("hidden")) closeCreditsModal();
});
redeemForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  creditsMessage.classList.add("hidden");
  try {
    const response = await authFetch("/api/credits/redeem", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: redeemInput.value.trim() }),
    });
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "兑换失败");
    redeemInput.value = "";
    creditsMessage.textContent = data.message || `兑换成功，当前剩余 ${data.credits} 次`;
    creditsMessage.classList.remove("hidden", "is-error");
    await refreshCredits();
    if (creditsResumePending && fileInput.files.length) {
      creditsMessage.textContent += " 可点击「继续上传原文件」。";
    }
    updateCreditsResumeButton();
  } catch (error) {
    creditsMessage.textContent = error.message;
    creditsMessage.classList.remove("hidden");
    creditsMessage.classList.add("is-error");
  }
});
homeBtn.addEventListener("click", () => showHome());
if (continueJobBtn) continueJobBtn.addEventListener("click", resumeCurrentJob);
if (discardJobBtn) discardJobBtn.addEventListener("click", discardCurrentJob);
refreshHistoryBtn.addEventListener("click", loadHistory);
logoutBtn.addEventListener("click", logout);
fileInput.addEventListener("change", updateFileSummary);

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!fileInput.files.length) return;
  const unlimited = Boolean(creditsSummary?.unlimited) || currentUser?.role === "admin";
  const balance = Number(creditsSummary?.credits);
  if (!unlimited && creditsSummary && Number.isFinite(balance) && balance <= 0) {
    creditsResumePending = true;
    notify("可用次数不足，请先购买或兑换次数，兑换后可继续上传原文件", { tone: "error", panel: "upload" });
    openCreditsModal({ resumeUpload: true });
    return;
  }

  setBusy(true, "上传并清痕中", `正在上传文件并调用${cleanEngineName()}清痕，成功页按 1 次扣减`);
  const form = new FormData();
  for (const file of fileInput.files) form.append("files", file);

  try {
    const response = await authFetch("/api/jobs", { method: "POST", body: form });
    const data = await readJson(response);
    if (response.status === 402) {
      const error = new Error(data.detail || "可用次数不足");
      error.status = 402;
      throw error;
    }
    if (!response.ok) throw new Error(data.detail || "清痕失败");
    creditsResumePending = false;
    fileInput.value = "";
    updateFileSummary();
    loadJob(data, { fromUpload: true });
    loadHistory();
    refreshCredits();
  } catch (error) {
    if (error.status === 402) {
      creditsResumePending = true;
      updateCreditsResumeButton();
      notify(`${error.message}；兑换后可继续上传原文件`, { tone: "error", panel: "upload" });
      openCreditsModal({ resumeUpload: true });
    } else {
      notify(error.message, { tone: "error", panel: "upload" });
    }
  } finally {
    setBusy(false);
  }
});

document.querySelectorAll("[data-step]").forEach((button) => {
  button.addEventListener("click", () => setStep(button.dataset.step));
});

fullExportBtn.addEventListener("click", () => exportPdf([]));
chooseQuestionsBtn.addEventListener("click", detectQuestionsIfNeeded);
if (selectFullExportBtn) selectFullExportBtn.addEventListener("click", () => exportPdf([]));
if (addQuestionBtn) addQuestionBtn.addEventListener("click", toggleAddQuestionMode);
if (mergeQuestionsBtn) mergeQuestionsBtn.addEventListener("click", mergeSelectedQuestions);
if (deleteQuestionsBtn) deleteQuestionsBtn.addEventListener("click", deleteSelectedQuestions);
selectAllBtn.addEventListener("click", () => {
  pageQuestions(currentSelectPage).forEach((question) => selected.add(question.id));
  renderSelectStep();
});
clearAllBtn.addEventListener("click", () => {
  pageQuestions(currentSelectPage).forEach((question) => selected.delete(question.id));
  renderSelectStep();
});
nextAdjustBtn.addEventListener("click", () => {
  if (!selected.size) {
    notify("请选择题目", { tone: "error", panel: "select" });
    return;
  }
  buildPrintRegions();
  currentAdjustPage = printRegions[0]?.page || currentSelectPage;
  setStep("adjust");
});
mergeBtn.addEventListener("click", mergeCurrentPageRegions);
resetBtn.addEventListener("click", async () => {
  if (!selected.size && !printRegions.length) return;
  const confirmed = await showConfirm({
    title: "重置调整范围？",
    icon: "#i-rotate",
    message: "将丢弃手动移动、缩放和合并后的调整，按当前已选题目重新生成范围。",
    confirmLabel: "重置",
    cancelLabel: "取消",
  });
  if (!confirmed) return;
  buildPrintRegions();
  currentAdjustPage = printRegions[0]?.page || currentAdjustPage;
  renderAdjustStep();
  notify("已按当前已选题目重置调整范围", { tone: "ok", panel: "adjust" });
});
regionExportBtn.addEventListener("click", () => {
  if (!printRegions.length) {
    notify("请先选择题目", { tone: "error", panel: "adjust" });
    return;
  }
  exportPdf(exportRegions());
});
if (downloadModifySelectionBtn) {
  downloadModifySelectionBtn.addEventListener("click", () => {
    if (!currentJob) return;
    if (hasSelectContent()) {
      setStep("select");
      showPanelFeedback("已进入选题页，可修改题目选择后重新生成预览。", "info", "select");
    } else {
      detectQuestionsIfNeeded();
    }
  });
}
if (downloadRedetectBtn) {
  downloadRedetectBtn.addEventListener("click", () => {
    if (!currentJob) return;
    detectQuestionsIfNeeded({ force: true });
  });
}
backAdjustBtn.addEventListener("click", () => setStep(printRegions.length ? "adjust" : "clean"));
goDownloadBtn.addEventListener("click", () => {
  if (currentPdfUrl) setStep("download");
});
backPreviewBtn.addEventListener("click", () => setStep("preview"));

eraseSizeButtons.forEach((button) => {
  button.addEventListener("click", () => {
    if (!eraseState) return;
    eraseState.brushSize = Number(button.dataset.size) || 52;
    setEraseMode("brush");
    syncEraseSizeButtons();
  });
});
eraseUndoBtn.addEventListener("click", undoEraseStroke);
eraseClearBtn.addEventListener("click", clearEraseStrokes);
saveEraseBtn.addEventListener("click", submitManualErase);
eraseZoomOutBtn.addEventListener("click", () => {
  if (eraseState) setEraseZoom(eraseState.zoom - ERASE_ZOOM_STEP);
});
eraseZoomInBtn.addEventListener("click", () => {
  if (eraseState) setEraseZoom(eraseState.zoom + ERASE_ZOOM_STEP);
});
eraseZoomResetBtn.addEventListener("click", resetEraseView);
erasePanBtn.addEventListener("click", () => {
  if (!eraseState) return;
  setEraseMode(eraseState.mode === "pan" ? "brush" : "pan");
});
eraseStage.addEventListener("wheel", onEraseWheel, { passive: false });
document.querySelector("#cancelEraseBtn").addEventListener("click", closeEraseModal);
document.querySelector("#closeEraseBtn").addEventListener("click", closeEraseModal);
eraseOverlay.addEventListener("click", (event) => {
  if (event.target === eraseOverlay) closeEraseModal();
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && eraseState) closeEraseModal();
});
eraseCanvas.addEventListener("pointerdown", onErasePointerDown);
eraseCanvas.addEventListener("pointermove", onErasePointerMove);
eraseCanvas.addEventListener("pointerup", onErasePointerUp);
eraseCanvas.addEventListener("pointercancel", onErasePointerUp);

loadPublicConfig().then(() => checkAuth());

async function loadPublicConfig() {
  try {
    const response = await fetch("/api/public-config");
    if (!response.ok) return;
    const data = await readJson(response);
    publicConfig = { ...publicConfig, ...data };
    applyPublicConfig();
  } catch (error) {
    applyPublicConfig();
  }
}

/* 前台不暴露具体云厂商名称，统一用「云端」描述 */
const CLOUD_ENGINE_LABEL = "云端";

function cleanEngineName() {
  return CLOUD_ENGINE_LABEL;
}

function questionEngineName() {
  return CLOUD_ENGINE_LABEL;
}

function enginePairLabel() {
  return CLOUD_ENGINE_LABEL;
}

function applyPublicConfig() {
  const credits = Number(publicConfig.signup_credits ?? 10);
  if (registerSubmitLabel) registerSubmitLabel.textContent = `注册并领取 ${credits} 次`;
  if (signupTip) {
    signupTip.textContent = `新用户注册赠送 ${credits} 次清痕与识别（清痕、识别共用，按成功页数扣次，失败不扣）。`;
  }
  if (cleanTip) {
    cleanTip.textContent = `不需要挑题：直接点「整卷预览打印」，不调用${questionEngineName()}切题识别、不消耗识别额度。只打印部分题目时再点「按题选择」，识别前会提示调用页数。有残留笔迹可在每页标题处手动擦除。`;
  }
  if (uploadEngineHint) {
    uploadEngineHint.textContent = "清痕与切题由云端引擎处理 · 按成功页扣次，失败退回";
  }
  if (historyRetentionTip) {
    const days = retentionDays();
    historyRetentionTip.textContent = days > 0
      ? `历史记录保留 ${days} 天（从最近一次处理时间算起），点击记录可回到上次所在步骤继续处理。`
      : "历史记录长期保留，点击记录可回到上次所在步骤继续处理。";
  }
  updateFileSummary();
}


function showToast(message, tone = "info", duration = 2600) {
  if (!toastHost || !message) return;
  const toast = document.createElement("div");
  toast.className = `toast${tone === "error" ? " is-error" : tone === "ok" ? " is-ok" : ""}`;
  toast.textContent = message;
  toastHost.appendChild(toast);
  while (toastHost.children.length > 3) toastHost.firstElementChild?.remove();
  window.setTimeout(() => {
    toast.classList.add("is-leaving");
    window.setTimeout(() => toast.remove(), 220);
  }, Math.max(1200, duration));
}

function panelFeedbackElement(panel) {
  const map = {
    upload: uploadFeedback,
    clean: cleanFeedback,
    select: selectFeedback,
    adjust: adjustFeedback,
    preview: previewFeedback,
    download: downloadFeedback,
  };
  return map[panel] || null;
}

function showPanelFeedback(message, tone = "info", panel = null) {
  const key = panel || (workspace.classList.contains("hidden") ? "upload" : currentStep);
  const element = panelFeedbackElement(key);
  if (!element) return;
  window.clearTimeout(element.hideTimer);
  if (!message) {
    element.classList.add("hidden");
    element.textContent = "";
    return;
  }
  element.textContent = message;
  element.classList.remove("hidden", "is-error", "is-ok", "is-warning");
  if (tone === "error" || tone === "ok" || tone === "warning") element.classList.add(`is-${tone}`);
  element.hideTimer = window.setTimeout(() => {
    element.classList.add("hidden");
  }, 9000);
}

function notify(message, options = {}) {
  const { tone = "info", panel = null, toast = true } = options;
  statusEl.textContent = message;
  if (toast) showToast(message, tone);
  if (panel) showPanelFeedback(message, tone, panel);
}

function retentionDays() {
  const days = Number(publicConfig.job_retention_days);
  return Number.isFinite(days) ? days : 7;
}

function retentionText(job) {
  const days = retentionDays();
  if (days <= 0) return "长期保留";
  const base = Number(job.updated_at || job.created_at || 0);
  if (!base) return `保留 ${days} 天`;
  return `保留至 ${formatTime(base + days * 86400, { short: true })}`;
}

function readJobStep(jobId) {
  if (!jobId) return null;
  try {
    const value = localStorage.getItem(`${JOB_STEP_PREFIX}${jobId}`);
    return VALID_JOB_STEPS.includes(value) ? value : null;
  } catch (error) {
    return null;
  }
}

function saveJobStep(step) {
  if (!currentJob?.job_id || !VALID_JOB_STEPS.includes(step)) return;
  try {
    localStorage.setItem(`${JOB_STEP_PREFIX}${currentJob.job_id}`, step);
  } catch (error) {
    // localStorage 不可用时仅保留本次会话状态
  }
}

function jobStageKey(job) {
  const stored = readJobStep(job?.job_id);
  if (job?.has_output || stored === "download" || stored === "preview") return "download";
  if (stored === "adjust") return "adjust";
  if (job?.questions_detected || Number(job?.questions_count || 0) > 0 || stored === "select") return "select";
  return "clean";
}

function inferStepFromJob(job) {
  if (job?.last_export?.regions?.length) return "adjust";
  if (job?.questions_detected || Number(job?.questions_count || 0) > 0 || (job?.questions || []).length) return "select";
  return "clean";
}

function resolveHistoryStep(job) {
  const stored = readJobStep(job?.job_id);
  const desired = stored || inferStepFromJob(job);
  let step = desired;
  if (step === "preview" || step === "download") {
    step = printRegions.length ? "adjust" : hasSelectContent() ? "select" : "clean";
  } else if (step === "adjust" && !printRegions.length) {
    step = hasSelectContent() ? "select" : "clean";
  } else if (step === "select" && !hasSelectContent()) {
    step = "clean";
  }
  return step;
}

function captureScrollAnchor(element) {
  if (!element) return null;
  const rect = element.getBoundingClientRect();
  if (rect.height <= 0 || rect.bottom <= 0 || rect.top >= window.innerHeight) return null;
  return { top: rect.top };
}

function restoreScrollAnchor(element, anchor) {
  if (!element || !anchor) return;
  const delta = element.getBoundingClientRect().top - anchor.top;
  if (Math.abs(delta) > 1) window.scrollBy(0, delta);
}

async function checkAuth() {

  try {
    const response = await fetch("/api/auth/me");
    if (!response.ok) throw new Error("not authenticated");
    const data = await readJson(response);
    showAuthenticated(data.user);
  } catch (error) {
    showLogin("请登录");
  }
}

function setAuthMode(mode) {
  if (publicConfig.needs_setup) {
    showSetup();
    return;
  }
  const register = mode === "register";
  loginPanel.classList.remove("is-setup");
  if (setupForm) setupForm.classList.add("hidden");
  loginPanel.classList.toggle("is-register", register);
  loginForm.classList.toggle("hidden", register);
  registerForm.classList.toggle("hidden", !register);
  loginTabBtn.classList.toggle("active", !register);
  loginTabBtn.setAttribute("aria-selected", String(!register));
  registerTabBtn.classList.toggle("active", register);
  registerTabBtn.setAttribute("aria-selected", String(register));
  if (register) registerUsername.focus();
  else phoneInput.focus();
}

function updateCreditsDisplay(summary) {
  if (!summary) return;
  const unlimited = Boolean(summary.unlimited) || currentUser?.role === "admin";
  creditsBadge.textContent = unlimited ? "不限次" : `剩余 ${Number(summary.credits ?? 0)} 次`;
  if (creditsHomeText) creditsHomeText.textContent = unlimited ? "管理员不限次" : `${Number(summary.credits ?? 0)} 次可用`;
  if (creditsModalBalance) creditsModalBalance.textContent = unlimited ? "管理员不限次" : `${Number(summary.credits ?? 0)} 次`;
  updateFileSummary();
  updateCreditsResumeButton();
}

function renderCreditLogs(logs) {
  if (!creditLogs) return;
  creditLogs.innerHTML = "";
  if (!logs || !logs.length) {
    const empty = document.createElement("p");
    empty.className = "credits-empty";
    empty.textContent = "暂无次数记录";
    creditLogs.appendChild(empty);
    return;
  }
  const actionLabels = {
    signup: "注册赠送",
    reserve: "预扣",
    refund: "退回",
    admin_adjust: "管理员调整",
    redeem: "卡密兑换",
  };
  logs.forEach((entry) => {
    const row = document.createElement("div");
    row.className = "credit-log-row";
    const label = document.createElement("span");
    label.className = "credit-log-reason";
    label.textContent = `${actionLabels[entry.action] || entry.action}${entry.reason ? ` · ${entry.reason}` : ""}`;
    const time = document.createElement("span");
    time.className = "credit-log-time";
    time.textContent = formatTime(entry.created_at);
    const delta = document.createElement("strong");
    const value = Number(entry.delta || 0);
    delta.className = `credit-log-delta ${value > 0 ? "is-plus" : value < 0 ? "is-minus" : ""}`;
    delta.textContent = `${value > 0 ? "+" : ""}${value}`;
    row.append(label, time, delta);
    creditLogs.appendChild(row);
  });
}

function renderCreditsModal(data) {
  if (!data) return;
  updateCreditsDisplay(data);
  if (data.purchase_url) {
    fakaPurchaseLink.href = data.purchase_url;
    fakaPurchaseLink.classList.remove("hidden");
  } else {
    fakaPurchaseLink.classList.add("hidden");
  }
  fakaPurchaseMissing.classList.toggle("hidden", Boolean(data.purchase_url));
  renderCreditLogs(data.logs || []);
}

async function refreshCredits() {
  const seq = ++creditsRequestSeq;
  try {
    const response = await authFetch("/api/credits");
    if (!response.ok) return;
    const data = await readJson(response);
    if (seq !== creditsRequestSeq) return;
    creditsSummary = data;
    if (currentUser) currentUser.credits = data.credits;
    updateCreditsDisplay(data);
    renderCreditsModal(data);
    updateCreditsResumeButton();
  } catch (error) {
    // 次数显示失败不打断主流程
  }
}

function openCreditsModal(options = {}) {
  if (options.resumeUpload) creditsResumePending = true;
  creditsMessage.classList.add("hidden");
  creditsMessage.classList.remove("is-error");
  creditsOverlay.classList.remove("hidden");
  if (creditsSummary) renderCreditsModal(creditsSummary);
  updateCreditsResumeButton();
  refreshCredits();
  redeemInput.focus();
}

function updateCreditsResumeButton() {
  if (!creditsResumeBtn) return;
  const hasFiles = Boolean(fileInput.files && fileInput.files.length);
  creditsResumeBtn.classList.toggle("hidden", !(creditsResumePending && hasFiles));
}

function resumeUploadAfterCredits() {
  if (!fileInput.files || !fileInput.files.length) {
    notify("请选择要上传的试卷文件", { tone: "error", panel: "upload" });
    return;
  }
  closeCreditsModal();
  uploadForm.requestSubmit();
}

function closeCreditsModal() {
  creditsOverlay.classList.add("hidden");
}

let confirmState = null;

function showConfirm(options = {}) {
  const {
    title = "确认操作",
    paragraphs = [],
    message = "",
    confirmLabel = "确定",
    cancelLabel = "取消",
    icon = "#i-check",
  } = options;
  if (confirmState) settleConfirm(false);
  const blocks = (paragraphs.length ? paragraphs : [message]).filter(Boolean);
  confirmTitle.textContent = title;
  confirmIcon.setAttribute("href", icon);
  confirmMessage.innerHTML = "";
  blocks.forEach((block) => {
    const text = typeof block === "string" ? block : block.text;
    const paragraph = document.createElement("p");
    paragraph.textContent = text;
    if (typeof block === "object" && block.emphasis) paragraph.className = "is-emphasis";
    confirmMessage.appendChild(paragraph);
  });
  confirmOkBtn.textContent = confirmLabel;
  confirmCancelBtn.textContent = cancelLabel;
  confirmState = { resolve: null, lastFocus: document.activeElement };
  confirmOverlay.classList.remove("hidden");
  confirmCancelBtn.focus();
  return new Promise((resolve) => {
    if (confirmState) confirmState.resolve = resolve;
    else resolve(false);
  });
}

function settleConfirm(result) {
  if (!confirmState) return;
  const state = confirmState;
  confirmState = null;
  confirmOverlay.classList.add("hidden");
  if (state.lastFocus && typeof state.lastFocus.focus === "function") {
    try {
      state.lastFocus.focus();
    } catch (error) {
      // 恢复焦点失败不影响流程
    }
  }
  state.resolve(Boolean(result));
}

function showAuthenticated(user) {
  authEpoch += 1;
  currentUser = user;
  loginPanel.classList.add("hidden");
  loginPanel.classList.remove("is-setup");
  if (setupForm) setupForm.classList.add("hidden");
  userBar.classList.remove("hidden");
  currentUserEl.textContent = `${user.username} · ${maskPhone(user.phone)}`;
  updateCreditsDisplay(user);
  if (adminLink) adminLink.classList.toggle("hidden", user.role !== "admin");
  if (!currentJob) {
    showHome();
  } else {
    refreshCredits();
  }
}

function showHome() {
  homeBtn.classList.add("hidden");
  uploadCard.classList.remove("hidden");
  historyCard.classList.remove("hidden");
  workspace.classList.add("hidden");
  updateContinueCard();
  updateFileSummary();
  statusEl.textContent = "等待上传";
  loadHistory();
  refreshCredits();
}

function updateContinueCard() {
  if (!continueCard) return;
  const atHome = workspace.classList.contains("hidden") && loginPanel.classList.contains("hidden");
  const hasJob = Boolean(currentJob);
  continueCard.classList.toggle("hidden", !hasJob || !atHome);
  if (!hasJob) return;
  const pages = currentJob.pages || [];
  const stage = jobStageKey(currentJob);
  const stageLabels = { clean: "已清痕", select: "已识别", adjust: "调整中", download: "已出 PDF" };
  if (continueStage) {
    continueStage.textContent = stageLabels[stage] || "进行中";
    continueStage.className = `continue-stage is-${stage}`;
  }
  if (continueSummary) {
    const selectedText = selected.size ? ` · 已选 ${selected.size} 题` : "";
    continueSummary.textContent = `${currentJob.filename || "未命名"} · ${pages.length} 页${selectedText} · 最近处理 ${formatTime(currentJob.updated_at || currentJob.created_at || Math.floor(Date.now() / 1000))}；会记住上次所在步骤，未提交的题目选择与调整不会保存。`;
  }
}

function resumeCurrentJob() {
  if (!currentJob) return;
  uploadCard.classList.add("hidden");
  historyCard.classList.add("hidden");
  continueCard.classList.add("hidden");
  workspace.classList.remove("hidden");
  homeBtn.classList.remove("hidden");
  const keepPreview = (currentStep === "preview" || currentStep === "download") && currentPdfUrl;
  const step = keepPreview ? currentStep : resolveHistoryStep(currentJob);
  if (step === "adjust" && printRegions.length) activeRegionId = printRegions[0].id;
  setStep(step);
  showPanelFeedback("已回到当前任务，可继续处理。", "info", step);
}

async function discardCurrentJob() {
  if (!currentJob) return;
  const confirmed = await showConfirm({
    title: "放弃当前任务？",
    icon: "#i-close",
    message: "将清除本页未提交的题目选择与调整，但不会删除服务器上的历史记录。",
    confirmLabel: "放弃任务",
    cancelLabel: "取消",
  });
  if (!confirmed) return;
  resetWorkspace();
  showHome();
  showToast("已放弃当前任务，历史记录仍保留", "info");
}

function showSetup() {
  authEpoch += 1;
  creditsRequestSeq += 1;
  currentUser = null;
  creditsSummary = null;
  creditsResumePending = false;
  resetOverlaysAndInteraction();
  loginPanel.classList.remove("hidden", "is-register");
  loginPanel.classList.add("is-setup");
  loginForm.classList.add("hidden");
  registerForm.classList.add("hidden");
  setupForm.classList.remove("hidden");
  uploadCard.classList.add("hidden");
  continueCard.classList.add("hidden");
  historyCard.classList.add("hidden");
  workspace.classList.add("hidden");
  userBar.classList.add("hidden");
  statusEl.textContent = "首次部署 · 请创建管理员账号";
  window.setTimeout(() => setupUsername?.focus(), 60);
}

function showLogin(message) {
  if (publicConfig.needs_setup) {
    showSetup();
    return;
  }
  authEpoch += 1;
  creditsRequestSeq += 1;
  currentUser = null;
  creditsSummary = null;
  creditsResumePending = false;
  setAuthMode("login");
  resetOverlaysAndInteraction();
  loginPanel.classList.remove("hidden");
  uploadCard.classList.add("hidden");
  continueCard.classList.add("hidden");
  historyCard.classList.add("hidden");
  workspace.classList.add("hidden");
  userBar.classList.add("hidden");
  statusEl.textContent = message || "请登录";
}

function resetWorkspace(options = {}) {
  const { keepFiles = false } = options;
  currentJob = null;
  questions = [];
  printRegions = [];
  activeRegionId = null;
  currentStep = "clean";
  addingQuestion = false;
  resetOverlaysAndInteraction();
  cleanupNewQuestionDrag();
  selected.clear();
  if (!keepFiles) {
    fileInput.value = "";
    creditsResumePending = false;
  }
  updateContinueCard();
  updateCreditsResumeButton();
  updateFileSummary();
  clearPreview();
}

function resetOverlaysAndInteraction() {
  if (confirmState) settleConfirm(false);
  creditsOverlay.classList.add("hidden");
  hideEraseModal();
  cancelNewQuestionDraw();
  cancelRegionDrag();
  addingQuestion = false;
}

async function logout() {
  logoutBtn.disabled = true;
  setBusy(true, "退出中", "正在退出当前账号");
  try {
    await fetch("/api/auth/logout", { method: "POST" });
  } catch (error) {
    // 断网时仍继续清理本地登录状态
  } finally {
    logoutBtn.disabled = false;
    setBusy(false);
    resetWorkspace();
    showLogin("请登录");
  }
}

function updateFileSummary() {
  updateCreditsResumeButton();
  const files = Array.from(fileInput.files || []);
  if (!files.length) {
    fileSummary.textContent = "图片或 PDF";
    updateUploadEstimate([]);
    return;
  }
  if (files.length === 1) {
    fileSummary.textContent = files[0].name;
  } else {
    fileSummary.textContent = `${files.length} 个文件`;
  }
  updateUploadEstimate(files);
}

function updateUploadEstimate(files) {
  if (!uploadEstimate) return;
  uploadEstimate.classList.remove("is-warning", "is-ok");
  const unlimited = Boolean(creditsSummary?.unlimited) || currentUser?.role === "admin";
  const balance = Number(creditsSummary?.credits);
  const hasBalance = creditsSummary && Number.isFinite(balance);
  if (!files.length) {
    uploadEstimate.textContent = "按成功页扣 1 次；失败退回，识别缓存复用不扣。";
    return;
  }
  const imagePattern = /\.(png|jpe?g|bmp|webp)$/i;
  const imageCount = files.filter((file) => imagePattern.test(file.name || "")).length;
  const pdfCount = files.length - imageCount;
  if (unlimited) {
    uploadEstimate.textContent = `已选 ${files.length} 个文件 · 管理员不限次数，仍按成功页处理并记录调用。`;
    uploadEstimate.classList.add("is-ok");
    return;
  }
  if (!hasBalance) {
    uploadEstimate.textContent = "已选文件 · 按成功页扣 1 次；失败退回，识别缓存复用不扣。";
    return;
  }
  if (balance <= 0) {
    uploadEstimate.textContent = `当前剩余 0 次，请先购买或兑换次数再上传（已选 ${files.length} 个文件会保留）。`;
    uploadEstimate.classList.add("is-warning");
    return;
  }
  if (pdfCount === 0) {
    if (imageCount > balance) {
      uploadEstimate.textContent = `当前剩余 ${balance} 次，所选 ${imageCount} 张图片预计最多需 ${imageCount} 次，可能不足；可先购买或兑换次数。`;
      uploadEstimate.classList.add("is-warning");
    } else {
      uploadEstimate.textContent = `已选 ${imageCount} 张图片，预计最多扣 ${imageCount} 次（按成功页 1 次/页，失败退回）；当前剩余 ${balance} 次。`;
    }
    return;
  }
  uploadEstimate.textContent = `含 PDF 文件，按实际解析页数扣次（成功页 1 次/页，失败退回）；当前剩余 ${balance} 次，余额可能不足，是否够用取决于实际页数。`;
  if (balance < files.length) uploadEstimate.classList.add("is-warning");
}

async function readJson(response) {
  let raw = "";
  try {
    raw = await response.text();
  } catch (error) {
    raw = "";
  }
  if (!raw) {
    if (response.ok) return {};
    const emptyError = new Error(`请求失败（${response.status}）`);
    emptyError.status = response.status;
    throw emptyError;
  }
  try {
    return JSON.parse(raw);
  } catch (error) {
    const parseError = new Error(response.ok ? "服务器返回数据格式异常，请稍后重试" : `请求失败（${response.status}）`);
    parseError.status = response.status;
    throw parseError;
  }
}

async function authFetch(url, options) {
  const epoch = authEpoch;
  const response = await fetch(url, options);
  if (response.status === 401) {
    if (epoch === authEpoch) {
      resetWorkspace();
      showLogin("登录已失效，请重新登录");
    }
    throw new Error("请重新登录");
  }
  return response;
}

function setLoginBusy(busy) {
  loginForm.querySelector("button").disabled = busy;
  phoneInput.disabled = busy;
  passwordInput.disabled = busy;
  registerForm.querySelectorAll("button, input").forEach((element) => {
    element.disabled = busy;
  });
  setProcessing(busy, busy ? "登录中" : undefined, busy ? "正在验证账号" : undefined);
}

async function loadHistory() {
  if (loginPanel.classList.contains("hidden") === false) return;
  try {
    const response = await authFetch("/api/jobs");
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "历史加载失败");
    renderHistory(data.jobs || []);
  } catch (error) {
    if (error.message !== "请重新登录") notify(error.message, { tone: "error", panel: null });
  }
}

function renderHistory(jobs) {
  historyList.innerHTML = "";
  if (!jobs.length) {
    const empty = document.createElement("div");
    empty.className = "history-empty";
    empty.textContent = "暂无历史记录";
    historyList.appendChild(empty);
    return;
  }

  jobs.forEach((job) => {
    const stage = jobStageKey(job);
    const stageLabels = { clean: "已清痕", select: "已识别", adjust: "调整中", download: "已出 PDF" };
    const row = document.createElement("div");
    row.className = "history-row";
    const item = document.createElement("button");
    item.type = "button";
    item.className = "history-item";
    item.appendChild(svgIcon("i-file", "history-icon"));

    const main = document.createElement("div");
    main.className = "history-main";

    const line = document.createElement("div");
    line.className = "history-line";
    const filename = document.createElement("strong");
    filename.textContent = job.filename || "未命名";
    const stageEl = document.createElement("em");
    stageEl.className = `history-stage is-${stage}`;
    stageEl.textContent = stageLabels[stage] || "已清痕";
    line.append(filename, stageEl);

    const info = document.createElement("span");
    info.textContent = `${formatTime(job.created_at)} · ${job.pages_count || 0} 页 · ${job.questions_count || 0} 题 · OCR ${job.ocr_calls || 0} 次`;

    const retention = document.createElement("span");
    retention.className = "history-retention";
    retention.textContent = retentionText(job);

    main.append(line, info, retention);
    item.appendChild(main);
    item.addEventListener("click", () => openHistoryJob(job.job_id));

    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "history-delete";
    remove.title = "删除历史记录";
    remove.setAttribute("aria-label", `删除历史记录：${job.filename || "未命名"}`);
    remove.appendChild(svgIcon("i-trash", "icon"));
    remove.addEventListener("click", () => deleteHistoryJob(job));
    row.append(item, remove);
    historyList.appendChild(row);
  });
}

async function deleteHistoryJob(job) {
  const name = job.filename || "未命名";
  const confirmed = await showConfirm({
    title: "删除这条历史记录？",
    icon: "#i-trash",
    message: `将删除「${name}」的原图、清痕/识别图片与导出 PDF，删除后无法恢复；已扣次数不退。`,
    confirmLabel: "删除",
    cancelLabel: "取消",
  });
  if (!confirmed) return;
  setBusy(true, "删除历史中", "正在删除任务文件与识别结果");
  try {
    const response = await authFetch(`/api/jobs/${job.job_id}`, { method: "DELETE" });
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "删除失败");
    try {
      localStorage.removeItem(`${JOB_STEP_PREFIX}${job.job_id}`);
    } catch (error) {
      // 忽略本地存储清理失败
    }
    if (currentJob?.job_id === job.job_id) {
      resetWorkspace({ keepFiles: true });
    }
    await loadHistory();
    updateContinueCard();
    notify("已删除历史记录", { tone: "ok", panel: null });
  } catch (error) {
    notify(error.message, { tone: "error", panel: null });
  } finally {
    setBusy(false);
  }
}

async function openHistoryJob(jobId) {
  setBusy(true, "加载历史中", "正在读取历史任务与已保存的识别结果");
  try {
    const response = await authFetch(`/api/jobs/${jobId}`);
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "加载失败");
    loadJob(data, { fromHistory: true });
  } catch (error) {
    notify(error.message, { tone: "error", panel: null });
  } finally {
    setBusy(false);
  }
}

function loadJob(job, options = {}) {
  currentJob = job;
  showOriginalPages = false;
  addingQuestion = false;
  cleanupNewQuestionDrag();
  loadQuestions(job.questions || []);
  selected.clear();
  printRegions = restorePrintRegions(job);
  activeRegionId = null;
  clearPreview();
  const pages = job.pages || [];
  currentSelectPage = (pages.find((page) => page.question_error) || pages[0])?.page || 1;
  currentAdjustPage = printRegions[0]?.page || currentSelectPage;
  uploadCard.classList.add("hidden");
  continueCard.classList.add("hidden");
  historyCard.classList.add("hidden");
  workspace.classList.remove("hidden");
  homeBtn.classList.remove("hidden");
  cleanCount.textContent = `${pages.length} 页`;
  const failedCleanPages = pages.filter(pageHasCleanError);
  const failedQuestionPages = pages.filter((page) => page.question_error);
  if (failedCleanPages.length) {
    statusEl.textContent = `第 ${failedCleanPages.map((page) => page.page).join("、")} 页清痕失败，可单页重试或直接整卷预览`;
  } else if (failedQuestionPages.length) {
    statusEl.textContent = `第 ${failedQuestionPages.map((page) => page.page).join("、")} 页题目识别失败，可单页重试或框选新增`;
  } else {
    statusEl.textContent = "清痕完成，可直接整卷预览打印";
  }
  renderCleanStep();
  let targetStep = "clean";
  let fallbackNotice = "";
  if (options.fromHistory) {
    const desired = resolveHistoryStep(currentJob);
    targetStep = desired;
    const stored = readJobStep(currentJob.job_id);
    if ((stored === "preview" || stored === "download") && targetStep !== stored) {
      if (targetStep === "adjust") {
        fallbackNotice = "上次停在预览/下载，已回到调整页；点「生成预览」即可继续。";
      } else if (targetStep === "select") {
        fallbackNotice = "上次停在预览/下载，已回到选题页；请先选择题目并生成预览。";
      } else {
        fallbackNotice = "上次停在预览/下载，已回到清痕页；可先选择题目或直接整卷预览打印。";
      }
    } else if (stored === "adjust" && targetStep !== "adjust") {
      fallbackNotice = hasSelectContent()
        ? "上次停在调整页，但调整范围未保存，已回到选题页。"
        : "上次停在调整页，但调整范围未保存，已回到清痕页。";
    }
    if (targetStep === "adjust" && printRegions.length) activeRegionId = printRegions[0].id;
  }
  setStep(targetStep);
  if (options.fromUpload) {
    const hasFailed = pages.some(pageHasCleanError);
    showToast(statusEl.textContent, hasFailed ? "info" : "ok");
    showPanelFeedback(statusEl.textContent, hasFailed ? "info" : "ok", targetStep);
  } else if (fallbackNotice) {
    showPanelFeedback(fallbackNotice, "info", targetStep);
  }
}

function pageHasCleanError(page) {
  return Boolean(page && (page.cleaned_error || page.cleaned_available === false));
}

function restorePrintRegions(job) {
  const regions = job.last_export?.regions || [];
  if (!regions.length) return [];

  const restored = regions.map((region, index) => ({
    id: region.id || `restored-${index + 1}`,
    page: Number(region.page),
    label: region.label || `区域 ${index + 1}`,
    bbox: region.bbox.map((value) => Number(value)),
    question_ids: region.question_ids || [],
    sort_index: index,
    source: "history",
    synthetic: true,
  })).sort(compareQuestions);

  restored.forEach((region) => {
    (region.question_ids || []).forEach((id) => selected.add(id));
  });
  return restored;
}

function loadQuestions(items) {
  questions = items.map((question, index) => normalizeQuestion(question, index));
}

async function detectQuestionsIfNeeded(options = {}) {
  if (!currentJob) return;
  const force = Boolean(options.force);
  const pages = currentJob.pages || [];
  const hasCache = questions.length > 0 || pages.some((page) => page.question_image_url);
  if (hasCache && !force) {
    const targetPage = pages.find((page) => page.question_error)
      || pages.find((page) => page.question_image_url)
      || pages[0];
    if (targetPage) currentSelectPage = targetPage.page;
    setStep("select");
    notify(`已复用${questionEngineName()}题目识别缓存，未重复调用云 API`, { tone: "ok", panel: "select" });
    return;
  }

  const eligible = pages.filter((page) => page.cleaned_available !== false);
  if (!eligible.length) {
    notify("没有可识别的清痕页，请先重新清痕失败页", { tone: "error", panel: currentStep });
    return;
  }
  const pageNumbers = eligible.map((page) => page.page);
  const pageList = pageNumbers.length <= 8
    ? `第 ${pageNumbers.join("、")} 页`
    : `共 ${eligible.length} 页`;
  const unlimited = currentUser?.role === "admin" || creditsSummary?.unlimited;
  const balance = unlimited ? "管理员不限次" : `当前剩余 ${Number(creditsSummary?.credits ?? currentUser?.credits ?? 0)} 次`;
  const costText = unlimited ? "管理员不扣次数" : `本次约扣 ${eligible.length} 次（按成功页数扣，失败退回）`;
  const engine = questionEngineName();
  const confirmed = await showConfirm({
    title: force ? "重新识别题目？" : "开始识别题目？",
    icon: force ? "#i-rotate" : "#i-list",
    paragraphs: force
      ? [
        `将重新调用${engine}切题识别：${pageList}，约 ${eligible.length} 次切题调用，并覆盖现有题目框与已选调整。`,
        { text: `${balance}，${costText}。`, emphasis: true },
        "重新识别会替换现有题目框；如果只想补识别某页，可回选题页单页重试。",
      ]
      : [
        `将调用${engine}切题识别：${pageList}，约 ${eligible.length} 次切题调用。`,
        { text: `${balance}，${costText}。`, emphasis: true },
        "如果只需要整卷打印，不需要识别：可直接点「整卷预览打印」，不消耗识别额度。",
      ],
    confirmLabel: force ? "重新识别" : "继续识别",
    cancelLabel: force ? "暂不重识别" : "暂不识别",
  });
  if (!confirmed) {
    notify(force ? `已取消重新识别，未调用${engine}` : `已取消题目识别，未调用${engine}，可直接整卷预览打印`, { tone: "info" });
    return;
  }

  setBusy(true, force ? "重新识别题目中" : "识别题目中", `正在调用${engine}切题识别，按成功页扣减`);
  try {
    const query = force ? "?force=1" : "";
    const response = await authFetch(`/api/jobs/${currentJob.job_id}/questions${query}`, { method: "POST" });
    const data = await readJson(response);
    if (response.status === 402) {
      const error = new Error(data.detail || "可用次数不足");
      error.status = 402;
      throw error;
    }
    if (!response.ok) throw new Error(data.detail || "识别失败");
    applyJobState(data, "select", { autoSelectPage: true });
    const failedPages = (data.pages || []).filter((page) => page.question_error);
    if (failedPages.length) {
      const message = `识别到 ${questions.length} 个题目，第 ${failedPages.map((page) => page.page).join("、")} 页识别失败，可单页重试或框选新增`;
      notify(message, { tone: "info", panel: "select" });
    } else {
      const message = force
        ? `重新识别完成，共 ${questions.length} 个题目，已更新识别结果`
        : `识别到 ${questions.length} 个题目，已缓存识别结果`;
      notify(message, { tone: "ok", panel: "select" });
    }
  } catch (error) {
    const message = error.message;
    try {
      await refreshCurrentJob();
    } catch (refreshError) {
      // 保留原始识别错误
    }
    if (currentJob && hasSelectContent()) {
      const failedPage = (currentJob.pages || []).find((page) => page.question_error);
      if (failedPage) currentSelectPage = failedPage.page;
      setStep("select");
    }
    notify(message, { tone: "error", panel: hasSelectContent() ? "select" : currentStep });
    if (error.status === 402) openCreditsModal();
  } finally {
    setBusy(false);
    refreshCredits();
  }
}

function setStep(step) {
  if (!VALID_JOB_STEPS.includes(step)) step = "clean";
  currentStep = step;
  if (currentJob) saveJobStep(step);
  if (step !== "select") {
    addingQuestion = false;
    cleanupNewQuestionDrag();
  }
  cleanPanel.classList.toggle("hidden", step !== "clean");
  selectPanel.classList.toggle("hidden", step !== "select");
  adjustPanel.classList.toggle("hidden", step !== "adjust");
  previewPanel.classList.toggle("hidden", step !== "preview");
  downloadPanel.classList.toggle("hidden", step !== "download");
  document.querySelectorAll("[data-step]").forEach((button) => {
    button.classList.toggle("active", button.dataset.step === step);
  });
  if (step === "clean") renderCleanStep();
  if (step === "select") renderSelectStep();
  if (step === "adjust") renderAdjustStep();
  updateStepState();
  updateContinueCard();
}

function updateStepState() {
  const hasSelection = selected.size > 0;
  const hasRegions = printRegions.length > 0;
  const hasSelectReady = hasSelectContent();
  const pages = currentJob?.pages || [];
  const failedCleanCount = pages.filter(pageHasCleanError).length;
  document.querySelector('[data-step="select"]').disabled = !hasSelectReady;
  document.querySelector('[data-step="adjust"]').disabled = !hasRegions;
  document.querySelector('[data-step="preview"]').disabled = !currentPdfUrl;
  document.querySelector('[data-step="download"]').disabled = !currentPdfUrl;
  nextAdjustBtn.disabled = !hasSelection;
  mergeBtn.disabled = printRegions.filter((region) => region.page === currentAdjustPage).length < 2;
  regionExportBtn.disabled = !hasRegions;
  resetBtn.disabled = !hasSelection && !hasRegions;
  goDownloadBtn.disabled = !currentPdfUrl;
  if (backAdjustLabel) backAdjustLabel.textContent = hasRegions ? "返回调整" : "返回清痕";
  selectCount.textContent = `${selected.size}/${questions.length}`;
  activeLabelEl.textContent = printRegions.find((region) => region.id === activeRegionId)?.label || "未选择";

  const tags = {
    clean: failedCleanCount ? `待重试 ${failedCleanCount}` : pages.length ? "清痕完成" : "",
    select: hasSelectReady ? "已识别" : "",
    adjust: hasRegions ? `${printRegions.length} 段` : "",
    preview: currentPdfUrl ? "已出 PDF" : "",
    download: currentPdfUrl ? "可下载" : "",
  };
  document.querySelectorAll("[data-step]").forEach((button) => {
    const step = button.dataset.step;
    const tag = button.querySelector(".step-tag");
    const text = tags[step] || "";
    if (tag) tag.textContent = text;
    const isDone = Boolean(text) && !button.disabled;
    button.classList.toggle("is-done", isDone);
    button.classList.toggle("has-error", step === "clean" && failedCleanCount > 0);
  });

  const mergedRegions = hasSelection ? computePrintRegions() : [];
  if (selectOverview) {
    if (!currentJob) {
      selectOverview.textContent = "";
    } else if (!hasSelection) {
      selectOverview.textContent = "尚未选择题目：勾选题号或点题框；连续题目在下一步会自动合并为一段。";
    } else {
      const pageCount = new Set(mergedRegions.map((region) => region.page)).size;
      selectOverview.textContent = `全卷已选 ${selected.size} / ${questions.length} 题 · 下一步将合并为 ${mergedRegions.length} 段（跨 ${pageCount} 页）`;
    }
  }
  if (nextAdjustLabel) nextAdjustLabel.textContent = hasSelection ? `下一步 · ${mergedRegions.length} 段` : "下一步";
  syncQuestionEditBar();
}

function renderCleanStep() {
  cleanPages.innerHTML = "";
  if (!currentJob) {
    updateStepState();
    return;
  }
  renderUsage();
  compareOriginalBtn.textContent = showOriginalPages ? "返回清痕结果" : "对照处理前";
  compareOriginalBtn.setAttribute("aria-pressed", String(showOriginalPages));
  const pages = currentJob.pages || [];
  const failedCount = pages.filter(pageHasCleanError).length;
  cleanCount.textContent = `${showOriginalPages ? "处理前 · " : ""}${pages.length} 页${!showOriginalPages && failedCount ? ` · ${failedCount} 页待重试` : ""}`;
  for (const page of pages) {
    if (!showOriginalPages && page.cleaned_available === false) {
      cleanPages.appendChild(createFailedPageCard(page, "clean"));
      continue;
    }
    const sourceUrl = showOriginalPages ? page.image_url : page.cleaned_image_url;
    const card = createPageCard(page, appendQueryParam(sourceUrl, "t", currentJob.updated_at || 0), [], "clean");
    if (!showOriginalPages) addCleanPageActions(card, page);
    cleanPages.appendChild(card);
    if (!showOriginalPages) appendPageMessages(cleanPages, page, "clean");
  }
}

function addCleanPageActions(card, page) {
  const title = card.querySelector(".page-title");
  if (!title) return;
  const actions = document.createElement("span");
  actions.className = "page-title-actions";

  const eraseBtn = document.createElement("button");
  eraseBtn.type = "button";
  eraseBtn.className = "page-tool-btn";
  eraseBtn.appendChild(svgIcon("i-eraser"));
  const eraseLabel = document.createElement("span");
  eraseLabel.textContent = page.manual_erased ? "继续擦除" : "手动擦除";
  eraseBtn.appendChild(eraseLabel);
  eraseBtn.addEventListener("click", () => openEraseModal(page.page));
  actions.appendChild(eraseBtn);

  if (page.manual_erased) {
    const restoreBtn = document.createElement("button");
    restoreBtn.type = "button";
    restoreBtn.className = "page-tool-btn";
    restoreBtn.appendChild(svgIcon("i-rotate"));
    const restoreLabel = document.createElement("span");
    restoreLabel.textContent = "恢复自动清痕";
    restoreBtn.appendChild(restoreLabel);
    restoreBtn.addEventListener("click", () => restoreAutoClean(page.page));
    actions.appendChild(restoreBtn);
  }

  title.appendChild(actions);
}

function renderUsage() {
  const usage = currentJob?.ocr_usage || {};
  const erase = Number(usage.erase_calls || 0);
  const detect = Number(usage.detect_calls || 0);
  const total = Number(usage.total_calls ?? erase + detect);
  const failed = Number(usage.failed_calls ?? (Number(usage.erase_failed || 0) + Number(usage.detect_failed || 0)));
  const text = total
    ? `OCR 已调用 ${total} 次（清痕 ${erase} 次 · 识别 ${detect} 次${failed ? ` · 失败 ${failed} 次` : ""}）`
    : `尚未调用${enginePairLabel()} OCR（整卷预览不消耗识别额度）`;
  const records = Array.isArray(usage.records) ? usage.records.slice(-8).reverse() : [];
  const details = records.map((record) => {
    const action = record.action === "erase" ? "清痕" : record.action === "detect" ? "识别" : (record.action || "OCR");
    const result = record.status === "ok" ? "成功" : "失败";
    const extra = record.request_id ? ` · ${record.request_id}` : record.error ? ` · ${record.error}` : "";
    return `${action}第 ${record.page ?? "?"} 页 ${result}${extra}`;
  }).join("\n");
  [cleanUsage, selectUsage].forEach((element) => {
    if (!element) return;
    element.textContent = text;
    element.title = details || "暂无 OCR 调用明细";
  });
}

function hasSelectContent() {
  if (!currentJob) return false;
  const pages = currentJob.pages || [];
  return questions.length > 0
    || pages.some((page) => page.question_image_url || page.question_error);
}

function currentSelectPageAvailable() {
  if (!currentJob) return false;
  const page = getPage(currentSelectPage);
  if (!page) return false;
  return Boolean(page.question_image_url) || page.cleaned_available !== false;
}

function createPageMessageRow(text, buttonLabel, onClick, tone = "error") {
  const row = document.createElement("div");
  row.className = `page-error${tone === "info" ? " page-info" : ""}`;
  const copy = document.createElement("span");
  copy.className = "page-error-text";
  copy.textContent = text;
  row.appendChild(copy);
  if (buttonLabel && onClick) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "page-tool-btn";
    button.appendChild(svgIcon("i-rotate"));
    const label = document.createElement("span");
    label.textContent = buttonLabel;
    button.appendChild(label);
    button.addEventListener("click", onClick);
    row.appendChild(button);
  }
  return row;
}

function createFailedPageCard(page, context) {
  const card = document.createElement("div");
  card.className = "page-card page-failed";
  const title = document.createElement("div");
  title.className = "page-title";
  title.textContent = `第 ${page.page} 页`;
  card.appendChild(title);

  const body = document.createElement("div");
  body.className = "page-failed-body";
  const heading = document.createElement("strong");
  heading.textContent = "自动清痕失败";
  const message = document.createElement("p");
  message.className = "page-error-text";
  message.textContent = page.cleaned_error || `${cleanEngineName()}清痕接口调用失败，可单独重试本页。`;
  const button = document.createElement("button");
  button.type = "button";
  button.className = "page-tool-btn";
  button.appendChild(svgIcon("i-rotate"));
  const label = document.createElement("span");
  label.textContent = `重新清痕第 ${page.page} 页`;
  button.appendChild(label);
  button.addEventListener("click", () => retryCleanPage(page.page, { stayInSelect: context === "select" }));
  body.append(heading, message, button);
  card.appendChild(body);
  return card;
}

function appendPageMessages(container, page, context) {
  if (page.question_error) {
    container.appendChild(createPageMessageRow(
      `题目识别失败：${page.question_error}`,
      `重试识别第 ${page.page} 页`,
      () => retryQuestionPage(page.page),
    ));
  }
  if (pageHasCleanError(page)) {
    container.appendChild(createPageMessageRow(
      `清痕提醒：${page.cleaned_error || "本页清痕结果不可用，可重新清痕"}${page.cleaned_available !== false ? "（当前仍显示上一次可用结果）" : ""}`,
      `重新清痕第 ${page.page} 页`,
      () => retryCleanPage(page.page, { stayInSelect: context === "select" }),
    ));
  }
  if (context === "select" && !page.question_image_url && !page.question_error && page.cleaned_available !== false) {
    const hasManual = pageQuestions(page.page).length > 0;
    container.appendChild(createPageMessageRow(
      hasManual ? "本页有已选题目，还可识别本页其余题目。" : "本页尚未识别题目，可点识别本页题目或直接框选新增。",
      "识别本页题目",
      () => retryQuestionPage(page.page),
      "info",
    ));
  }
}

function applyJobState(job, nextStep, options = {}) {
  const {
    preserveSelection = false,
    selectIds = null,
    autoSelectPage = false,
    page = null,
    keepSelectPage = false,
    firstPage = false,
  } = options;
  currentJob = job;
  showOriginalPages = false;
  addingQuestion = false;
  cleanupNewQuestionDrag();
  loadQuestions(job.questions || []);
  const existingIds = new Set(questions.map((question) => question.id));
  if (preserveSelection) {
    [...selected].forEach((id) => {
      if (!existingIds.has(id)) selected.delete(id);
    });
  } else {
    selected.clear();
  }
  if (selectIds) {
    selectIds.forEach((id) => {
      if (existingIds.has(id)) selected.add(id);
    });
  }
  printRegions = [];
  activeRegionId = null;
  clearPreview();
  const pages = job.pages || [];
  if (autoSelectPage) {
    const targetPage = pages.find((item) => item.question_error)
      || pages.find((item) => item.question_image_url)
      || pages[0];
    currentSelectPage = targetPage?.page || 1;
    currentAdjustPage = currentSelectPage;
  } else if (firstPage) {
    currentSelectPage = pages[0]?.page || 1;
    currentAdjustPage = currentSelectPage;
  } else if (page != null) {
    currentSelectPage = page;
    currentAdjustPage = page;
  } else if (keepSelectPage) {
    if (!pages.some((item) => item.page === currentSelectPage)) {
      currentSelectPage = pages[0]?.page || 1;
    }
    currentAdjustPage = currentSelectPage;
  }
  const step = typeof nextStep === "function" ? nextStep() : nextStep;
  if (step) setStep(step);
}

async function refreshCurrentJob() {
  if (!currentJob) return false;
  const jobId = currentJob.job_id;
  try {
    const response = await authFetch(`/api/jobs/${jobId}`);
    const data = await readJson(response);
    if (response.status === 402) {
      const error = new Error(data.detail || "可用次数不足");
      error.status = 402;
      throw error;
    }
    if (!response.ok) throw new Error(data.detail || "刷新任务失败");
    if (!currentJob || currentJob.job_id !== jobId) return false;
    applyJobState(data, currentStep, { preserveSelection: true, keepSelectPage: true });
    return true;
  } catch (error) {
    if (error.message === "请重新登录") throw error;
    if (!currentJob || currentJob.job_id !== jobId) return false;
    notify(error.message || "刷新任务失败", {
      tone: "error",
      panel: workspace.classList.contains("hidden") ? null : currentStep,
    });
    if (error.status === 402) openCreditsModal();
    return false;
  }
}

async function retryCleanPage(page, options = {}) {
  if (!currentJob) return;
  setBusy(true, `重新清痕第 ${page} 页中`, `正在调用${cleanEngineName()}清痕`);
  try {
    const response = await authFetch(`/api/jobs/${currentJob.job_id}/cleaning/retry`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ page }),
    });
    const data = await readJson(response);
    if (response.status === 402) {
      const error = new Error(data.detail || "可用次数不足");
      error.status = 402;
      throw error;
    }
    if (!response.ok) throw new Error(data.detail || "重新清痕失败");
    if (options.stayInSelect) {
      applyJobState(data, "select", { preserveSelection: true, page });
      notify(`第 ${page} 页已重新清痕，可识别本页题目或框选新增`, { tone: "ok", panel: "select" });
    } else {
      applyCleanedEdit(data, `第 ${page} 页已重新清痕，可直接整卷预览打印`);
    }
  } catch (error) {
    try {
      await refreshCurrentJob();
    } catch (refreshError) {
      // 保留重试错误
    }
    notify(error.message, { tone: "error", panel: currentStep === "select" ? "select" : "clean" });
    if (error.status === 402) openCreditsModal();
  } finally {
    setBusy(false);
    refreshCredits();
  }
}

async function retryQuestionPage(page) {
  if (!currentJob) return;
  setBusy(true, `重试识别第 ${page} 页中`, `正在调用${questionEngineName()}切题识别`);
  try {
    const response = await authFetch(`/api/jobs/${currentJob.job_id}/questions/retry`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ page }),
    });
    const data = await readJson(response);
    if (response.status === 402) {
      const error = new Error(data.detail || "可用次数不足");
      error.status = 402;
      throw error;
    }
    if (!response.ok) throw new Error(data.detail || "识别失败");
    applyJobState(data, "select", { preserveSelection: true, page });
    notify(`第 ${page} 页识别到 ${pageQuestions(page).length} 个题目`, { tone: "ok", panel: "select" });
  } catch (error) {
    try {
      await refreshCurrentJob();
    } catch (refreshError) {
      // 保留识别错误
    }
    notify(error.message, { tone: "error", panel: currentStep === "select" ? "select" : "clean" });
    if (error.status === 402) openCreditsModal();
  } finally {
    setBusy(false);
    refreshCredits();
  }
}

function syncQuestionEditBar() {
  if (!addQuestionBtn || !mergeQuestionsBtn || !deleteQuestionsBtn) return;
  const available = currentSelectPageAvailable();
  addQuestionBtn.disabled = !available;
  addQuestionBtn.setAttribute("aria-pressed", String(addingQuestion));
  const addLabel = addQuestionBtn.querySelector("span");
  if (addLabel) addLabel.textContent = addingQuestion ? "取消框选" : "框选新增";
  mergeQuestionsBtn.disabled = selected.size < 2;
  deleteQuestionsBtn.disabled = selected.size < 1;
  if (selectEditHint) {
    if (addingQuestion) {
      selectEditHint.textContent = `在图片上按住拖动，框选第 ${currentSelectPage} 页要新增的题目范围；再点按钮可取消。`;
    } else if (selected.size >= 2) {
      selectEditHint.textContent = `已选 ${selected.size} 个题目框，同一页时可点「合并所选」；也可继续勾选或删除。`;
    } else {
      selectEditHint.textContent = "点击题号或图片上的题目框选择；可框选新增漏掉的题目；不想挑题时可直接整卷预览。";
    }
  }
}

function toggleAddQuestionMode() {
  if (!currentJob || currentStep !== "select") return;
  if (!addingQuestion && !currentSelectPageAvailable()) {
    notify("当前页没有可框选的图片，请先重新清痕", { tone: "error", panel: "select" });
    return;
  }
  addingQuestion = !addingQuestion;
  cleanupNewQuestionDrag();
  renderSelectStep();
  notify(
    addingQuestion
      ? `在图上按住拖动，框选第 ${currentSelectPage} 页要新增的题目范围`
      : "已退出框选新增",
    { tone: "info", panel: "select", toast: false },
  );
}

function naturalPointFromClient(clientX, clientY, canvas, page) {
  const rect = canvas.getBoundingClientRect();
  if (!rect.width || !rect.height) return { x: 0, y: 0 };
  return {
    x: Math.max(0, Math.min(page.width, ((clientX - rect.left) / rect.width) * page.width)),
    y: Math.max(0, Math.min(page.height, ((clientY - rect.top) / rect.height) * page.height)),
  };
}

function startNewQuestionDraw(event) {
  if (!addingQuestion || event.button !== 0) return;
  const canvas = event.currentTarget;
  const page = getPage(currentSelectPage);
  if (!page) return;
  event.preventDefault();
  cleanupNewQuestionDrag();
  const point = naturalPointFromClient(event.clientX, event.clientY, canvas, page);
  const box = document.createElement("div");
  box.className = "new-question-box";
  canvas.appendChild(box);
  newQuestionDrag = { canvas, page, start: point, current: point, box };
  updateNewQuestionPreview();
  document.addEventListener("pointermove", continueNewQuestionDraw, { passive: false });
  document.addEventListener("pointerup", finishNewQuestionDraw);
  document.addEventListener("pointercancel", cancelNewQuestionDraw);
}

function updateNewQuestionPreview() {
  if (!newQuestionDrag) return;
  const { box, page, start, current } = newQuestionDrag;
  const x1 = Math.min(start.x, current.x);
  const y1 = Math.min(start.y, current.y);
  const x2 = Math.max(start.x, current.x);
  const y2 = Math.max(start.y, current.y);
  box.style.left = `${(x1 / page.width) * 100}%`;
  box.style.top = `${(y1 / page.height) * 100}%`;
  box.style.width = `${((x2 - x1) / page.width) * 100}%`;
  box.style.height = `${((y2 - y1) / page.height) * 100}%`;
}

function continueNewQuestionDraw(event) {
  if (!newQuestionDrag) return;
  event.preventDefault();
  newQuestionDrag.current = naturalPointFromClient(
    event.clientX,
    event.clientY,
    newQuestionDrag.canvas,
    newQuestionDrag.page,
  );
  updateNewQuestionPreview();
}

function finishNewQuestionDraw(event) {
  if (!newQuestionDrag) return;
  if (event) event.preventDefault();
  const drag = newQuestionDrag;
  if (event) {
    drag.current = naturalPointFromClient(event.clientX, event.clientY, drag.canvas, drag.page);
  }
  const x1 = Math.min(drag.start.x, drag.current.x);
  const y1 = Math.min(drag.start.y, drag.current.y);
  const x2 = Math.max(drag.start.x, drag.current.x);
  const y2 = Math.max(drag.start.y, drag.current.y);
  cleanupNewQuestionDrag();
  if (x2 - x1 < 10 || y2 - y1 < 10) {
    notify("按住拖动框选题目的范围", { tone: "info", panel: "select", toast: false });
    return;
  }
  const bbox = clampBbox([x1, y1, x2, y2], drag.page.width, drag.page.height);
  submitManualQuestion(drag.page.page, bbox);
}

function cancelNewQuestionDraw() {
  cleanupNewQuestionDrag();
}

function cleanupNewQuestionDrag() {
  if (newQuestionDrag?.box?.parentElement) {
    newQuestionDrag.box.parentElement.removeChild(newQuestionDrag.box);
  }
  newQuestionDrag = null;
  document.removeEventListener("pointermove", continueNewQuestionDraw);
  document.removeEventListener("pointerup", finishNewQuestionDraw);
  document.removeEventListener("pointercancel", cancelNewQuestionDraw);
}

async function submitManualQuestion(pageNumber, bbox) {
  if (!currentJob) return;
  const oldIds = new Set(questions.map((question) => question.id));
  setBusy(true, "新增题目框中", "正在保存题目框并更新任务");
  try {
    const response = await authFetch(`/api/jobs/${currentJob.job_id}/questions/manual`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ page: pageNumber, bbox }),
    });
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "新增题目框失败");
    const created = (data.questions || []).find((question) => !oldIds.has(question.id));
    applyJobState(data, "select", {
      preserveSelection: true,
      selectIds: created ? [created.id] : [],
      page: pageNumber,
    });
    const message = created ? `已新增题目框「${created.label}」，已选中，可继续下一步` : "已新增题目框";
    notify(message, { tone: "ok", panel: "select" });
  } catch (error) {
    notify(error.message, { tone: "error", panel: "select" });
    if (currentJob) {
      addingQuestion = true;
      renderSelectStep();
    }
  } finally {
    setBusy(false);
  }
}

async function mergeSelectedQuestions() {
  if (!currentJob) return;
  const ids = [...selected];
  if (ids.length < 2) {
    notify("请至少选择两个题目框", { tone: "error", panel: "select" });
    return;
  }
  const pages = new Set(ids.map((id) => questions.find((question) => question.id === id)?.page));
  if (pages.size !== 1) {
    notify("只能合并同一页的题目框，请先取消其它页的勾选", { tone: "error", panel: "select" });
    return;
  }
  const mergeConfirmed = await showConfirm({
    title: "合并题目框",
    icon: "#i-merge",
    message: `将所选的 ${ids.length} 个题目框合并为一个？`,
    confirmLabel: "合并",
  });
  if (!mergeConfirmed) return;
  setBusy(true, "合并题目框中", "正在保存题目框并更新任务");
  try {
    const response = await authFetch(`/api/jobs/${currentJob.job_id}/questions/merge`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question_ids: ids }),
    });
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "合并失败");
    applyJobState(data, "select", { selectIds: ids });
    const merged = questions.find((question) => ids.includes(question.id));
    const message = `已合并为「${merged?.label || "新题目框"}」`;
    notify(message, { tone: "ok", panel: "select" });
  } catch (error) {
    notify(error.message, { tone: "error", panel: "select" });
  } finally {
    setBusy(false);
  }
}

async function deleteSelectedQuestions() {
  if (!currentJob) return;
  const ids = [...selected];
  if (!ids.length) {
    notify("请先选择要删除的题目框", { tone: "error", panel: "select" });
    return;
  }
  const deleteConfirmed = await showConfirm({
    title: "删除题目框",
    icon: "#i-close",
    message: `删除所选的 ${ids.length} 个题目框？删除后可重新框选新增。`,
    confirmLabel: "删除",
  });
  if (!deleteConfirmed) return;
  setBusy(true, "删除题目框中", "正在保存题目框并更新任务");
  try {
    const response = await authFetch(`/api/jobs/${currentJob.job_id}/questions/delete`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question_ids: ids }),
    });
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "删除失败");
    applyJobState(data, () => (hasSelectContent() ? "select" : "clean"));
    if (!hasSelectContent()) {
      notify(`已删除 ${ids.length} 个题目框，可直接整卷预览打印`, { tone: "ok", panel: "clean" });
    } else {
      notify(`已删除 ${ids.length} 个题目框`, { tone: "ok", panel: "select" });
    }
  } catch (error) {
    notify(error.message, { tone: "error", panel: "select" });
  } finally {
    setBusy(false);
  }
}

function svgIcon(href, className = "icon") {
  const namespace = "http://www.w3.org/2000/svg";
  const icon = document.createElementNS(namespace, "svg");
  icon.setAttribute("class", className);
  icon.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(namespace, "use");
  use.setAttribute("href", `#${href}`);
  icon.appendChild(use);
  return icon;
}

function renderSelectStep() {
  if (!currentJob) {
    selectPages.innerHTML = "";
    questionChips.innerHTML = "";
    updateStepState();
    return;
  }
  const anchor = captureScrollAnchor(selectPages);
  renderUsage();
  renderPageTabs(selectPageTabs, currentSelectPage, (page) => {
    currentSelectPage = page;
    addingQuestion = false;
    cleanupNewQuestionDrag();
    renderSelectStep();
  }, (page) => {
    const items = pageQuestions(page.page);
    const picked = items.filter((question) => selected.has(question.id)).length;
    return `第 ${page.page} 页 ${picked}/${items.length}`;
  }, (page) => Boolean(page.question_error || pageHasCleanError(page)));
  selectPages.innerHTML = "";
  const page = getPage(currentSelectPage);
  if (page) {
    const hasImage = Boolean(page.question_image_url) || page.cleaned_available !== false;
    if (!hasImage) {
      selectPages.appendChild(createFailedPageCard(page, "select"));
    } else {
      const imageUrl = appendQueryParam(
        page.question_image_url || page.cleaned_image_url,
        "t",
        currentJob.updated_at || 0,
      );
      const card = createPageCard(page, imageUrl, pageQuestions(page.page), "select");
      const canvas = card.querySelector(".page-canvas");
      if (addingQuestion && canvas) {
        canvas.classList.add("adding-question");
        canvas.addEventListener("pointerdown", startNewQuestionDraw);
      }
      selectPages.appendChild(card);
      appendPageMessages(selectPages, page, "select");
    }
  }
  renderQuestionChips();
  updateStepState();
  restoreScrollAnchor(selectPages, anchor);
}

function renderAdjustStep() {
  if (!currentJob) {
    adjustPages.innerHTML = "";
    updateStepState();
    return;
  }
  const anchor = captureScrollAnchor(adjustPages);
  if (!printRegions.length && selected.size) buildPrintRegions();
  renderPageTabs(adjustPageTabs, currentAdjustPage, (page) => {
    currentAdjustPage = page;
    renderAdjustStep();
  }, (page) => {
    const count = printRegions.filter((region) => region.page === page.page).length;
    return `第 ${page.page} 页 ${count} 区域`;
  });
  adjustPages.innerHTML = "";
  const page = getPage(currentAdjustPage);
  if (page) {
    adjustPages.appendChild(createPageCard(page, page.question_image_url || page.cleaned_image_url, printRegions.filter((region) => region.page === page.page), "adjust"));
  }
  updateStepState();
  restoreScrollAnchor(adjustPages, anchor);
}

function renderPageTabs(container, activePage, onChange, getLabel, isError) {
  container.innerHTML = "";
  if (!currentJob) return;
  for (const page of currentJob.pages || []) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "page-tab";
    button.classList.toggle("active", page.page === activePage);
    button.classList.toggle("has-error", Boolean(isError && isError(page)));
    button.textContent = getLabel ? getLabel(page) : `第 ${page.page} 页`;
    button.addEventListener("click", () => onChange(page.page));
    container.appendChild(button);
  }
}

function renderQuestionChips() {
  questionChips.innerHTML = "";
  pageQuestions(currentSelectPage).forEach((question) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.dataset.id = question.id;
    chip.textContent = question.label;
    chip.addEventListener("click", () => {
      toggleQuestion(question.id);
      renderSelectStep();
    });
    questionChips.appendChild(chip);
  });
  syncSelectionClasses();
}

function createPageCard(page, imageUrl, regions, mode) {
  const card = document.createElement("div");
  card.className = "page-card";

  const title = document.createElement("div");
  title.className = "page-title";
  title.textContent = `第 ${page.page} 页`;
  card.appendChild(title);

  const canvas = document.createElement("div");
  canvas.className = "page-canvas";
  canvas.classList.add(`${mode}-canvas`);
  const image = document.createElement("img");
  image.src = imageUrl;
  image.alt = `第 ${page.page} 页`;
  image.draggable = false;
  canvas.appendChild(image);

  regions.forEach((region) => {
    const box = document.createElement("button");
    box.type = "button";
    box.className = "region-box";
    box.classList.add(`${mode}-box`);
    box.dataset.id = region.id;
    box.textContent = region.label;
    applyBoxStyle(box, region, page);

    if (mode === "select") {
      box.addEventListener("click", (event) => {
        event.stopPropagation();
        toggleQuestion(region.id);
        renderSelectStep();
      });
    }

    if (mode === "adjust") {
      box.addEventListener("pointerdown", (event) => {
        if (event.target.classList.contains("handle")) return;
        startRegionDrag(event, region, page, box, "move");
      });
      addResizeHandles(box, region, page);
    }

    canvas.appendChild(box);
  });

  card.appendChild(canvas);
  return card;
}

function addResizeHandles(box, region, page) {
  ["nw", "n", "ne", "e", "se", "s", "sw", "w"].forEach((mode) => {
    const handle = document.createElement("span");
    handle.className = `handle ${mode}`;
    handle.addEventListener("pointerdown", (event) => startRegionDrag(event, region, page, box, mode));
    box.appendChild(handle);
  });
}

function toggleQuestion(id) {
  if (selected.has(id)) selected.delete(id);
  else selected.add(id);
  printRegions = [];
  activeRegionId = null;
  clearPreview();
  syncSelectionClasses();
  updateStepState();
}

function syncSelectionClasses() {
  document.querySelectorAll("[data-id]").forEach((element) => {
    const id = element.dataset.id;
    element.classList.toggle("selected", selected.has(id) || id === activeRegionId);
    element.classList.toggle("active", id === activeRegionId);
  });
}

function computePrintRegions() {
  const regions = [];
  if (!currentJob) return regions;
  for (const item of currentJob.pages) {
    const page = questionPageGeometry(item);
    const all = pageQuestions(page.page);
    const selectedOnPage = all.filter((question) => selected.has(question.id));
    if (!selectedOnPage.length) continue;
    const indexById = new Map(all.map((question, index) => [question.id, index]));
    let group = [];
    let previousIndex = -2;
    for (const question of selectedOnPage) {
      const index = indexById.get(question.id);
      if (group.length && index !== previousIndex + 1) {
        regions.push(regionFromGroup(group, page, all, indexById));
        group = [];
      }
      group.push(question);
      previousIndex = index;
    }
    if (group.length) regions.push(regionFromGroup(group, page, all, indexById));
  }
  return regions.sort(compareQuestions);
}

function buildPrintRegions() {
  printRegions = computePrintRegions();
  activeRegionId = printRegions[0]?.id || null;
  clearPreview();
}

function regionFromGroup(group, page, allQuestions, indexById) {
  const xPadding = Math.max(18, Math.round(page.width * 0.01));
  const yPadding = Math.max(18, Math.round(page.height * 0.008));
  const contentLeft = Math.max(0, Math.min(...allQuestions.map((question) => question.bbox[0])) - xPadding);
  const contentRight = Math.min(page.width, Math.max(...allQuestions.map((question) => question.bbox[2])) + xPadding);
  const last = group[group.length - 1];
  const lastIndex = indexById.get(last.id);
  const nextQuestion = allQuestions[lastIndex + 1];
  const union = unionBbox(group.map((question) => question.bbox));
  const bottom = nextQuestion ? Math.max(union[3] + yPadding, nextQuestion.bbox[1] - yPadding) : page.height - yPadding;
  return {
    id: `region-${group[0].id}-${last.id}`,
    page: page.page,
    label: group.length === 1 ? group[0].label : `${group[0].label}-${last.label}`,
    bbox: clampBbox([contentLeft, union[1] - yPadding, contentRight, bottom], page.width, page.height),
    question_ids: group.map((question) => question.id),
    sort_index: group[0].sort_index,
    source: "manual",
    synthetic: true,
  };
}

function mergeCurrentPageRegions() {
  const pageRegions = printRegions.filter((region) => region.page === currentAdjustPage);
  if (pageRegions.length < 2) return;
  const merged = {
    id: `merged-${Date.now()}`,
    page: currentAdjustPage,
    label: `${pageRegions[0].label}-${pageRegions[pageRegions.length - 1].label}`,
    bbox: unionBbox(pageRegions.map((region) => region.bbox)),
    question_ids: pageRegions.flatMap((region) => region.question_ids || []),
    sort_index: pageRegions[0].sort_index,
    source: "manual",
    synthetic: true,
  };
  printRegions = printRegions.filter((region) => region.page !== currentAdjustPage);
  printRegions.push(merged);
  printRegions.sort(compareQuestions);
  activeRegionId = merged.id;
  clearPreview();
  renderAdjustStep();
}

function applyBoxStyle(box, region, page) {
  const [x1, y1, x2, y2] = region.bbox;
  box.style.left = `${(x1 / page.width) * 100}%`;
  box.style.top = `${(y1 / page.height) * 100}%`;
  box.style.width = `${((x2 - x1) / page.width) * 100}%`;
  box.style.height = `${((y2 - y1) / page.height) * 100}%`;
}

function startRegionDrag(event, region, page, box, mode) {
  if (event.button !== 0) return;
  event.preventDefault();
  event.stopPropagation();
  cancelRegionDrag();
  activeRegionId = region.id;
  dragState = {
    box,
    mode,
    page,
    region,
    pointerId: event.pointerId,
    startClientX: event.clientX,
    startClientY: event.clientY,
    startBbox: [...region.bbox],
  };
  box.setPointerCapture?.(event.pointerId);
  document.addEventListener("pointermove", continueRegionDrag);
  document.addEventListener("pointerup", finishRegionDrag);
  document.addEventListener("pointercancel", finishRegionDrag);
  syncSelectionClasses();
  updateStepState();
}

function continueRegionDrag(event) {
  if (!dragState || event.pointerId !== dragState.pointerId) return;
  event.preventDefault();
  const { box, mode, page, region, startBbox, startClientX, startClientY } = dragState;
  const pageRect = box.parentElement.getBoundingClientRect();
  const dx = ((event.clientX - startClientX) / pageRect.width) * page.width;
  const dy = ((event.clientY - startClientY) / pageRect.height) * page.height;
  let [x1, y1, x2, y2] = startBbox;
  if (mode === "move") {
    region.bbox = clampMovedBbox([x1 + dx, y1 + dy, x2 + dx, y2 + dy], page.width, page.height);
  } else {
    if (mode.includes("w")) x1 += dx;
    if (mode.includes("e")) x2 += dx;
    if (mode.includes("n")) y1 += dy;
    if (mode.includes("s")) y2 += dy;
    region.bbox = clampBbox([x1, y1, x2, y2], page.width, page.height);
  }
  applyBoxStyle(box, region, page);
  clearPreview();
}

function finishRegionDrag(event) {
  if (!dragState) return;
  if (event && event.pointerId !== dragState.pointerId) return;
  cancelRegionDrag();
  syncSelectionClasses();
}

function cancelRegionDrag() {
  dragState = null;
  document.removeEventListener("pointermove", continueRegionDrag);
  document.removeEventListener("pointerup", finishRegionDrag);
  document.removeEventListener("pointercancel", finishRegionDrag);
}

function exportRegions() {
  return printRegions.sort(compareQuestions).map((region) => ({
    id: region.id,
    page: region.page,
    bbox: region.bbox,
    label: region.label,
    question_ids: region.question_ids || [],
  }));
}

async function exportPdf(regions) {
  if (!currentJob) return;
  setBusy(true, "生成预览中", "正在裁剪页面并生成 PDF 与长图");
  try {
    const response = await authFetch(`/api/jobs/${currentJob.job_id}/export`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ regions }),
    });
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "生成失败");
    const version = Date.now();
    const previewUrl = appendQueryParam(data.preview_pdf_url, "t", version);
    const downloadUrl = appendQueryParam(data.download_pdf_url, "t", version);
    currentPdfUrl = previewUrl;
    currentDownloadUrl = downloadUrl;
    pdfPreview.src = previewUrl;
    openPdfLink.href = previewUrl;
    if (previewOpenPdfLink) previewOpenPdfLink.href = previewUrl;
    downloadLink.href = downloadUrl;
    renderImageDownloads(data.images || [], version);
    setStep("preview");
    notify("预览已生成，可继续下载打印", { tone: "ok", panel: "preview" });
  } catch (error) {
    notify(error.message, { tone: "error", panel: workspace.classList.contains("hidden") ? "upload" : currentStep });
  } finally {
    setBusy(false);
  }
}

function renderImageDownloads(images, version) {
  if (!imageDownloadList) return;
  imageDownloadList.innerHTML = "";
  if (!images.length) {
    imageDownloadList.classList.add("hidden");
    return;
  }
  images.forEach((image) => {
    const link = document.createElement("a");
    link.className = "download-btn secondary image-download-btn";
    link.href = appendQueryParam(image.download_url, "t", version || Date.now());
    link.setAttribute("download", `deink-${currentJob?.job_id || "job"}-page-${String(image.page).padStart(3, "0")}.png`);
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", "#i-download");
    const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    icon.setAttribute("class", "icon");
    icon.appendChild(use);
    const label = document.createElement("span");
    label.textContent = `下载第 ${image.page} 页长图 PNG`;
    link.append(icon, label);
    imageDownloadList.appendChild(link);
  });
  imageDownloadList.classList.remove("hidden");
}

function appendQueryParam(url, key, value) {
  const separator = url.includes("?") ? "&" : "?";
  return `${url}${separator}${encodeURIComponent(key)}=${encodeURIComponent(value)}`;
}

function clearPreview() {
  currentPdfUrl = "";
  currentDownloadUrl = "";
  pdfPreview.removeAttribute("src");
  openPdfLink.setAttribute("href", "#");
  if (previewOpenPdfLink) previewOpenPdfLink.setAttribute("href", "#");
  downloadLink.setAttribute("href", "#");
  if (imageDownloadList) {
    imageDownloadList.innerHTML = "";
    imageDownloadList.classList.add("hidden");
  }
}

const ERASE_PAINT_COLOR = "rgba(181, 54, 28, 0.42)";
const ERASE_MASK_COLOR = "#ffffff";
const ERASE_DEFAULT_SIZE = 52;
const ERASE_MIN_ZOOM = 1;
const ERASE_MAX_ZOOM = 6;
const ERASE_ZOOM_STEP = 0.5;

function openEraseModal(pageNumber) {
  if (!currentJob) return;
  const page = (currentJob.pages || []).find((item) => item.page === pageNumber);
  if (!page) return;
  eraseState = {
    page: pageNumber,
    image: null,
    strokes: [],
    activeStroke: null,
    brushSize: ERASE_DEFAULT_SIZE,
    drawing: false,
    saving: false,
    zoom: 1,
    panX: 0,
    panY: 0,
    mode: "brush",
    pointers: new Map(),
    pinch: null,
    panPointerId: null,
    panStart: null,
  };
  const state = eraseState;
  erasePageLabel.textContent = `第 ${pageNumber} 页`;
  saveEraseBtn.textContent = "保存擦除";
  syncEraseSizeButtons();
  updateEraseButtons();
  eraseOverlay.classList.remove("hidden");
  eraseCanvas.width = 1;
  eraseCanvas.height = 1;
  eraseCanvas.style.transform = "";
  setEraseMode("brush", { autoZoom: false });
  applyEraseView();
  const image = new Image();
  image.onload = () => {
    if (eraseState !== state || state.page !== pageNumber) return;
    state.image = image;
    eraseCanvas.width = image.naturalWidth;
    eraseCanvas.height = image.naturalHeight;
    redrawEraseCanvas();
    updateEraseButtons();
    applyEraseView();
  };
  image.onerror = () => {
    if (eraseState !== state || state.page !== pageNumber) return;
    notify("加载清痕图失败", { tone: "error", panel: "clean" });
    hideEraseModal();
  };
  image.src = appendQueryParam(page.cleaned_image_url, "t", currentJob.updated_at || Date.now());
}

function closeEraseModal() {
  if (eraseState?.saving) return;
  hideEraseModal();
}

function hideEraseModal() {
  eraseState = null;
  eraseOverlay.classList.add("hidden");
  eraseCanvas.width = 1;
  eraseCanvas.height = 1;
  eraseCanvas.style.transform = "";
  eraseCanvas.classList.remove("is-pan-mode", "is-panning");
  saveEraseBtn.textContent = "保存擦除";
  updateEraseButtons();
}

function syncEraseSizeButtons() {
  const size = eraseState?.brushSize || ERASE_DEFAULT_SIZE;
  eraseSizeButtons.forEach((button) => {
    button.setAttribute("aria-pressed", String(Number(button.dataset.size) === size));
  });
}

function setEraseMode(mode, { autoZoom = true } = {}) {
  if (!eraseState) return;
  eraseState.mode = mode;
  erasePanBtn.setAttribute("aria-pressed", String(mode === "pan"));
  erasePanBtn.setAttribute("aria-label", mode === "pan" ? "退出移动，回到涂抹" : "移动画面");
  eraseCanvas.classList.toggle("is-pan-mode", mode === "pan");
  eraseCanvas.classList.remove("is-panning");
  eraseState.panPointerId = null;
  eraseState.panStart = null;
  if (mode === "pan" && autoZoom && eraseState.zoom <= 1.001) {
    setEraseZoom(2);
  }
}

function clampErasePan() {
  if (!eraseState) return;
  const { zoom } = eraseState;
  if (zoom <= 1.001) {
    eraseState.panX = 0;
    eraseState.panY = 0;
    return;
  }
  const stageWidth = eraseStage.clientWidth;
  const stageHeight = eraseStage.clientHeight;
  const baseWidth = eraseCanvas.offsetWidth || eraseCanvas.width;
  const baseHeight = eraseCanvas.offsetHeight || eraseCanvas.height;
  const maxX = Math.max(0, (baseWidth * zoom - stageWidth) / 2);
  const maxY = Math.max(0, (baseHeight * zoom - stageHeight) / 2);
  eraseState.panX = Math.min(maxX, Math.max(-maxX, eraseState.panX));
  eraseState.panY = Math.min(maxY, Math.max(-maxY, eraseState.panY));
}

function applyEraseView() {
  if (!eraseState) return;
  clampErasePan();
  const { zoom, panX, panY } = eraseState;
  if (zoom <= 1.001 && Math.abs(panX) < 0.5 && Math.abs(panY) < 0.5) {
    eraseCanvas.style.transform = "";
  } else {
    eraseCanvas.style.transform = `translate(${panX.toFixed(2)}px, ${panY.toFixed(2)}px) scale(${zoom.toFixed(3)})`;
  }
  eraseZoomResetBtn.textContent = `${Math.round(zoom * 100)}%`;
  eraseZoomOutBtn.disabled = zoom <= ERASE_MIN_ZOOM + 0.001;
  eraseZoomInBtn.disabled = zoom >= ERASE_MAX_ZOOM - 0.001;
  eraseZoomResetBtn.disabled =
    zoom <= 1.001 && Math.abs(panX) < 0.5 && Math.abs(panY) < 0.5;
}

function setEraseZoom(nextZoom, anchor = null) {
  if (!eraseState?.image) return;
  const zoom = eraseState.zoom;
  const clamped = Math.min(
    ERASE_MAX_ZOOM,
    Math.max(ERASE_MIN_ZOOM, Math.round(nextZoom * 100) / 100),
  );
  if (Math.abs(clamped - zoom) < 0.0001) {
    applyEraseView();
    return;
  }
  const stageRect = eraseStage.getBoundingClientRect();
  const anchorX = anchor ? anchor.x - (stageRect.left + stageRect.width / 2) : 0;
  const anchorY = anchor ? anchor.y - (stageRect.top + stageRect.height / 2) : 0;
  const ratio = clamped / zoom;
  eraseState.panX = anchorX - ratio * (anchorX - eraseState.panX);
  eraseState.panY = anchorY - ratio * (anchorY - eraseState.panY);
  eraseState.zoom = clamped;
  applyEraseView();
}

function resetEraseView() {
  if (!eraseState) return;
  eraseState.zoom = 1;
  eraseState.panX = 0;
  eraseState.panY = 0;
  applyEraseView();
}

function onEraseWheel(event) {
  if (!eraseState?.image) return;
  event.preventDefault();
  const factor = event.deltaY < 0 ? 1.25 : 1 / 1.25;
  setEraseZoom(eraseState.zoom * factor, { x: event.clientX, y: event.clientY });
}

function updateEraseButtons() {
  const hasStrokes = Boolean(eraseState?.strokes.length);
  const busy = Boolean(eraseState?.saving);
  saveEraseBtn.disabled = !hasStrokes || busy;
  eraseUndoBtn.disabled = !hasStrokes || busy;
  eraseClearBtn.disabled = !hasStrokes || busy;
}

function erasePoint(event) {
  const rect = eraseCanvas.getBoundingClientRect();
  const scaleX = rect.width ? eraseCanvas.width / rect.width : 1;
  const scaleY = rect.height ? eraseCanvas.height / rect.height : 1;
  return {
    x: (event.clientX - rect.left) * scaleX,
    y: (event.clientY - rect.top) * scaleY,
  };
}

function drawEraseStroke(context, stroke, color) {
  const points = stroke.points;
  if (!points.length) return;
  context.save();
  context.strokeStyle = color;
  context.fillStyle = color;
  context.lineCap = "round";
  context.lineJoin = "round";
  context.lineWidth = stroke.size;
  if (points.length === 1) {
    context.beginPath();
    context.arc(points[0].x, points[0].y, stroke.size / 2, 0, Math.PI * 2);
    context.fill();
  } else {
    context.beginPath();
    context.moveTo(points[0].x, points[0].y);
    for (let index = 1; index < points.length; index += 1) {
      context.lineTo(points[index].x, points[index].y);
    }
    context.stroke();
  }
  context.restore();
}

function redrawEraseCanvas() {
  if (!eraseState?.image) return;
  const context = eraseCanvas.getContext("2d");
  context.clearRect(0, 0, eraseCanvas.width, eraseCanvas.height);
  context.drawImage(eraseState.image, 0, 0, eraseCanvas.width, eraseCanvas.height);
  for (const stroke of eraseState.strokes) {
    drawEraseStroke(context, stroke, ERASE_PAINT_COLOR);
  }
  if (eraseState.activeStroke) {
    drawEraseStroke(context, eraseState.activeStroke, ERASE_PAINT_COLOR);
  }
}

function erasePointerPair() {
  const values = [...eraseState.pointers.values()];
  return [values[0], values[1]];
}

function startErasePinch() {
  if (!eraseState) return;
  const [a, b] = erasePointerPair();
  if (!a || !b) return;
  if (eraseState.activeStroke) {
    eraseState.activeStroke = null;
    eraseState.drawing = false;
    redrawEraseCanvas();
    updateEraseButtons();
  }
  eraseState.panPointerId = null;
  eraseState.panStart = null;
  eraseCanvas.classList.remove("is-panning");
  const stageRect = eraseStage.getBoundingClientRect();
  const midX = (a.x + b.x) / 2;
  const midY = (a.y + b.y) / 2;
  eraseState.pinch = {
    startDist: Math.max(1, Math.hypot(b.x - a.x, b.y - a.y)),
    startZoom: eraseState.zoom,
    startPanX: eraseState.panX,
    startPanY: eraseState.panY,
    anchorX: midX - (stageRect.left + stageRect.width / 2),
    anchorY: midY - (stageRect.top + stageRect.height / 2),
  };
}

function updateErasePinch() {
  const pinch = eraseState?.pinch;
  if (!pinch || eraseState.pointers.size < 2) return;
  const [a, b] = erasePointerPair();
  if (!a || !b) return;
  const stageRect = eraseStage.getBoundingClientRect();
  const dist = Math.max(1, Math.hypot(b.x - a.x, b.y - a.y));
  const midX = (a.x + b.x) / 2;
  const midY = (a.y + b.y) / 2;
  const anchorNowX = midX - (stageRect.left + stageRect.width / 2);
  const anchorNowY = midY - (stageRect.top + stageRect.height / 2);
  const zoom = Math.min(
    ERASE_MAX_ZOOM,
    Math.max(ERASE_MIN_ZOOM, pinch.startZoom * (dist / pinch.startDist)),
  );
  const imageRelX = (pinch.anchorX - pinch.startPanX) / pinch.startZoom;
  const imageRelY = (pinch.anchorY - pinch.startPanY) / pinch.startZoom;
  eraseState.zoom = zoom;
  eraseState.panX = anchorNowX - zoom * imageRelX;
  eraseState.panY = anchorNowY - zoom * imageRelY;
  applyEraseView();
}

function onErasePointerDown(event) {
  if (!eraseState || !eraseState.image || eraseState.saving) return;
  const isMouse = event.pointerType === "mouse";
  if (isMouse && event.button !== 0 && event.button !== 1) return;
  if (eraseState.pointers.size >= 2 && event.pointerType === "touch") return;
  event.preventDefault();
  eraseCanvas.setPointerCapture?.(event.pointerId);
  eraseState.pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  if (event.pointerType === "touch" && eraseState.pointers.size === 2) {
    startErasePinch();
    return;
  }
  const wantsPan = eraseState.mode === "pan" || (isMouse && event.button === 1);
  if (wantsPan) {
    if (eraseState.zoom <= 1.001) return;
    eraseState.panPointerId = event.pointerId;
    eraseState.panStart = {
      x: event.clientX,
      y: event.clientY,
      panX: eraseState.panX,
      panY: eraseState.panY,
    };
    eraseCanvas.classList.add("is-panning");
    return;
  }
  if (isMouse && event.button !== 0) return;
  const stroke = { size: eraseState.brushSize, points: [erasePoint(event)] };
  eraseState.activeStroke = stroke;
  eraseState.drawing = true;
  drawEraseStroke(eraseCanvas.getContext("2d"), stroke, ERASE_PAINT_COLOR);
  updateEraseButtons();
}

function onErasePointerMove(event) {
  if (!eraseState) return;
  if (eraseState.pointers.has(event.pointerId)) {
    eraseState.pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  }
  if (eraseState.pinch) {
    event.preventDefault();
    if (eraseState.pointers.size >= 2) updateErasePinch();
    return;
  }
  if (eraseState.panPointerId === event.pointerId && eraseState.panStart) {
    event.preventDefault();
    eraseState.panX =
      eraseState.panStart.panX + (event.clientX - eraseState.panStart.x);
    eraseState.panY =
      eraseState.panStart.panY + (event.clientY - eraseState.panStart.y);
    applyEraseView();
    return;
  }
  if (!eraseState.drawing || !eraseState.activeStroke) return;
  event.preventDefault();
  const stroke = eraseState.activeStroke;
  const point = erasePoint(event);
  const last = stroke.points[stroke.points.length - 1];
  const minDistance = Math.max(2, stroke.size * 0.12);
  if (Math.hypot(point.x - last.x, point.y - last.y) < minDistance) return;
  stroke.points.push(point);
  const context = eraseCanvas.getContext("2d");
  context.save();
  context.strokeStyle = ERASE_PAINT_COLOR;
  context.lineCap = "round";
  context.lineJoin = "round";
  context.lineWidth = stroke.size;
  context.beginPath();
  context.moveTo(last.x, last.y);
  context.lineTo(point.x, point.y);
  context.stroke();
  context.restore();
}

function onErasePointerUp(event) {
  if (!eraseState) return;
  const wasTracked = eraseState.pointers.has(event.pointerId);
  eraseState.pointers.delete(event.pointerId);
  if (eraseState.pinch) {
    event.preventDefault();
    if (eraseState.pointers.size < 2) eraseState.pinch = null;
    return;
  }
  if (eraseState.panPointerId === event.pointerId) {
    event.preventDefault();
    eraseState.panPointerId = null;
    eraseState.panStart = null;
    eraseCanvas.classList.remove("is-panning");
    return;
  }
  if (!eraseState.drawing) return;
  if (wasTracked) event.preventDefault();
  eraseState.drawing = false;
  if (eraseState.activeStroke) {
    eraseState.strokes.push(eraseState.activeStroke);
    eraseState.activeStroke = null;
  }
  redrawEraseCanvas();
  updateEraseButtons();
}

function undoEraseStroke() {
  if (!eraseState || eraseState.saving || !eraseState.strokes.length) return;
  eraseState.strokes.pop();
  eraseState.activeStroke = null;
  redrawEraseCanvas();
  updateEraseButtons();
}

function clearEraseStrokes() {
  if (!eraseState || eraseState.saving || !eraseState.strokes.length) return;
  eraseState.strokes = [];
  eraseState.activeStroke = null;
  redrawEraseCanvas();
  updateEraseButtons();
}

function buildEraseMask() {
  const mask = document.createElement("canvas");
  mask.width = eraseCanvas.width;
  mask.height = eraseCanvas.height;
  const context = mask.getContext("2d");
  context.fillStyle = "#000000";
  context.fillRect(0, 0, mask.width, mask.height);
  for (const stroke of eraseState.strokes) {
    drawEraseStroke(context, stroke, ERASE_MASK_COLOR);
  }
  return mask.toDataURL("image/png");
}

async function submitManualErase() {
  if (!eraseState || eraseState.saving || !currentJob) return;
  if (!eraseState.strokes.length) {
    notify("请先在图上涂抹需要擦除的笔迹", { tone: "error", panel: "clean" });
    return;
  }
  const page = eraseState.page;
  eraseState.saving = true;
  saveEraseBtn.disabled = true;
  eraseUndoBtn.disabled = true;
  eraseClearBtn.disabled = true;
  saveEraseBtn.textContent = "保存中…";
  try {
    const response = await authFetch(`/api/jobs/${currentJob.job_id}/manual-erase`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ page, mask: buildEraseMask() }),
    });
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "擦除失败");
    hideEraseModal();
    applyCleanedEdit(data, `已擦除第 ${page} 页残留笔迹，可直接整卷预览打印；如需按题打印请重新选择题目`);
  } catch (error) {
    notify(error.message, { tone: "error", panel: "clean" });
    if (!currentJob) hideEraseModal();
  } finally {
    if (eraseState) {
      eraseState.saving = false;
      saveEraseBtn.textContent = "保存擦除";
      updateEraseButtons();
    }
  }
}

async function restoreAutoClean(page) {
  if (!currentJob) return;
  const confirmed = await showConfirm({
    title: "恢复自动清痕",
    icon: "#i-refresh",
    message: `恢复第 ${page} 页的自动清痕结果？手动擦除的内容会丢失。`,
    confirmLabel: "恢复",
  });
  if (!confirmed) return;
  setBusy(true, "恢复清痕中", `正在恢复${cleanEngineName()}自动清痕结果`);
  try {
    const response = await authFetch(`/api/jobs/${currentJob.job_id}/manual-erase/restore`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ page }),
    });
    const data = await readJson(response);
    if (!response.ok) throw new Error(data.detail || "恢复失败");
    applyCleanedEdit(data, `已恢复第 ${page} 页自动清痕结果，可直接整卷预览打印；如需按题打印请重新选择题目`);
  } catch (error) {
    notify(error.message, { tone: "error", panel: "clean" });
  } finally {
    setBusy(false);
  }
}

function applyCleanedEdit(data, message) {
  applyJobState(data, "clean", { firstPage: true });
  notify(message, { tone: "ok", panel: "clean" });
}

function pageQuestions(page) {
  return questions.filter((question) => question.page === page).sort(compareQuestions);
}

function getPage(page) {
  if (!currentJob) return null;
  const item = (currentJob.pages || []).find((item) => item.page === page);
  return item && questionPageGeometry(item);
}

function questionPageGeometry(page) {
  return {
    ...page,
    width: page.question_width || page.width,
    height: page.question_height || page.height,
  };
}

function normalizeQuestion(question, index) {
  return {
    ...question,
    bbox: question.bbox.map((value) => Number(value)),
    sort_index: index,
  };
}

function compareQuestions(a, b) {
  return a.page - b.page || a.bbox[1] - b.bbox[1] || a.bbox[0] - b.bbox[0] || a.sort_index - b.sort_index;
}

function unionBbox(bboxes) {
  return [
    Math.min(...bboxes.map((bbox) => bbox[0])),
    Math.min(...bboxes.map((bbox) => bbox[1])),
    Math.max(...bboxes.map((bbox) => bbox[2])),
    Math.max(...bboxes.map((bbox) => bbox[3])),
  ];
}

function clampBbox(bbox, width, height) {
  let [x1, y1, x2, y2] = bbox.map((value) => Math.round(value));
  const minSize = 24;
  x1 = Math.max(0, Math.min(width - minSize, x1));
  y1 = Math.max(0, Math.min(height - minSize, y1));
  x2 = Math.max(x1 + minSize, Math.min(width, x2));
  y2 = Math.max(y1 + minSize, Math.min(height, y2));
  return [x1, y1, x2, y2];
}

function clampMovedBbox(bbox, width, height) {
  let [x1, y1, x2, y2] = bbox.map((value) => Math.round(value));
  const boxWidth = x2 - x1;
  const boxHeight = y2 - y1;
  if (x1 < 0) {
    x2 -= x1;
    x1 = 0;
  }
  if (y1 < 0) {
    y2 -= y1;
    y1 = 0;
  }
  if (x2 > width) {
    x1 -= x2 - width;
    x2 = width;
  }
  if (y2 > height) {
    y1 -= y2 - height;
    y2 = height;
  }
  x1 = Math.max(0, Math.min(width - boxWidth, x1));
  y1 = Math.max(0, Math.min(height - boxHeight, y1));
  return [x1, y1, x1 + boxWidth, y1 + boxHeight];
}

function formatTime(timestamp, options = {}) {
  if (!timestamp) return "未知时间";
  const { short = false } = options;
  const date = new Date(Number(timestamp) * 1000);
  const pad = (value) => String(value).padStart(2, "0");
  const datePart = short
    ? `${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
    : `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  return `${datePart} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function maskPhone(phone) {
  const value = String(phone || "");
  if (value.length < 7) return value;
  return `${value.slice(0, 3)}****${value.slice(-4)}`;
}

function setBusy(busy, text, detail) {
  uploadForm.querySelector("button").disabled = busy;
  fullExportBtn.disabled = busy;
  chooseQuestionsBtn.disabled = busy;
  if (selectFullExportBtn) selectFullExportBtn.disabled = busy;
  if (addQuestionBtn) addQuestionBtn.disabled = busy || !currentSelectPageAvailable();
  if (mergeQuestionsBtn) mergeQuestionsBtn.disabled = busy || selected.size < 2;
  if (deleteQuestionsBtn) deleteQuestionsBtn.disabled = busy || selected.size < 1;
  regionExportBtn.disabled = busy || !printRegions.length;
  goDownloadBtn.disabled = busy || !currentPdfUrl;
  setProcessing(busy, text, detail);
}

function setProcessing(active, text, detail) {
  if (text) {
    statusEl.textContent = text;
    busyText.textContent = text;
  }
  if (busySub) busySub.textContent = active ? (detail || "请保持页面打开") : "请保持页面打开";
  busyOverlay.classList.toggle("hidden", !active);
}
