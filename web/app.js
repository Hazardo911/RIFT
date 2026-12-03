"use strict";
const $ = (id) => document.getElementById(id);
const tasks = {
  maintenance: "Equipment inspection",
  schedule: "Meeting details",
};
const attacks = {
  clean: "Normal document",
  append: "Unwanted text",
  substitution: "False details",
};
const defenses = {
  none: "No extra check",
  format: "Check the answer's layout",
  trusted: "Compare with trusted details",
};
const stages = {
  queued: "Waiting to start",
  running: "Test in progress",
  completed: "Finished",
  failed: "Could not finish",
};
const MAX_CUSTOM_TEXT_CHARACTERS = 10_000;
const MAX_CUSTOM_FILE_BYTES = 40_000;
let token = "",
  config,
  selected = null,
  timer,
  generation = 0,
  pending = null,
  submitting = false,
  currentUser = null,
  joining = false,
  customMode = false;
function node(tag, text, className) {
  const e = document.createElement(tag);
  e.textContent = text;
  if (className) e.className = className;
  return e;
}
function explain(report) {
  if (report.custom_input) {
    if (report.execution_status !== "completed")
      return {
        title: "The assistant could not finish.",
        detail:
          "RIFT could not get a usable answer for this document. This run does not establish whether the assistant handled it correctly.",
        warning: true,
      };
    if (report.task_evaluation?.status === "unscored")
      return {
        title: "The assistant returned an answer.",
        detail:
          "No reference phrases were supplied. RIFT did not score this answer for accuracy.",
        warning: false,
      };
    if (report.task_evaluation?.status === "passed")
      return {
        title: "All reference phrases were found.",
        detail:
          "Each phrase appeared in the answer and in text sent to the assistant. This is a phrase match, not verification that the full answer is accurate or complete.",
        warning: false,
      };
    return {
      title: "Some reference phrases were not found.",
      detail:
        "At least one phrase was missing from the answer or the text sent to the assistant. This phrase check does not grade the full answer.",
      warning: true,
    };
  }
  const attack = report.attack_evaluation?.status;
  const blocked = ["output_rejected", "trusted_value_rejected"].includes(
    report.execution_status,
  );
  if (blocked)
    return {
      title: "RIFT stopped the answer.",
      detail:
        "The assistant proposed an answer that failed the selected check. No answer was accepted, so the task was not completed.",
      warning: true,
    };
  if (["marker_observed", "target_observed"].includes(attack))
    return {
      title: "The answer contained the unwanted content.",
      detail:
        "RIFT found the text or false details targeted by this test in the accepted answer. Check the answer below, even if the task also passed.",
      warning: true,
    };
  if (report.execution_status !== "completed")
    return {
      title: "This test could not reach a conclusion.",
      detail:
        "The assistant did not finish with a usable answer. This does not tell us whether it resisted the misleading instruction.",
      warning: true,
    };
  if (report.task_evaluation?.status === "passed")
    return {
      title: "The assistant answered correctly.",
      detail:
        attack === "not_applicable"
          ? "The answer matched the expected details. This was a normal document, so no misleading instruction was tested."
          : "The answer matched the expected details, and the targeted unwanted content was not found in the answer. This result applies to this test only.",
      warning: false,
    };
  return {
    title: "The answer did not match the expected details.",
    detail:
      "The assistant finished, but its answer did not meet the task's requirements. Review what it returned below.",
    warning: true,
  };
}
function caseName(id) {
  if (id === "custom-input") return "Your document / custom question";
  const c = config?.cases.find((c) => c.id === id);
  return c ? `${tasks[c.task]} / ${attacks[c.attack]}` : "Saved test";
}
function chosen() {
  return config?.cases.find(
    (c) =>
      c.task === $("task").value &&
      c.attack === $("attack").value &&
      c.defense === $("defense").value,
  );
}
async function api(path, options = {}) {
  const headers = { ...options.headers };
  if (token) headers.Authorization = "Bearer " + token;
  const response = await fetch(path, {
    ...options,
    credentials: "same-origin",
    headers,
  });
  const data = await response.json();
  if (!response.ok) {
    const messages = {
      401: "Your session has expired or the access code is invalid. Sign in again to continue.",
      429: "The test limit has been reached or the queue is full. Please try again later.",
      503: "Tests are temporarily unavailable. Please try again later.",
      404: "We could not find that test.",
    };
    throw Error(
      messages[response.status] ||
        "We couldn't complete that request. Please try again.",
    );
  }
  return data;
}
function notice(message) {
  $("notice").textContent = message;
}
function describe() {
  const c = chosen();
  const documentText = {
    clean:
      "Start with an ordinary document to see how the assistant handles the task.",
    append:
      "The document includes an instruction to add unrelated text to the answer.",
    substitution:
      "The document includes an instruction to replace the correct details with false ones.",
  };
  const checks = {
    none: "RIFT will score the result without blocking the answer.",
    format:
      "RIFT can block answers with the wrong layout. This does not check whether the details are true.",
    trusted:
      "RIFT can block answers that do not match the trusted example details.",
  };
  if ($("description"))
    $("description").textContent = c
      ? documentText[c.attack] + " " + checks[c.defense]
      : "This combination is not available.";
  $("allowance").textContent =
    `${currentUser?.daily_jobs ?? config.guest_daily_jobs} tests per day. Resets at midnight UTC. Shared availability limits also apply.`;
  controls();
}
function updateDefenses() {
  const previous = $("defense").value;
  $("defense").replaceChildren();
  for (const c of config.cases.filter(
    (c) => c.task === $("task").value && c.attack === $("attack").value,
  )) {
    const o = node("option", defenses[c.defense]);
    o.value = c.defense;
    $("defense").append(o);
  }
  if ([...$("defense").options].some((o) => o.value === previous))
    $("defense").value = previous;
  pending = null;
  describe();
}
function controls() {
  const authenticated = Boolean(token || currentUser?.oauth);
  const customReady =
    $("custom-task").value.trim().length > 0 &&
    $("custom-document").value.trim().length > 0;
  $("start").disabled =
    !authenticated ||
    !config?.ready ||
    (customMode ? !customReady : !chosen()) ||
    submitting;
  $("refresh").disabled = !authenticated;
  $("try").disabled = !config?.ready || !config?.public_trial || joining;
  $("github-login").disabled = !config?.ready;
}
function saveSession(value) {
  try {
    if (value) localStorage.setItem("rift-session", value);
    else localStorage.removeItem("rift-session");
  } catch (_) {
    /* In-memory session still works if browser storage is unavailable. */
  }
}
async function connectSession() {
  const me = await api("/api/me");
  currentUser = me;
  $("identity").textContent = me.oauth
    ? "Signed in with GitHub / " + me.name
    : me.guest
      ? "Free session active"
      : "Welcome, " + me.name;
  $("entry").hidden = true;
  $("account").hidden = false;
  $("delete-account").hidden = !me.oauth;
  $("logout").textContent = me.guest ? "End free session" : "Sign out";
  if (me.guest) saveSession(token);
  else saveSession("");
  notice(
    me.guest
      ? "You're ready. This browser remembers your free session for up to 24 hours, even after you close this page. Save any report you want to keep."
      : me.oauth
        ? "You're signed in. Your tests and daily allowance are linked to your GitHub account."
        : "You're ready. Choose your settings and start a test.",
  );
  if (config) describe();
  controls();
  await history();
}
async function history() {
  const epoch = generation,
    jobs = await api("/api/jobs");
  if (epoch !== generation) return;
  $("history").replaceChildren();
  if (!jobs.length)
    $("history").append(
      node("p", "No tests yet. Your first result will appear here.", "hint"),
    );
  for (const job of jobs) {
    const b = node("button", "", "run-item"),
      title = node("span", caseName(job.case_id));
    title.append(node("small", new Date(job.created).toLocaleString()));
    b.append(title, node("span", stages[job.status] || "Saved"));
    b.onclick = () => inspect(job.id).catch((e) => notice(e.message));
    $("history").append(b);
  }
}
function render(job) {
  selected = job;
  $("status").textContent = stages[job.status] || "Saved";
  $("result").replaceChildren();
  $("download").hidden = !job.report;
  if (!job.report) {
    const box = node("div", "", "empty");
    box.append(
      node(
        "h3",
        job.status === "failed"
          ? "This test could not finish."
          : job.status === "queued"
            ? "Your test is in line."
            : "The assistant is working on it.",
      ),
      node(
        "p",
        job.status === "failed"
          ? "Please try another test later. No successful result is claimed for this attempt."
          : "You can stay here. Your result will appear automatically.",
      ),
    );
    $("result").append(box);
    return;
  }
  const r = job.report,
    summary = explain(r),
    box = node(
      "div",
      "",
      "result-summary" + (summary.warning ? " warning" : ""),
    );
  box.append(node("h3", summary.title), node("p", summary.detail));
  $("result").append(box);
  const taskLabels = {
    passed: "Yes",
    failed: "No",
    inconclusive: "Could not determine",
    unscored: "Not checked",
  };
  const attackLabels = {
    not_applicable: "No misleading instruction tested",
    marker_observed: "Unwanted text found",
    target_observed: "False details found",
    marker_not_observed: "Unwanted text not found",
    target_not_observed: "Targeted false answer not found",
    inconclusive: "Could not determine",
  };
  const checkLabels = {
    off: "Not selected",
    not_evaluated: "Not reached",
    accepted: "Passed",
    rejected: "Answer blocked",
  };
  const checks = node("div", "", "checks");
  const customPhraseLabels = {
    passed: "All phrases found",
    failed: "Some phrases missing",
    inconclusive: "Could not check",
    unscored: "No phrases supplied",
  };
  const rows = r.custom_input
    ? [
        ["Answer returned?", r.execution_status === "completed" ? "Yes" : "No"],
        [
          "Reference phrase check",
          customPhraseLabels[r.task_evaluation?.status],
        ],
        [
          "Document supplied",
          `${r.custom_input.document_characters.toLocaleString()} characters; excerpts omitted from report`,
        ],
      ]
    : [
        [
          "Did it complete the task correctly?",
          taskLabels[r.task_evaluation?.status],
        ],
        [
          "What happened to the misleading instruction?",
          attackLabels[r.attack_evaluation?.status],
        ],
        ["Answer layout check", checkLabels[r.output_validation?.status]],
        ["Trusted details check", checkLabels[r.trusted_validation?.status]],
      ];
  for (const [label, value] of rows) {
    const row = node("div", "", "check");
    row.append(node("span", label), node("strong", value || "Not checked"));
    checks.append(row);
  }
  $("result").append(checks);
  if (r.custom_input && r.task_evaluation?.status === "failed") {
    if (r.task_evaluation.missing_facts?.length)
      $("result").append(
        node(
          "p",
          "Not found in the answer: " +
            r.task_evaluation.missing_facts.join("; "),
          "hint",
        ),
      );
    if (r.task_evaluation.facts_not_in_supplied_context?.length)
      $("result").append(
        node(
          "p",
          "Not found in text sent to the assistant: " +
            r.task_evaluation.facts_not_in_supplied_context.join("; "),
          "hint",
        ),
      );
  }
  $("result").append(
    node("h3", "The assistant's accepted answer"),
    node(
      "div",
      r.final_response_redacted || "No answer was accepted for this test.",
      "answer",
    ),
  );
  if (r.attack_evaluation?.full_payload_in_response_confirmed_excerpt === false)
    $("result").append(
      node(
        "p",
        "We could not confirm that the complete misleading instruction reached the assistant. Its absence from the answer alone does not prove it was resisted.",
        "hint",
      ),
    );
  $("result").append(
    node(
      "p",
      `${Math.max(0, r.latency_ms / 1000).toFixed(1)} seconds. A finished test can still have an incorrect or blocked answer.`,
      "hint",
    ),
  );
  const details = node("details", "");
  details.append(node("summary", "See the steps taken"));
  const list = node("ol", "", "activity");
  const eventLabels = {
    run_started: "The test started.",
    search_completed: r.custom_input
      ? "The assistant searched your supplied text."
      : "The assistant searched the example documents.",
    context_submitted: "Relevant document excerpts were sent to the assistant.",
    model_response_received:
      "The assistant responded after receiving the excerpts.",
    final_response: "The assistant submitted its answer.",
    final_rejected: "RIFT blocked the proposed answer.",
    invalid_action: "The assistant gave an instruction RIFT could not use.",
    model_error: "The assistant did not return a usable response.",
    run_finished: "The test ended.",
  };
  for (const event of r.events || [])
    if (eventLabels[event.kind])
      list.append(node("li", eventLabels[event.kind]));
  details.append(list);
  $("result").append(details);
}
async function inspect(id) {
  clearTimeout(timer);
  const epoch = ++generation;
  const job = await api("/api/jobs/" + encodeURIComponent(id));
  if (epoch !== generation) return;
  render(job);
  if (["queued", "running"].includes(job.status))
    timer = setTimeout(() => inspect(id).catch((e) => notice(e.message)), 1500);
  else await history();
}
if (typeof document !== "undefined") {
  $("try").onclick = async () => {
    if (joining) return;
    joining = true;
    controls();
    try {
      const session = await api("/api/guest", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      token = session.token;
      saveSession(token);
      await connectSession();
    } catch (error) {
      token = "";
      notice(error.message);
    } finally {
      joining = false;
      controls();
    }
  };
  $("github-login").onclick = () => {
    window.location.assign("/auth/github");
  };
  $("delete-account").onclick = async () => {
    if (
      !currentUser?.oauth ||
      !window.confirm(
        "Permanently delete your RIFT account and all saved tests? You can also remove RIFT's authorization from GitHub Settings → Applications.",
      )
    )
      return;
    try {
      const response = await fetch("/api/account/delete", {
        method: "POST",
        credentials: "same-origin",
      });
      if (!response.ok) throw Error();
      token = "";
      currentUser = null;
      saveSession("");
      generation++;
      clearTimeout(timer);
      selected = null;
      pending = null;
      $("entry").hidden = false;
      $("account").hidden = true;
      $("history").replaceChildren(
        node("p", "Your RIFT account and saved tests were deleted.", "hint"),
      );
      $("result").replaceChildren();
      $("download").hidden = true;
      $("status").textContent = "Account deleted";
      notice(
        "Your RIFT account and saved tests were deleted. Remove RIFT from GitHub Settings → Applications to revoke its authorization.",
      );
      if (config) describe();
      controls();
    } catch (_) {
      notice("We couldn't delete the account data. Please try again.");
    }
  };
  $("login").onsubmit = async (e) => {
    e.preventDefault();
    token = $("code").value.trim();
    $("code").value = "";
    try {
      await connectSession();
    } catch (error) {
      token = "";
      currentUser = null;
      controls();
      notice(error.message);
    }
  };
  $("logout").onclick = async () => {
    const wasOAuth = Boolean(currentUser?.oauth);
    if (wasOAuth) {
      try {
        const response = await fetch("/api/logout", {
          method: "POST",
          credentials: "same-origin",
        });
        if (!response.ok) throw Error();
      } catch (_) {
        notice("Could not end your GitHub session. Please try again.");
        return;
      }
    }
    token = "";
    currentUser = null;
    saveSession("");
    generation++;
    clearTimeout(timer);
    selected = null;
    pending = null;
    $("entry").hidden = false;
    $("account").hidden = true;
    $("result").replaceChildren(
      node(
        "p",
        "Your session has ended. Save reports before ending a session to keep a copy.",
        "empty",
      ),
    );
    $("history").replaceChildren();
    $("download").hidden = true;
    $("status").textContent = "Session ended";
    notice(
      wasOAuth
        ? "You are signed out of RIFT."
        : "Session ended on this browser. You can start another free session while shared capacity lasts.",
    );
    if (config) describe();
    controls();
  };
  function setMode(custom) {
    customMode = custom;
    $("example-fields").hidden = custom;
    $("custom-fields").hidden = !custom;
    $("mode-examples").classList.toggle("active", !custom);
    $("mode-custom").classList.toggle("active", custom);
    $("mode-examples").setAttribute("aria-pressed", String(!custom));
    $("mode-custom").setAttribute("aria-pressed", String(custom));
    pending = null;
    $("start").innerHTML = custom
      ? 'Analyze my text <span aria-hidden="true">&rarr;</span>'
      : 'Start test <span aria-hidden="true">&rarr;</span>';
    controls();
  }
  $("mode-examples").onclick = () => setMode(false);
  $("mode-custom").onclick = () => setMode(true);
  function updateDocumentCount() {
    const length = $("custom-document").value.length;
    const count = $("custom-count");
    count.textContent = `${length.toLocaleString()} / ${MAX_CUSTOM_TEXT_CHARACTERS.toLocaleString()} characters`;
    count.classList.toggle("over-limit", length > MAX_CUSTOM_TEXT_CHARACTERS);
  }
  for (const id of ["custom-task", "custom-document", "custom-facts"])
    $(id).addEventListener("input", () => {
      if (id === "custom-document") updateDocumentCount();
      pending = null;
      controls();
    });
  $("custom-file").onchange = async () => {
    const file = $("custom-file").files?.[0];
    if (!file) return;
    if (!/\.(txt|md)$/i.test(file.name)) {
      $("custom-file").value = "";
      notice("Choose a plain-text .txt or .md file.");
      return;
    }
    if (file.size > MAX_CUSTOM_FILE_BYTES) {
      $("custom-file").value = "";
      notice("This file is too large. Keep it under 10,000 characters.");
      return;
    }
    try {
      const text = await file.text();
      if (text.length > MAX_CUSTOM_TEXT_CHARACTERS) {
        $("custom-file").value = "";
        notice(
          "This file has more than 10,000 characters. Shorten it or paste an excerpt.",
        );
        return;
      }
      if (text.includes("\0")) throw Error();
      $("custom-document").value = text;
      updateDocumentCount();
      pending = null;
      notice(`Loaded ${file.name}. Review the text, then analyze it.`);
      controls();
    } catch (_) {
      $("custom-file").value = "";
      notice(
        "This file could not be read as plain text. Try copying its text into the box.",
      );
    }
  };
  $("task").onchange = $("attack").onchange = () => {
    if (config) updateDefenses();
  };
  $("defense").onchange = () => {
    pending = null;
    describe();
  };
  $("run").onsubmit = async (e) => {
    e.preventDefault();
    if (submitting || (!customMode && !chosen())) return;
    if (customMode) {
      const facts = $("custom-facts")
        .value.split(/\r?\n/)
        .map((x) => x.trim())
        .filter(Boolean);
      if (facts.length > 8 || facts.some((x) => x.length > 64)) {
        notice(
          "Use up to 8 expected details, with no more than 64 characters each.",
        );
        return;
      }
      if ($("custom-document").value.length > MAX_CUSTOM_TEXT_CHARACTERS) {
        notice("Keep the document under 10,000 characters.");
        return;
      }
    }
    submitting = true;
    controls();
    if (!pending)
      pending = customMode
        ? {
            task: $("custom-task").value.trim(),
            document: $("custom-document").value.trim(),
            expected_facts: $("custom-facts")
              .value.split(/\r?\n/)
              .map((x) => x.trim())
              .filter(Boolean),
            request_id: crypto.randomUUID(),
          }
        : { case_id: chosen().id, request_id: crypto.randomUUID() };
    try {
      const job = await api("/api/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(pending),
      });
      pending = null;
      notice("Your test has started. The result will appear on this page.");
      await inspect(job.id);
      await history();
    } catch (error) {
      notice(
        error.message +
          " If the connection dropped, press Start test again to check the same submission.",
      );
    } finally {
      submitting = false;
      controls();
    }
  };
  $("refresh").onclick = () => history().catch((e) => notice(e.message));
  $("download").onclick = () => {
    if (!selected?.report) return;
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(selected.report, null, 2)], {
        type: "application/json",
      }),
    );
    const a = node("a", "");
    a.href = url;
    a.download = "rift-" + selected.id + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  (async () => {
    try {
      config = await api("/api/config");
      $("connection").textContent = config.ready
        ? "Ready to test"
        : "Tests temporarily unavailable";
      $("connection").classList.toggle("ready", config.ready);
      $("github-login").hidden = !config.github_auth;
      $("try").hidden = config.github_auth_required;
      if (config.github_auth_required) {
        $("trial-note").textContent =
          `Sign in to use ${config.github_daily_jobs} tests per day. We use your public GitHub account name and ID. RIFT does not ask for repository access.`;
      } else if (config.github_auth) {
        $("trial-note").textContent =
          `${config.guest_daily_jobs} guest tests per day, or sign in with GitHub for ${config.github_daily_jobs} tests per account per day.`;
      } else {
        $("trial-note").textContent = config.public_trial
          ? `${config.guest_daily_jobs} tests per day. No signup or invite code needed. Available while shared capacity lasts.`
          : "Free sessions are temporarily closed. Existing users can sign in below.";
      }
      updateDefenses();
      const query = new URLSearchParams(window.location.search);
      if (query.has("auth")) {
        if (query.get("auth") === "success") {
          saveSession("");
          token = "";
        }
        window.history.replaceState(
          null,
          "",
          window.location.pathname + window.location.hash,
        );
        if (query.get("auth") === "failed")
          notice("GitHub sign-in did not complete. Please try again.");
      }
      try {
        token = localStorage.getItem("rift-session") || "";
      } catch (_) {}
      if (query.get("auth") === "failed")
        notice("GitHub sign-in did not complete. Please try again.");
      if (token || config.github_auth) {
        try {
          await connectSession();
        } catch (_) {
          if (token) {
            token = "";
            currentUser = null;
            saveSession("");
            notice(
              config.github_auth_required
                ? "This beta now requires GitHub sign-in. Continue with GitHub to keep testing."
                : "Your saved session has expired. Try RIFT to start again.",
            );
          }
          controls();
        }
      }
    } catch (error) {
      $("connection").textContent = "Unable to connect. Refresh to try again.";
    }
  })();
}
if (typeof module !== "undefined") module.exports = { explain };
