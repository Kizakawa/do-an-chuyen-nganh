(() => {
  const panel = document.querySelector(".editor-panel");
  if (!panel) return;

  const problemId = Number(panel.dataset.problemId);
  const problemSlug = panel.dataset.problemSlug;
  const functionName = panel.dataset.functionName;
  const exerciseType = panel.dataset.exerciseType || "coding";
  const ioMode = panel.dataset.ioMode || "function";
  const xpReward = Number(panel.dataset.xpReward || "100");
  const pyodideIndexUrl =
    panel.dataset.pyodideIndexUrl || "https://cdn.jsdelivr.net/pyodide/v0.26.2/full/";
  const initialCode = panel.dataset.initialCode || "";
  const source = document.querySelector("#source-code");
  const lineNumbers = document.querySelector("#line-numbers");
  const runSampleButton = document.querySelector("#run-public-samples");
  const submitButton = document.querySelector("#submit-code");
  const resetCodeButton = document.querySelector("#reset-code");
  const draftStatus = document.querySelector("#draft-status");
  const customArgsInput = document.querySelector("#custom-args-input");
  const customStdinInput = document.querySelector("#custom-stdin-input");
  const runCustomButton = document.querySelector("#run-custom-test");
  const customTestOutput = document.querySelector("#custom-test-output");
  const postAcCard = document.querySelector("#post-ac-card");
  const postAcTitle = document.querySelector("#post-ac-title");
  const postAcDetail = document.querySelector("#post-ac-detail");
  const message = document.querySelector("#submit-message");
  const state = document.querySelector("#submission-state");
  const resultBox = document.querySelector("#grading-result");
  const summary = document.querySelector("#result-summary");
  const publicResults = document.querySelector("#public-results");

  const quotaBadge = document.querySelector("#quota-badge");
  const quotaDetail = document.querySelector("#quota-detail");
  const hintButton = document.querySelector("#request-hint");
  const cooldownTimer = document.querySelector("#cooldown-timer");
  const hintMessage = document.querySelector("#hint-message");
  const hintList = document.querySelector("#hint-list");
  const fallbackBox = document.querySelector("#quota-fallback-box");
  const escalationForm = document.querySelector("#escalation-form");
  const escalationNote = document.querySelector("#escalation-note");
  const escalationStatus = document.querySelector("#escalation-status");
  const escalationList = document.querySelector("#escalation-list");

  const PYODIDE_INIT_TIMEOUT_MS = 60000;
  const CLIENT_SAMPLE_TIMEOUT_MS = 5000;

  const ERROR_MESSAGES = {
    authentication_required: "Vui lòng đăng nhập để tiếp tục.",
    invalid_or_expired_session: "Phiên đăng nhập đã hết hạn hoặc không hợp lệ. Vui lòng tải lại trang để đăng nhập.",
    csrf_validation_failed: "Phiên bảo mật CSRF không khớp. Vui lòng tải lại trang rồi thử lại.",
    cooldown_active: "Bạn vừa nhận gợi ý. Vui lòng chờ hết thời gian cooldown trước khi yêu cầu tiếp.",
    quota_exhausted: "Bạn đã sử dụng hết lượt gợi ý AI cho bài này. Hãy xem bài mẫu tương tự hoặc gửi câu hỏi cho Giảng viên bên dưới!",
    hints_disabled_for_exam: "Chế độ Kiểm tra: Trợ giảng AI đang tắt theo cấu hình của Giảng viên.",
    request_already_processing: "Hệ thống đang xử lý một yêu cầu gợi ý trước đó của bạn.",
    request_expired: "Yêu cầu gợi ý đã quá thời gian chờ. Bạn không bị trừ lượt, vui lòng thử lại.",
    worker_max_attempts_exceeded: "Worker xử lý gợi ý vượt quá số lần thử lại. Bạn không bị trừ lượt.",
    llm_worker_error: "Worker AI gặp sự cố tạm thời khi tạo gợi ý. Bạn không bị trừ lượt.",
    no_public_evidence_available: "Bài làm chỉ sai ở kiểm thử ẩn nên hệ thống không trích xuất dữ kiện để tránh lộ test ẩn.",
    insufficient_attempt: "Bạn chưa thử viết/sửa mã nguồn (đang nộp khung trống hoặc giữ nguyên mã lỗi gốc). Hãy tự thử một phiên bản trước để tránh mất lượt gợi ý!",
    all_passed: "Bài làm đã đạt toàn bộ kiểm thử nên không cần gợi ý sửa lỗi.",
    grading_pending: "Lượt chấm chưa hoàn tất. Vui lòng đợi kết quả chấm trước khi yêu cầu gợi ý.",
    grading_technical_error: "Lượt chấm gặp lỗi kỹ thuật nên chưa thể tạo gợi ý.",
    llm_busy: "Hệ thống trợ giảng AI đang xử lý tối đa luồng đồng thời. Vui lòng thử lại sau vài giây (bạn không bị trừ lượt).",
    hint_failure_rate_limited: "Bạn đã gặp lỗi tạo gợi ý nhiều lần liên tiếp. Vui lòng chờ một lát rồi thử lại (bạn không bị trừ lượt).",
    too_many_pending_submissions: "Bạn đang có quá nhiều bài nộp chờ chấm. Vui lòng đợi kết quả chấm xong rồi nộp tiếp.",
    login_rate_limited: "Đăng nhập sai quá số lần quy định. Vui lòng thử lại sau.",
  };

  let activeSubmissionId = null;
  let activeRunId = null;
  let activeRunEligibleForHint = false;
  let isRequestingHint = false;
  let sandboxFrame = null;
  let sandboxLoadPromise = null;
  let cancelActiveSampleRun = null;
  let pollTimerId = null;
  let currentQuota = {
    used_count: 0,
    max_quota: 3,
    remaining_count: 3,
    next_level: "KM",
    cooldown_remaining_seconds: 0,
    has_processing_request: false,
    hints_enabled: true,
  };
  let cooldownIntervalId = null;

  function syncLineNumbers() {
    if (!source || !lineNumbers) return;
    const count = Math.max(1, source.value.split("\n").length);
    const nums = [];
    for (let i = 1; i <= count; i += 1) {
      nums.push(i);
    }
    lineNumbers.textContent = nums.join("\n");
    lineNumbers.scrollTop = source.scrollTop;
  }

  function setState(text, kind = "neutral") {
    state.textContent = text;
    state.className = `status-pill ${kind}`;
  }

  function makeRequestKey() {
    if (window.crypto && typeof window.crypto.randomUUID === "function") {
      return window.crypto.randomUUID();
    }
    return `req-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  }

  function formatApiError(code, fallback) {
    if (!code) return fallback;
    return ERROR_MESSAGES[code] || code;
  }

  function formatHintError(code) {
    return formatApiError(code, "Không thể yêu cầu gợi ý.");
  }

  function updateHintButtonState() {
    if (!hintButton) return;
    const hintsDisabled = currentQuota.hints_enabled === false || currentQuota.max_quota <= 0;
    const canRequest =
      !hintsDisabled &&
      !isRequestingHint &&
      activeRunEligibleForHint &&
      currentQuota.remaining_count > 0 &&
      currentQuota.cooldown_remaining_seconds <= 0 &&
      !currentQuota.has_processing_request;
    hintButton.disabled = !canRequest;
    if (hintsDisabled) {
      hintButton.textContent = "AI đang tắt (Chế độ Kiểm tra)";
    } else if (currentQuota.remaining_count <= 0) {
      hintButton.textContent = "Đã hết lượt gợi ý AI";
    } else if (currentQuota.next_level) {
      hintButton.textContent = `Yêu cầu gợi ý (${currentQuota.next_level})`;
    } else {
      hintButton.textContent = "Yêu cầu gợi ý";
    }
    if (fallbackBox) {
      fallbackBox.hidden = hintsDisabled || currentQuota.remaining_count > 0;
    }
  }

  function startCooldownCountdown(seconds) {
    if (cooldownIntervalId) {
      window.clearInterval(cooldownIntervalId);
      cooldownIntervalId = null;
    }
    currentQuota.cooldown_remaining_seconds = Math.max(0, Number(seconds) || 0);
    if (!cooldownTimer) return;

    const tick = () => {
      if (currentQuota.cooldown_remaining_seconds <= 0) {
        cooldownTimer.hidden = true;
        cooldownTimer.textContent = "";
        if (cooldownIntervalId) {
          window.clearInterval(cooldownIntervalId);
          cooldownIntervalId = null;
        }
        updateHintButtonState();
        return;
      }
      cooldownTimer.hidden = false;
      cooldownTimer.textContent = `Chờ cooldown: ${currentQuota.cooldown_remaining_seconds}s`;
      currentQuota.cooldown_remaining_seconds -= 1;
      updateHintButtonState();
    };

    tick();
    if (currentQuota.cooldown_remaining_seconds > 0) {
      cooldownIntervalId = window.setInterval(tick, 1000);
    }
  }

  function renderQuota(quota) {
    if (!quota) return;
    currentQuota = quota;
    const hintsDisabled = quota.hints_enabled === false || quota.max_quota <= 0;
    if (quotaBadge) {
      if (hintsDisabled) {
        quotaBadge.textContent = "Chế độ Kiểm tra · AI tắt";
        quotaBadge.className = "status-pill danger";
      } else {
        quotaBadge.textContent = `Còn ${quota.remaining_count}/${quota.max_quota} lượt`;
        quotaBadge.className = `status-pill ${quota.remaining_count > 0 ? "neutral" : "warning"}`;
      }
    }
    if (quotaDetail) {
      if (hintsDisabled) {
        quotaDetail.textContent = "Bài này thuộc bài Kiểm tra thực hành nên trợ giảng AI đang tạm tắt theo cấu hình của Giảng viên.";
      } else if (quota.remaining_count <= 0) {
        quotaDetail.textContent = `Bạn đã sử dụng hết ${quota.max_quota}/${quota.max_quota} lượt gợi ý AI. Hãy xem bài mẫu tương tự hoặc nhờ Giảng viên hỗ trợ bên dưới (không trừ điểm).`;
      } else {
        const levelDesc =
          quota.next_level === "KM"
            ? "KM (Nhận diện vị trí và nguyên nhân lỗi)"
            : "KH (Định hướng bước kiểm tra và sửa bài)";
        quotaDetail.textContent = `Mức gợi ý tiếp theo: ${levelDesc}. Đã dùng ${quota.used_count}/${quota.max_quota} lượt (không trừ XP).`;
      }
    }
    startCooldownCountdown(quota.cooldown_remaining_seconds);
    updateHintButtonState();
  }

  async function sendHintRating(requestId, rating, feedbackButtons, noteEl) {
    feedbackButtons.forEach((b) => { b.disabled = true; });
    try {
      const resp = await fetch(`/api/hint-requests/${requestId}/feedback`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(window.pythonPracticeCsrfHeaders ? window.pythonPracticeCsrfHeaders() : {}),
        },
        body: JSON.stringify({ rating }),
      });
      if (!resp.ok) throw new Error("Không lưu được đánh giá.");
      feedbackButtons.forEach((b) => {
        b.classList.toggle("active", b.dataset.rating === rating);
        b.disabled = false;
      });
      if (noteEl) {
        noteEl.textContent = rating === "helpful" ? "Cảm ơn! Đã ghi nhận gợi ý hữu ích." : "Cảm ơn! Giảng viên sẽ xem lại gợi ý này.";
      }
    } catch (_) {
      feedbackButtons.forEach((b) => { b.disabled = false; });
      if (noteEl) noteEl.textContent = "Không gửi được đánh giá lúc này.";
    }
  }

  function createHintCard(item) {
    const card = document.createElement("article");
    const levelClass = (item.level || "KM").toLowerCase();
    card.className = `hint-card level-${levelClass}`;

    const header = document.createElement("div");
    header.className = "hint-card-header";
    const strong = document.createElement("strong");
    strong.textContent = `Gợi ý mức ${item.level}`;
    const meta = document.createElement("span");
    meta.textContent = `Lượt chấm #${item.grading_run_id} · ${item.model_id}`;
    header.append(strong, meta);

    const body = document.createElement("p");
    body.className = "hint-body";
    body.textContent = item.hint_text || "";

    const feedbackRow = document.createElement("div");
    feedbackRow.className = "hint-feedback-row";
    const fbLabel = document.createElement("span");
    fbLabel.className = "hint-feedback-label";
    fbLabel.textContent = "Gợi ý này có giúp ích không?";

    const btnHelpful = document.createElement("button");
    btnHelpful.type = "button";
    btnHelpful.className = `mini-btn fb-btn${item.student_rating === "helpful" ? " active" : ""}`;
    btnHelpful.dataset.rating = "helpful";
    btnHelpful.textContent = "Hữu ích";

    const btnUnhelpful = document.createElement("button");
    btnUnhelpful.type = "button";
    btnUnhelpful.className = `mini-btn fb-btn${item.student_rating === "unhelpful" ? " active" : ""}`;
    btnUnhelpful.dataset.rating = "unhelpful";
    btnUnhelpful.textContent = "Chưa rõ";

    const fbNote = document.createElement("span");
    fbNote.className = "hint-feedback-note";
    if (item.student_rating === "helpful") {
      fbNote.textContent = "Đã đánh giá: Hữu ích";
    } else if (item.student_rating === "unhelpful") {
      fbNote.textContent = "Đã đánh giá: Chưa rõ";
    }

    const reqId = item.request_id;
    const pair = [btnHelpful, btnUnhelpful];
    btnHelpful.addEventListener("click", () => sendHintRating(reqId, "helpful", pair, fbNote));
    btnUnhelpful.addEventListener("click", () => sendHintRating(reqId, "unhelpful", pair, fbNote));

    feedbackRow.append(fbLabel, btnHelpful, btnUnhelpful, fbNote);
    card.append(header, body, feedbackRow);
    return card;
  }

  function renderEscalations(items) {
    if (!escalationList) return;
    escalationList.replaceChildren();
    (items || []).forEach((esc) => {
      const box = document.createElement("article");
      box.className = `escalation-item status-${esc.status}`;
      const head = document.createElement("div");
      head.className = "hint-card-header";
      const label = document.createElement("strong");
      label.textContent = esc.status === "resolved" ? "Giảng viên đã phản hồi" : "Đang chờ Giảng viên xem xét";
      const badge = document.createElement("span");
      badge.className = `status-pill ${esc.status === "resolved" ? "success" : "warning"}`;
      badge.textContent = esc.status === "resolved" ? "Đã trả lời" : "Đang mở";
      head.append(label, badge);

      const note = document.createElement("p");
      note.className = "hint-body";
      note.textContent = `Câu hỏi của bạn: ${esc.student_note}`;
      box.append(head, note);

      if (esc.instructor_reply) {
        const reply = document.createElement("p");
        reply.className = "instructor-reply-box";
        reply.textContent = `Phản hồi GV: ${esc.instructor_reply}`;
        box.append(reply);
      }
      escalationList.append(box);
    });
  }

  function nextPollDelayMs(attempts) {
    if (attempts < 5) return 1000;
    if (attempts < 15) return 1500;
    return 2500;
  }

  async function pollHintRequest(requestId, attempts = 0) {
    if (attempts >= 90) throw new Error("Yêu cầu gợi ý chờ quá lâu. Vui lòng thử lại sau.");
    const response = await fetch(`/api/hint-requests/${requestId}`);
    if (!response.ok) throw new Error("Không đọc được trạng thái gợi ý.");
    const payload = await response.json();
    if (payload.status === "processing") {
      await new Promise((resolve) => window.setTimeout(resolve, nextPollDelayMs(attempts)));
      return pollHintRequest(requestId, attempts + 1);
    }
    return payload;
  }

  function renderHintList(hints) {
    if (!hintList) return;
    hintList.replaceChildren();
    (hints || []).forEach((item) => {
      hintList.append(createHintCard(item));
    });
  }

  async function loadProblemHints() {
    if (!problemSlug) return;
    try {
      const response = await fetch(`/api/problems/${problemSlug}/hints`);
      if (!response.ok) return;
      const payload = await response.json();
      renderQuota(payload.quota);
      renderHintList(payload.hints);
      renderEscalations(payload.escalations);
    } catch (_) {
      // Bỏ qua lỗi mạng tạm thời khi tải trạng thái ban đầu
    }
  }

  function clientErrorDiagnosticVi(statusName, errorSummary) {
    if (statusName === "passed" || statusName === "custom_ok") return null;
    if (statusName === "time_limit_exceeded") {
      return "Quá thời gian chạy: kiểm tra vòng lặp vô hạn (điều kiện dừng của `while`).";
    }
    const text = (errorSummary || "").toLowerCase();
    if (!text) return null;
    if (text.includes("indentationerror") || text.includes("indent")) {
      return "Lỗi thụt lề (IndentationError): các dòng trong hàm/vòng lặp cần thụt đều 4 dấu cách.";
    }
    if (text.includes("syntaxerror")) {
      return "Lỗi cú pháp (SyntaxError): kiểm tra dấu hai chấm `:`, ngoặc đóng mở và từ khóa Python.";
    }
    if (text.includes("zerodivisionerror")) {
      return "Lỗi chia cho 0 (ZeroDivisionError): kiểm tra trường hợp danh sách rỗng trước khi chia.";
    }
    if (text.includes("indexerror")) {
      return "Lỗi vượt chỉ số (IndexError): chỉ số vượt ngoài phạm vi danh sách hoặc danh sách đang rỗng.";
    }
    if (text.includes("nameerror")) {
      return "Lỗi chưa khai báo tên (NameError): kiểm tra chính tả tên biến hoặc thứ tự khai báo.";
    }
    if (text.includes("keyerror")) {
      return "Lỗi thiếu khóa (KeyError): hãy dùng `dict.get(key, 0)` hoặc kiểm tra `if key in d:`.";
    }
    if (text.includes("eoferror")) {
      return "Lỗi thiếu dữ liệu đầu vào (EOFError): kiểm tra số lần gọi `input()` (dùng `input().split()` nếu các số nằm trên cùng 1 dòng).";
    }
    if (text.includes("typeerror")) {
      return "Lỗi kiểu dữ liệu (TypeError): kiểm tra kiểu trả về, số tham số hàm hoặc phép toán khác kiểu.";
    }
    return null;
  }

  function renderTestCards(results) {
    publicResults.replaceChildren();
    results.forEach((item) => {
      const card = document.createElement("article");
      card.className = `test-result ${item.status === "passed" ? "passed" : "failed"}`;
      const heading = document.createElement("strong");
      heading.textContent = `Test ${item.test_index}: ${item.status}`;
      const details = document.createElement("pre");
      details.textContent =
        ioMode === "stdio"
          ? `stdin:\n${(item.args && item.args[0]) ?? ""}\nexpected stdout:\n${item.expected ?? ""}\nactual stdout:\n${item.actual ?? ""}`
          : `args = ${JSON.stringify(item.args)}\nexpected = ${JSON.stringify(item.expected)}\nactual = ${JSON.stringify(item.actual)}`;
      card.append(heading, details);
      if (item.stdout) {
        const out = document.createElement("pre");
        out.className = "stdout-box";
        out.textContent = `print() output:\n${item.stdout}`;
        card.append(out);
      }
      if (item.error_summary) {
        const error = document.createElement("p");
        error.textContent = item.error_summary;
        card.append(error);
      }
      const diag = item.diagnostic_vi || clientErrorDiagnosticVi(item.status, item.error_summary);
      if (diag) {
        const diagBox = document.createElement("p");
        diagBox.className = "diagnostic-vi";
        diagBox.textContent = `Chẩn đoán nhanh (miễn phí): ${diag}`;
        card.append(diagBox);
      }
      publicResults.append(card);
    });
  }

  function renderResult(payload) {
    const totals = payload.summary;
    resultBox.hidden = false;
    summary.textContent = `${totals.passed_count}/${totals.expected_test_count} test đạt.`;
    renderTestCards(payload.public_results);

    if (payload.status === "completed") {
      setState(payload.all_passed ? "Đạt" : "Chưa đạt", payload.all_passed ? "success" : "danger");
      activeSubmissionId = payload.submission_id;
      activeRunId = payload.grading_run_id;
      activeRunEligibleForHint = payload.all_passed === false;
      if (postAcCard) {
        if (payload.all_passed) {
          const usedHints = Number(currentQuota.used_count || 0);
          postAcCard.hidden = false;
          if (postAcTitle) {
            postAcTitle.textContent = `Hoàn thành ${totals.expected_test_count}/${totals.expected_test_count} kiểm thử (+${xpReward} XP)!`;
          }
          if (postAcDetail) {
            postAcDetail.textContent =
              usedHints === 0
                ? "Bạn đã tự giải hoàn chỉnh bài tập này và nhận 100% điểm XP."
                : `Bạn đã hoàn thành bài với ${usedHints} gợi ý sư phạm và vẫn nhận trọn 100% XP (học qua gợi ý không bị trừ điểm).`;
          }
        } else {
          postAcCard.hidden = true;
        }
      }
    } else if (payload.status === "technical_error") {
      setState("Lỗi kỹ thuật", "danger");
      message.textContent = "Không thể kết luận bài làm. Hãy thử lại sau.";
      activeRunEligibleForHint = false;
      if (postAcCard) postAcCard.hidden = true;
    }
    updateHintButtonState();
  }

  async function pollResult(submissionId, runId, attempts = 0) {
    if (attempts >= 90) {
      setState("Chờ quá lâu", "danger");
      message.textContent = "Lượt chấm chưa hoàn tất. Bạn có thể xem lại trong lịch sử.";
      submitButton.disabled = false;
      return;
    }
    try {
      const response = await fetch(`/api/submissions/${submissionId}/grading-runs/${runId}`);
      if (!response.ok) throw new Error("Không đọc được kết quả chấm.");
      const payload = await response.json();
      if (payload.status === "queued" || payload.status === "running") {
        setState(payload.status === "queued" ? "Đang chờ" : "Đang chấm");
        pollTimerId = window.setTimeout(
          () => pollResult(submissionId, runId, attempts + 1),
          nextPollDelayMs(attempts)
        );
        return;
      }
      renderResult(payload);
      submitButton.disabled = false;
    } catch (error) {
      setState("Lỗi kết nối", "danger");
      message.textContent = error.message;
      submitButton.disabled = false;
    }
  }

  function destroySandboxFrame() {
    if (sandboxFrame) {
      try {
        if (sandboxFrame.contentWindow) {
          sandboxFrame.contentWindow.postMessage({ type: "terminate" }, "*");
        }
      } catch (_) {}
      sandboxFrame.remove();
      sandboxFrame = null;
    }
    sandboxLoadPromise = null;
  }

  function ensureSandboxFrame() {
    if (sandboxFrame && sandboxFrame.isConnected && sandboxLoadPromise) {
      return sandboxLoadPromise;
    }
    destroySandboxFrame();
    const frame = document.createElement("iframe");
    frame.setAttribute("sandbox", "allow-scripts");
    frame.src = "/static/pyodide-sandbox.html";
    frame.hidden = true;
    frame.setAttribute("aria-hidden", "true");
    sandboxFrame = frame;
    sandboxLoadPromise = new Promise((resolve, reject) => {
      frame.addEventListener("load", () => resolve(frame), { once: true });
      frame.addEventListener(
        "error",
        () => reject(new Error("Không thể khởi tạo Pyodide sandbox iframe.")),
        { once: true }
      );
    });
    document.body.append(frame);
    return sandboxLoadPromise;
  }

  function runSamplesInWebWorker(sourceCode, fnName, examples) {
    return new Promise((resolve, reject) => {
      const runId = makeRequestKey();
      let settled = false;
      let execTimeoutId = null;
      let initTimeoutId = null;

      const clearTimers = () => {
        if (initTimeoutId) {
          window.clearTimeout(initTimeoutId);
          initTimeoutId = null;
        }
        if (execTimeoutId) {
          window.clearTimeout(execTimeoutId);
          execTimeoutId = null;
        }
      };

      const cleanup = () => {
        clearTimers();
        window.removeEventListener("message", onMessage);
        if (cancelActiveSampleRun) {
          cancelActiveSampleRun = null;
        }
      };

      const onMessage = (event) => {
        if (!sandboxFrame || event.source !== sandboxFrame.contentWindow) return;
        const data = event.data || {};
        if (data.runId !== runId) return;

        if (data.type === "ready") {
          if (initTimeoutId) {
            window.clearTimeout(initTimeoutId);
            initTimeoutId = null;
          }
          message.textContent = "Đang thực thi 3 test công khai trong Web Worker cô lập (giới hạn 5s)...";
          execTimeoutId = window.setTimeout(() => {
            if (settled) return;
            settled = true;
            cleanup();
            destroySandboxFrame();
            const tleResults = examples.map((t) => ({
              test_index: t.test_index,
              status: "time_limit_exceeded",
              args: t.args,
              expected: t.expected,
              actual: null,
              error_summary: "Vòng lặp quá 5 giây: Web Worker đã tự động ngắt để bảo vệ trình duyệt.",
            }));
            resolve(tleResults);
          }, CLIENT_SAMPLE_TIMEOUT_MS);
          return;
        }

        if (data.type === "done") {
          if (settled) return;
          settled = true;
          cleanup();
          if (data.ok) {
            resolve(data.results);
          } else {
            reject(new Error(data.error || "Lỗi chạy thử trên Web Worker."));
          }
        }
      };

      initTimeoutId = window.setTimeout(() => {
        if (settled) return;
        settled = true;
        cleanup();
        destroySandboxFrame();
        reject(new Error("Quá thời gian tải thư viện Pyodide từ CDN. Hãy kiểm tra kết nối mạng."));
      }, PYODIDE_INIT_TIMEOUT_MS);

      cancelActiveSampleRun = () => {
        if (settled) return;
        settled = true;
        cleanup();
        destroySandboxFrame();
        reject(new Error("Đã dừng chạy thử theo yêu cầu của bạn."));
      };

      window.addEventListener("message", onMessage);
      ensureSandboxFrame()
        .then((frame) => {
          if (settled || !frame.contentWindow) return;
          frame.contentWindow.postMessage(
            {
              runId,
              type: "run",
              sourceCode,
              functionName: fnName,
              examples,
              ioMode,
              pyodideIndexUrl,
            },
            "*"
          );
        })
        .catch((err) => {
          if (settled) return;
          settled = true;
          cleanup();
          destroySandboxFrame();
          reject(err);
        });
    });
  }

  if (runSampleButton && functionName) {
    runSampleButton.addEventListener("click", async () => {
      if (cancelActiveSampleRun) {
        cancelActiveSampleRun();
        return;
      }
      runSampleButton.textContent = "Dừng chạy thử";
      runSampleButton.classList.remove("secondary");
      runSampleButton.classList.add("danger");
      message.textContent = "Đang khởi tạo môi trường Pyodide Web Worker...";
      try {
        const examples = Array.from(document.querySelectorAll(".examples .example")).map((el) => ({
          test_index: Number(el.dataset.testIndex),
          args: JSON.parse(el.dataset.args || "[]"),
          expected: JSON.parse(el.dataset.expected || "null"),
        }));
        const results = await runSamplesInWebWorker(source.value, functionName, examples);
        const passed = results.filter((r) => r.status === "passed").length;
        resultBox.hidden = false;
        summary.textContent = `[Chạy thử Client Web Worker] ${passed}/${results.length} ví dụ công khai đạt.`;
        renderTestCards(results);
        setState(passed === results.length ? "Ví dụ đạt" : "Ví dụ chưa đạt", passed === results.length ? "success" : "danger");
        message.textContent = "Đã chạy thử trong Web Worker. Bấm 'Nộp bài' để chấm chính thức 8 test trên Judge0.";
      } catch (err) {
        message.textContent = err.message || "Lỗi khi chạy thử trên trình duyệt.";
      } finally {
        runSampleButton.textContent = "Chạy thử ví dụ (Client)";
        runSampleButton.classList.remove("danger");
        runSampleButton.classList.add("secondary");
      }
    });
  }

  const draftStorageKey = `py_practice_draft:${problemSlug}`;

  function saveDraft() {
    if (!source || !problemSlug) return;
    try {
      window.localStorage.setItem(draftStorageKey, source.value);
      if (draftStatus) draftStatus.textContent = "Đã tự lưu bản nháp cục bộ · Hỗ trợ Tab / Enter tự thụt lề";
    } catch (_) {}
  }

  function restoreDraftIfAny() {
    if (!source || !problemSlug || exerciseType === "parsons") return;
    try {
      const saved = window.localStorage.getItem(draftStorageKey);
      if (saved && saved.trim() && saved !== initialCode) {
        source.value = saved;
        if (draftStatus) draftStatus.textContent = "Đã khôi phục bản nháp gần nhất của bạn";
      }
    } catch (_) {}
  }

  if (resetCodeButton && source) {
    resetCodeButton.addEventListener("click", () => {
      source.value = initialCode;
      syncLineNumbers();
      try {
        window.localStorage.removeItem(draftStorageKey);
      } catch (_) {}
      if (draftStatus) draftStatus.textContent = "Đã khôi phục về mã ban đầu";
    });
  }

  if (runCustomButton && customTestOutput && (customArgsInput || customStdinInput)) {
    runCustomButton.addEventListener("click", async () => {
      let parsedArgs;
      if (ioMode === "stdio" && customStdinInput) {
        parsedArgs = [customStdinInput.value];
      } else {
        try {
          parsedArgs = JSON.parse(customArgsInput.value);
          if (!Array.isArray(parsedArgs)) {
            throw new Error("Đối số phải là một mảng JSON, ví dụ [[1, 2, 3]] hoặc [5].");
          }
        } catch (err) {
          customTestOutput.hidden = false;
          customTestOutput.className = "custom-output failed";
          customTestOutput.textContent = `Lỗi cú pháp JSON đối số: ${err.message}`;
          return;
        }
      }
      runCustomButton.disabled = true;
      customTestOutput.hidden = false;
      customTestOutput.className = "custom-output";
      customTestOutput.textContent = "Đang chạy thử trên Pyodide Web Worker...";
      try {
        const results = await runSamplesInWebWorker(source.value, functionName, [
          { test_index: 1, args: parsedArgs, expected: null, is_custom: true },
        ]);
        const res = results[0];
        const lines =
          ioMode === "stdio"
            ? [`stdin:\n${parsedArgs[0]}`]
            : [`Đối số: ${JSON.stringify(parsedArgs)}`];
        if (res.status === "custom_ok") {
          customTestOutput.className = "custom-output passed";
          lines.push(
            ioMode === "stdio"
              ? `stdout:\n${res.actual}`
              : `Giá trị trả về: ${JSON.stringify(res.actual)}`
          );
        } else {
          customTestOutput.className = "custom-output failed";
          lines.push(`Trạng thái: ${res.status}`);
          if (res.error_summary) lines.push(`Lỗi: ${res.error_summary}`);
          const diag = clientErrorDiagnosticVi(res.status, res.error_summary);
          if (diag) lines.push(`Chẩn đoán nhanh: ${diag}`);
        }
        if (res.stdout) {
          lines.push(`Console print():\n${res.stdout}`);
        }
        customTestOutput.textContent = lines.join("\n");
      } catch (err) {
        customTestOutput.className = "custom-output failed";
        customTestOutput.textContent = err.message || "Không thể chạy đối số tự nhập.";
      } finally {
        runCustomButton.disabled = false;
      }
    });
  }

  if (escalationForm && escalationNote) {
    escalationForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const note = escalationNote.value.trim();
      if (note.length < 5) {
        if (escalationStatus) {
          escalationStatus.className = "hint-status-msg danger";
          escalationStatus.textContent = "Vui lòng mô tả ngắn gọn câu hỏi (tối thiểu 5 ký tự).";
        }
        return;
      }
      const btn = document.querySelector("#submit-escalation");
      if (btn) btn.disabled = true;
      if (escalationStatus) {
        escalationStatus.className = "hint-status-msg";
        escalationStatus.textContent = "Đang gửi câu hỏi tới Giảng viên...";
      }
      try {
        const resp = await fetch(`/api/problems/${encodeURIComponent(problemSlug)}/escalate`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(window.pythonPracticeCsrfHeaders ? window.pythonPracticeCsrfHeaders() : {}),
          },
          body: JSON.stringify({
            student_note: note,
            submission_id: activeSubmissionId,
          }),
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.detail || "Không gửi được câu hỏi.");
        escalationNote.value = "";
        if (escalationStatus) {
          escalationStatus.className = "hint-status-msg success";
          escalationStatus.textContent = "Đã gửi tới Bảng theo dõi của Giảng viên!";
        }
        loadProblemHints();
      } catch (err) {
        if (escalationStatus) {
          escalationStatus.className = "hint-status-msg danger";
          escalationStatus.textContent = err.message || "Có lỗi khi gửi câu hỏi.";
        }
      } finally {
        if (btn) btn.disabled = false;
      }
    });
  }

  // Trình tương tác sắp xếp khối lệnh Parsons (kéo-thả & nút điều khiển thân thiện bàn phím)
  function initParsonsWorkspace() {
    if (exerciseType !== "parsons") return;
    const bankEl = document.querySelector("#parsons-bank");
    const solEl = document.querySelector("#parsons-solution");
    const resetBtn = document.querySelector("#parsons-reset");
    if (!bankEl || !solEl || !source) return;

    let allBlocks = [];
    try {
      allBlocks = JSON.parse(panel.dataset.parsonsBlocks || "[]");
    } catch (_) {
      allBlocks = [];
    }
    if (!allBlocks.length) return;

    let bankItems = allBlocks.map((b) => ({ id: b.id, code: b.code }));
    let solutionItems = [];

    function syncParsonsToEditor() {
      if (!solutionItems.length) {
        source.value = initialCode;
      } else {
        source.value =
          solutionItems
            .map((item) => `${"    ".repeat(item.indent)}${item.code}`)
            .join("\n") + "\n";
      }
      syncLineNumbers();
    }

    function renderParsons() {
      bankEl.replaceChildren();
      solEl.replaceChildren();

      if (!bankItems.length) {
        const empty = document.createElement("p");
        empty.className = "parsons-empty";
        empty.textContent = "Đã đưa toàn bộ khối sang vùng lời giải.";
        bankEl.append(empty);
      } else {
        bankItems.forEach((item, idx) => {
          const row = document.createElement("div");
          row.className = "parsons-item";
          const codeEl = document.createElement("code");
          codeEl.textContent = item.code;
          const addBtn = document.createElement("button");
          addBtn.type = "button";
          addBtn.className = "mini-btn primary-mini";
          addBtn.textContent = "+ Thêm";
          addBtn.addEventListener("click", () => {
            const [picked] = bankItems.splice(idx, 1);
            solutionItems.push({ ...picked, indent: 0 });
            renderParsons();
            syncParsonsToEditor();
          });
          row.append(codeEl, addBtn);
          bankEl.append(row);
        });
      }

      if (!solutionItems.length) {
        const empty = document.createElement("p");
        empty.className = "parsons-empty";
        empty.textContent = "Chưa có dòng lệnh nào. Bấm '+ Thêm' ở cột bên trái để lắp ghép hàm Python.";
        solEl.append(empty);
      } else {
        solutionItems.forEach((item, idx) => {
          const row = document.createElement("div");
          row.className = `parsons-item solution indent-${item.indent}`;
          const codeEl = document.createElement("code");
          codeEl.textContent = `${"· ".repeat(item.indent)}${item.code}`;
          const controls = document.createElement("div");
          controls.className = "parsons-controls";

          const makeBtn = (label, title, disabled, onClick) => {
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "mini-btn";
            btn.textContent = label;
            btn.title = title;
            btn.disabled = disabled;
            btn.addEventListener("click", onClick);
            return btn;
          };

          controls.append(
            makeBtn("←", "Bớt thụt lề", item.indent <= 0, () => {
              item.indent = Math.max(0, item.indent - 1);
              renderParsons();
              syncParsonsToEditor();
            }),
            makeBtn("→", "Thụt lề thêm 4 dấu cách", item.indent >= 4, () => {
              item.indent = Math.min(4, item.indent + 1);
              renderParsons();
              syncParsonsToEditor();
            }),
            makeBtn("↑", "Chuyển lên", idx === 0, () => {
              [solutionItems[idx - 1], solutionItems[idx]] = [solutionItems[idx], solutionItems[idx - 1]];
              renderParsons();
              syncParsonsToEditor();
            }),
            makeBtn("↓", "Chuyển xuống", idx === solutionItems.length - 1, () => {
              [solutionItems[idx + 1], solutionItems[idx]] = [solutionItems[idx], solutionItems[idx + 1]];
              renderParsons();
              syncParsonsToEditor();
            }),
            makeBtn("×", "Trả về kho khối", false, () => {
              const [removed] = solutionItems.splice(idx, 1);
              bankItems.push({ id: removed.id, code: removed.code });
              renderParsons();
              syncParsonsToEditor();
            })
          );

          row.append(codeEl, controls);
          solEl.append(row);
        });
      }
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        bankItems = allBlocks.map((b) => ({ id: b.id, code: b.code }));
        solutionItems = [];
        renderParsons();
        syncParsonsToEditor();
      });
    }

    renderParsons();
  }

  if (source) {
    restoreDraftIfAny();
    syncLineNumbers();
    source.addEventListener("input", () => {
      syncLineNumbers();
      saveDraft();
    });
    source.addEventListener("scroll", () => {
      if (lineNumbers) lineNumbers.scrollTop = source.scrollTop;
    });
    source.addEventListener("keydown", (event) => {
      if (event.key === "Tab") {
        event.preventDefault();
        const start = source.selectionStart;
        const end = source.selectionEnd;
        if (event.shiftKey) {
          const lineStart = source.value.lastIndexOf("\n", start - 1) + 1;
          if (source.value.slice(lineStart, lineStart + 4) === "    ") {
            source.value = source.value.slice(0, lineStart) + source.value.slice(lineStart + 4);
            source.selectionStart = Math.max(lineStart, start - 4);
            source.selectionEnd = Math.max(lineStart, end - 4);
          }
        } else {
          source.value = `${source.value.slice(0, start)}    ${source.value.slice(end)}`;
          source.selectionStart = source.selectionEnd = start + 4;
        }
        syncLineNumbers();
        saveDraft();
      } else if (event.key === "Enter") {
        const start = source.selectionStart;
        const end = source.selectionEnd;
        const lineStart = source.value.lastIndexOf("\n", start - 1) + 1;
        const currentLine = source.value.slice(lineStart, start);
        const indentMatch = currentLine.match(/^(\s*)/);
        let nextIndent = indentMatch ? indentMatch[1] : "";
        if (currentLine.trimEnd().endsWith(":")) {
          nextIndent += "    ";
        }
        event.preventDefault();
        const insertion = `\n${nextIndent}`;
        source.value = source.value.slice(0, start) + insertion + source.value.slice(end);
        source.selectionStart = source.selectionEnd = start + insertion.length;
        syncLineNumbers();
        saveDraft();
      }
    });
  }

  initParsonsWorkspace();

  submitButton.addEventListener("click", async () => {
    if (pollTimerId) {
      window.clearTimeout(pollTimerId);
      pollTimerId = null;
    }
    submitButton.disabled = true;
    activeSubmissionId = null;
    activeRunId = null;
    activeRunEligibleForHint = false;
    updateHintButtonState();
    message.textContent = "";
    if (hintMessage) hintMessage.textContent = "";
    resultBox.hidden = true;
    setState("Đang gửi");
    try {
      const response = await fetch("/api/submissions", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(window.pythonPracticeCsrfHeaders ? window.pythonPracticeCsrfHeaders() : {}),
        },
        body: JSON.stringify({problem_id: problemId, source_code: source.value}),
      });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(formatApiError(payload.detail, "Không thể nộp bài."));
      }
      setState("Đang chờ");
      pollResult(payload.submission_id, payload.grading_run_id);
    } catch (error) {
      setState("Nộp thất bại", "danger");
      message.textContent = error.message;
      submitButton.disabled = false;
    }
  });

  if (hintButton) {
    hintButton.addEventListener("click", async () => {
      if (!activeSubmissionId || !activeRunId || isRequestingHint) return;
      isRequestingHint = true;
      updateHintButtonState();
      if (hintMessage) {
        hintMessage.className = "hint-status-msg";
        hintMessage.textContent = "Đang tạo và kiểm duyệt gợi ý...";
      }
      try {
        const response = await fetch(`/api/submissions/${activeSubmissionId}/hints`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(window.pythonPracticeCsrfHeaders ? window.pythonPracticeCsrfHeaders() : {}),
          },
          body: JSON.stringify({
            grading_run_id: activeRunId,
            request_key: makeRequestKey(),
          }),
        });
        let payload = await response.json();
        if (!response.ok) {
          if (typeof payload.remaining_count === "number") {
            currentQuota.remaining_count = payload.remaining_count;
            currentQuota.used_count = Math.max(0, currentQuota.max_quota - payload.remaining_count);
          }
          if (payload.retry_after_seconds) {
            startCooldownCountdown(payload.retry_after_seconds);
          }
          throw new Error(formatHintError(payload.error_code || payload.detail));
        }
        if (payload.status === "processing") {
          if (hintMessage) hintMessage.textContent = "Gợi ý đang chờ worker AI xử lý...";
          payload = await pollHintRequest(payload.request_id);
        }
        if (payload.quota) {
          renderQuota(payload.quota);
        }
        if (payload.status === "succeeded" && payload.hint_text) {
          if (hintMessage) {
            hintMessage.className = "hint-status-msg success";
            hintMessage.textContent = `Đã lưu gợi ý mức ${payload.level}.`;
          }
          if (hintList) {
            hintList.append(createHintCard(payload));
          }
        } else {
          if (hintMessage) {
            hintMessage.className = "hint-status-msg danger";
            hintMessage.textContent = `Không tạo được gợi ý hợp lệ (${formatHintError(payload.error_code)}) — bạn không bị trừ lượt.`;
          }
        }
      } catch (error) {
        if (hintMessage) {
          hintMessage.className = "hint-status-msg danger";
          hintMessage.textContent = error.message;
        }
      } finally {
        isRequestingHint = false;
        updateHintButtonState();
      }
    });
  }

  loadProblemHints();
})();
