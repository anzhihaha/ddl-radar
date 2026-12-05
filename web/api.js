"use strict";

(() => {
  const API_BASE = "/api/deadlines";
  const COURSES_API = "/api/courses";
  const STATS_API = "/api/stats";
  const STATUS_MESSAGES = {
    503: "服务暂时不可用，请稍后重试",
  };

  async function requestJson(path, options = {}) {
    const headers = {
      Accept: "application/json",
      ...(options.headers || {}),
    };

    if (options.body !== undefined && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }

    let response;

    try {
      response = await fetch(path, { ...options, headers });
    } catch (error) {
      throw new Error("网络请求失败，请确认后端已启动。");
    }

    if (!response.ok) {
      let message =
        STATUS_MESSAGES[response.status] || `请求失败（${response.status}）`;

      if (!STATUS_MESSAGES[response.status]) {
        try {
          const body = await response.json();
          if (typeof body.detail === "string") {
            message = body.detail;
          } else if (Array.isArray(body.detail)) {
            message = "提交内容不合法，请检查标题、课程和截止时间。";
          }
        } catch (error) {
          // Keep the status-based fallback when the response is not JSON.
        }
      }

      const apiError = new Error(message);
      apiError.status = response.status;
      throw apiError;
    }

    if (response.status === 204) {
      return null;
    }

    return response.json();
  }

  function fetchDeadlines() {
    return requestJson(API_BASE, { cache: "no-store" });
  }

  function fetchCourses() {
    return requestJson(COURSES_API, { cache: "no-store" });
  }

  function fetchStats() {
    return requestJson(STATS_API, { cache: "no-store" });
  }

  function createRemoteDeadline(payload) {
    return requestJson(API_BASE, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  function deleteRemoteDeadline(id) {
    return requestJson(`${API_BASE}/${encodeURIComponent(id)}`, {
      method: "DELETE",
    });
  }

  window.DDLRadarApi = {
    fetchDeadlines,
    fetchCourses,
    fetchStats,
    createRemoteDeadline,
    deleteRemoteDeadline,
  };
})();
