(() => {
  function csrfHeaders() {
    return {
      "Content-Type": "application/json",
      ...(window.pythonPracticeCsrfHeaders ? window.pythonPracticeCsrfHeaders() : {}),
    };
  }

  function renderReviewOnForm(form, reviewItems) {
    (reviewItems || []).forEach((item) => {
      const card = form.querySelector(`[data-question-id="${item.question_id}"]`);
      if (!card) return;
      card.classList.remove("is-correct", "is-wrong");
      card.classList.add(item.is_correct ? "is-correct" : "is-wrong");
      const box = card.querySelector(".question-feedback");
      if (!box) return;
      box.hidden = false;
      box.replaceChildren();

      const statusLine = document.createElement("strong");
      statusLine.textContent = item.is_correct
        ? `Chính xác (Đáp án ${item.correct_option})`
        : `Chưa chính xác (Bạn chọn: ${item.chosen_option || "Chưa chọn"} · Đáp án đúng: ${item.correct_option})`;
      const detailLine = document.createElement("p");
      detailLine.textContent = item.explanation;
      box.append(statusLine, detailLine);
      if (!item.is_correct && item.correct_explanation && item.correct_explanation !== item.explanation) {
        const correctLine = document.createElement("p");
        correctLine.className = "correct-note";
        correctLine.textContent = `Giải thích đáp án đúng: ${item.correct_explanation}`;
        box.append(correctLine);
      }
    });
  }

  const placementForm = document.querySelector("#placement-form");
  if (placementForm) {
    const submitBtn = document.querySelector("#submit-placement");
    const statusEl = document.querySelector("#placement-status");
    const resultBox = document.querySelector("#placement-result");
    const summaryCard = document.querySelector("#placement-summary-card");
    const recLinks = document.querySelector("#placement-rec-links");

    placementForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const answers = {};
      placementForm.querySelectorAll("fieldset[data-question-id]").forEach((card) => {
        const qid = card.dataset.questionId;
        const checked = card.querySelector('input[type="radio"]:checked');
        if (qid && checked) {
          answers[qid] = checked.value;
        }
      });

      if (Object.keys(answers).length < 8) {
        if (statusEl) {
          statusEl.className = "hint-status-msg danger";
          statusEl.textContent = `Bạn mới trả lời ${Object.keys(answers).length}/8 câu. Vui lòng chọn đủ tất cả các câu để định vị chính xác!`;
        }
        return;
      }

      if (submitBtn) submitBtn.disabled = true;
      if (statusEl) {
        statusEl.className = "hint-status-msg";
        statusEl.textContent = "Đang chấm bài và phân tích năng lực...";
      }

      try {
        const response = await fetch("/api/learning/placement/submit", {
          method: "POST",
          headers: csrfHeaders(),
          body: JSON.stringify({ answers }),
        });
        const payload = await response.json();
        if (!response.ok) {
          throw new Error(payload.detail || "Không thể chấm bài định vị.");
        }

        renderReviewOnForm(placementForm, payload.review);
        if (resultBox && summaryCard) {
          resultBox.hidden = false;
          summaryCard.replaceChildren();

          const title = document.createElement("h4");
          title.textContent = `Trình độ định vị: ${payload.assessed_level} · ${payload.level_name} (${payload.total_score}/${payload.max_score} điểm)`;
          const body = document.createElement("p");
          body.textContent = payload.summary_text;
          summaryCard.append(title, body);

          if (recLinks) {
            recLinks.replaceChildren();
            const dashBtn = document.createElement("a");
            dashBtn.className = "button primary";
            dashBtn.href = "/ui/dashboard";
            dashBtn.textContent = "Xem Bản đồ Năng lực & Lộ trình";
            const lvlBtn = document.createElement("a");
            lvlBtn.className = "button secondary";
            lvlBtn.href = `/ui/problems?level=${encodeURIComponent(payload.assessed_level)}`;
            lvlBtn.textContent = `Bắt đầu luyện bài cấp ${payload.assessed_level}`;
            recLinks.append(dashBtn, lvlBtn);
          }
        }
        if (statusEl) {
          statusEl.className = "hint-status-msg success";
          statusEl.textContent = `Đã lưu kết quả! Trình độ đề xuất của bạn là ${payload.assessed_level}.`;
        }
      } catch (err) {
        if (statusEl) {
          statusEl.className = "hint-status-msg danger";
          statusEl.textContent = err.message || "Có lỗi khi chấm bài định vị.";
        }
      } finally {
        if (submitBtn) submitBtn.disabled = false;
      }
    });
  }

  document.querySelectorAll(".concept-form").forEach((form) => {
    const moduleKey = form.dataset.moduleKey;
    const statusEl = form.querySelector(".concept-status");
    const submitBtn = form.querySelector('button[type="submit"]');

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const answers = {};
      form.querySelectorAll("fieldset[data-question-id]").forEach((card) => {
        const qid = card.dataset.questionId;
        const checked = card.querySelector('input[type="radio"]:checked');
        if (qid && checked) {
          answers[qid] = checked.value;
        }
      });

      const total = form.querySelectorAll("fieldset[data-question-id]").length;
      if (Object.keys(answers).length < total) {
        if (statusEl) {
          statusEl.className = "hint-status-msg danger";
          statusEl.textContent = `Vui lòng chọn đủ ${total}/${total} câu trước khi nộp.`;
        }
        return;
      }

      if (submitBtn) submitBtn.disabled = true;
      if (statusEl) {
        statusEl.className = "hint-status-msg";
        statusEl.textContent = "Đang chấm bài kiểm tra khái niệm...";
      }

      try {
        const response = await fetch(`/api/learning/concepts/${encodeURIComponent(moduleKey)}/submit`, {
          method: "POST",
          headers: csrfHeaders(),
          body: JSON.stringify({ answers }),
        });
        const payload = await response.json();
        if (!response.ok) {
          throw new Error(payload.detail || "Không thể chấm mô-đun khái niệm.");
        }
        renderReviewOnForm(form, payload.review);
        const badge = document.querySelector(`[data-module-badge="${moduleKey}"]`);
        if (badge) {
          badge.className = `status-pill ${payload.passed ? "success" : "danger"}`;
          badge.textContent = payload.passed
            ? `Đã đạt (${payload.score}/${payload.max_score})`
            : `Chưa đạt (${payload.score}/${payload.max_score})`;
        }
        if (statusEl) {
          statusEl.className = `hint-status-msg ${payload.passed ? "success" : "danger"}`;
          statusEl.textContent = payload.passed
            ? `Chúc mừng! Đạt ${payload.score}/${payload.max_score} (+${payload.xp_earned} XP). Tiến độ cấp độ đã được cập nhật.`
            : `Đạt ${payload.score}/${payload.max_score} (cần tối thiểu 2/${payload.max_score}). Hãy đọc giải thích bên trên rồi thử lại!`;
        }
      } catch (err) {
        if (statusEl) {
          statusEl.className = "hint-status-msg danger";
          statusEl.textContent = err.message || "Có lỗi khi nộp mô-đun.";
        }
      } finally {
        if (submitBtn) submitBtn.disabled = false;
      }
    });
  });
})();
