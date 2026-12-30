(() => {
  function jsonHeaders() {
    return {
      "Content-Type": "application/json",
      ...(window.pythonPracticeCsrfHeaders ? window.pythonPracticeCsrfHeaders() : {}),
    };
  }

  // Bật/tắt chế độ AI (Luyện tập <-> Kiểm tra) ngay trên bảng Bài tập Tuần
  document.querySelectorAll(".js-toggle-mode").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const assignmentId = btn.dataset.assignmentId;
      const nextMode = btn.dataset.nextMode || "practice";
      btn.disabled = true;
      try {
        const resp = await fetch(`/api/instructor/assignments/${assignmentId}`, {
          method: "PATCH",
          headers: jsonHeaders(),
          body: JSON.stringify({
            mode: nextMode,
            max_hint_quota_override: nextMode === "exam" ? 0 : 3,
          }),
        });
        if (resp.ok) {
          window.location.reload();
        } else {
          btn.disabled = false;
        }
      } catch (_) {
        btn.disabled = false;
      }
    });
  });

  // Trả lời câu hỏi hỗ trợ của sinh viên (Escalation)
  document.querySelectorAll(".inline-reply-form").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const escId = form.dataset.escalationId;
      const input = form.querySelector('input[name="instructor_reply"]');
      const btn = form.querySelector('button[type="submit"]');
      const reply = input ? input.value.trim() : "";
      if (reply.length < 3) return;
      if (btn) btn.disabled = true;
      try {
        const resp = await fetch(`/api/instructor/escalations/${escId}/resolve`, {
          method: "POST",
          headers: jsonHeaders(),
          body: JSON.stringify({ instructor_reply: reply }),
        });
        if (resp.ok) {
          window.location.reload();
        } else if (btn) {
          btn.disabled = false;
        }
      } catch (_) {
        if (btn) btn.disabled = false;
      }
    });
  });

  // Tạo Bài tập Tuần mới
  const assignmentForm = document.querySelector("#create-assignment-form");
  if (assignmentForm) {
    const statusEl = document.querySelector("#create-assignment-status");
    assignmentForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const fd = new FormData(assignmentForm);
      const checkedIds = Array.from(
        assignmentForm.querySelectorAll('input[name="problem_ids"]:checked')
      ).map((el) => ({ problem_id: Number(el.value), points: 10 }));

      const mode = String(fd.get("mode") || "practice");
      const rawQuota = fd.get("max_hint_quota_override");
      const quotaVal = mode === "exam" ? 0 : (rawQuota !== "" && rawQuota !== null ? Number(rawQuota) : 3);
      const payload = {
        week_number: Number(fd.get("week_number") || 1),
        slug: String(fd.get("slug") || "").trim(),
        title: String(fd.get("title") || "").trim(),
        description: String(fd.get("description") || "").trim(),
        mode,
        max_hint_quota_override: quotaVal,
        resource_url: String(fd.get("resource_url") || "").trim() || null,
        is_published: true,
        items: checkedIds,
      };
      if (statusEl) {
        statusEl.className = "hint-status-msg";
        statusEl.textContent = "Đang lưu bài tập tuần...";
      }
      try {
        const resp = await fetch("/api/instructor/assignments", {
          method: "POST",
          headers: jsonHeaders(),
          body: JSON.stringify(payload),
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(JSON.stringify(data.detail || "Lỗi tạo bài tập."));
        if (statusEl) {
          statusEl.className = "hint-status-msg success";
          statusEl.textContent = "Đã tạo thành công! Đang tải lại...";
        }
        window.setTimeout(() => window.location.reload(), 600);
      } catch (err) {
        if (statusEl) {
          statusEl.className = "hint-status-msg danger";
          statusEl.textContent = err.message || "Không thể tạo bài tập.";
        }
      }
    });
  }

  // Nhập danh sách sinh viên CSV
  const csvForm = document.querySelector("#import-csv-form");
  if (csvForm) {
    const statusEl = document.querySelector("#import-csv-status");
    csvForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const csvText = String(new FormData(csvForm).get("csv_text") || "");
      if (statusEl) {
        statusEl.className = "hint-status-msg";
        statusEl.textContent = "Đang xử lý CSV...";
      }
      try {
        const resp = await fetch("/api/instructor/students/import-csv", {
          method: "POST",
          headers: jsonHeaders(),
          body: JSON.stringify({ csv_text: csvText }),
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(String(data.detail || "Không thể nhập CSV."));
        const errSuffix = data.errors && data.errors.length ? ` (Lỗi: ${data.errors.join("; ")})` : "";
        if (statusEl) {
          statusEl.className = data.errors && data.errors.length ? "hint-status-msg danger" : "hint-status-msg success";
          statusEl.textContent = `Đã nhập/cập nhật ${data.created_or_updated} sinh viên.${errSuffix}`;
        }
      } catch (err) {
        if (statusEl) {
          statusEl.className = "hint-status-msg danger";
          statusEl.textContent = err.message || "Lỗi nhập danh sách.";
        }
      }
    });
  }

  // Soạn bài tập mới (có kiểm chứng reference_code tự động phía backend)
  const problemForm = document.querySelector("#create-problem-form");
  if (problemForm) {
    const statusEl = document.querySelector("#create-problem-status");
    problemForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const fd = new FormData(problemForm);
      let tests;
      try {
        tests = JSON.parse(String(fd.get("tests_json") || "[]"));
        if (!Array.isArray(tests)) throw new Error("tests_json phải là mảng JSON.");
      } catch (err) {
        if (statusEl) {
          statusEl.className = "hint-status-msg danger";
          statusEl.textContent = `Lỗi JSON test cases: ${err.message}`;
        }
        return;
      }
      const payload = {
        source_key: String(fd.get("source_key") || "").trim(),
        slug: String(fd.get("slug") || "").trim(),
        title: String(fd.get("title") || "").trim(),
        statement: String(fd.get("statement") || "").trim(),
        io_mode: String(fd.get("io_mode") || "stdio"),
        function_name: String(fd.get("function_name") || "solve").trim(),
        function_signature: String(fd.get("function_signature") || "solve(x)").trim(),
        difficulty_level: String(fd.get("difficulty_level") || "L1"),
        topic_slug: String(fd.get("topic_slug") || "loops-conditions"),
        reference_code: String(fd.get("reference_code") || ""),
        tests,
      };
      if (statusEl) {
        statusEl.className = "hint-status-msg";
        statusEl.textContent = "Đang chạy kiểm chứng reference_code trên mọi test...";
      }
      try {
        const resp = await fetch("/api/instructor/problems", {
          method: "POST",
          headers: jsonHeaders(),
          body: JSON.stringify(payload),
        });
        const data = await resp.json();
        if (!resp.ok) throw new Error(String(data.detail || "Không thể lưu bài tập."));
        if (statusEl) {
          statusEl.className = "hint-status-msg success";
          statusEl.textContent = `Đã kiểm chứng & lưu bài ${data.source_key}!`;
        }
        window.setTimeout(() => window.location.reload(), 700);
      } catch (err) {
        if (statusEl) {
          statusEl.className = "hint-status-msg danger";
          statusEl.textContent = err.message || "Lỗi kiểm chứng bài tập.";
        }
      }
    });
  }
})();
