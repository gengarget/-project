const elements = {
  m: document.getElementById("m"),
  n: document.getElementById("n"),
  k: document.getElementById("k"),
  j: document.getElementById("j"),
  s: document.getElementById("s"),
  mode: document.getElementById("mode"),
  profile: document.getElementById("profile"),
  quota: document.getElementById("quota"),
  quotaWrapper: document.getElementById("quota-wrapper"),
  numbers: document.getElementById("numbers"),
  randomBtn: document.getElementById("random-btn"),
  solveBtn: document.getElementById("solve-btn"),
  compareBtn: document.getElementById("compare-btn"),
  installBtn: document.getElementById("install-btn"),
  summary: document.getElementById("summary"),
  groups: document.getElementById("groups"),
  verification: document.getElementById("verification"),
  comparison: document.getElementById("comparison"),
  history: document.getElementById("history"),
};

let deferredInstallPrompt = null;

function getNumberField(id) {
  return Number(elements[id].value);
}

function parseNumbers() {
  return elements.numbers.value
    .split(/[\s,]+/)
    .map((value) => value.trim())
    .filter(Boolean)
    .map(Number);
}

function renderGroups(groups) {
  if (!groups.length) {
    elements.groups.innerHTML = "<div class='group-card'>No groups returned.</div>";
    return;
  }
  elements.groups.innerHTML = groups
    .map(
      (group, index) =>
        `<div class="group-card"><strong>Group ${index + 1}</strong><br /><code>${group.join(
          ", "
        )}</code></div>`
    )
    .join("");
}

function formatTuple(values) {
  return `[${values.join(", ")}]`;
}

function renderVerification(report) {
  if (!report) {
    elements.verification.innerHTML = "No verification yet.";
    elements.verification.className = "verification-card";
    return;
  }

  const statusClass = report.is_valid ? "verification-pass" : "verification-fail";
  const missingExamples = report.missing_examples
    .map(
      (example) => `
        <li>
          j-group ${formatTuple(example.j_group)}:
          covered ${example.covered_count}/${example.required_count};
          missing s-subsets ${example.missing_subsets.map(formatTuple).join(" ")}
        </li>
      `
    )
    .join("");
  const invalidGroups = report.invalid_groups
    .map(
      (issue) => `
        <li>
          group ${issue.group_index} ${formatTuple(issue.group)}:
          ${issue.reasons.join(" ")}
        </li>
      `
    )
    .join("");

  elements.verification.className = `verification-card ${statusClass}`;
  elements.verification.innerHTML = `
    <div class="verification-header">
      <strong>Verification ${report.status}</strong>
      <span class="verification-badge ${report.is_valid ? "pass" : "fail"}">
        ${report.is_valid ? "Correct" : "Needs review"}
      </span>
    </div>
    <div class="verification-grid">
      <div>Coverage units: ${report.covered_units}/${report.required_units}</div>
      <div>Coverage rate: ${(report.coverage_rate * 100).toFixed(2)}%</div>
      <div>j-groups satisfied: ${report.satisfied_j_group_count}/${report.j_group_count}</div>
      <div>Result groups checked: ${report.valid_group_count}/${report.checked_group_count}</div>
      <div>Failed j-groups: ${report.failed_j_group_count}</div>
      <div>Invalid groups: ${report.invalid_group_count}</div>
    </div>
    ${
      invalidGroups
        ? `<div class="verification-block"><strong>Invalid result groups</strong><ul>${invalidGroups}</ul></div>`
        : ""
    }
    ${
      missingExamples
        ? `<div class="verification-block"><strong>Missing coverage examples</strong><ul>${missingExamples}</ul></div>`
        : ""
    }
  `;
}

function renderSummary(response) {
  const { metadata, result_count, run_id } = response;
  elements.summary.innerHTML = `
    <strong>Run #${run_id}</strong><br />
    Profile: ${metadata.profile}<br />
    Result groups: ${result_count}<br />
    Strategy: ${metadata.strategy}<br />
    Lower bound estimate: ${metadata.lower_bound}<br />
    Runtime: ${metadata.runtime_ms} ms<br />
    Coverage verified: ${metadata.coverage_verified ? "Yes" : "No"}<br />
    Verification status: ${response.verification ? response.verification.status : "N/A"}<br />
    Groups removed by pruning: ${metadata.pruned_groups}<br />
    Repair improvements: ${metadata.repair_improvements}<br />
    Restarts used: ${metadata.restart_count}<br />
    Candidate groups considered: ${metadata.candidate_count}<br />
    Coverage targets: ${metadata.target_count}<br />
    Sampled candidates: ${metadata.sampled_candidates ? "Yes" : "No"}<br />
    Exact search eligible: ${metadata.exact_eligible ? "Yes" : "No"}<br />
    Exact search attempted: ${metadata.exact_attempted ? "Yes" : "No"}<br />
    Exact search succeeded: ${metadata.exact_succeeded ? "Yes" : "No"}<br />
    ${metadata.exact_skip_reason ? `Exact search note: ${metadata.exact_skip_reason}<br />` : ""}
    Export DB file: <code>${metadata.storage_name}.db</code>
  `;
}

function renderComparison(entries) {
  if (!entries.length) {
    elements.comparison.innerHTML = "<div class='summary-card'>No comparison yet.</div>";
    return;
  }
  elements.comparison.innerHTML = entries
    .map(
      (entry, index) => `
        <div class="comparison-card ${index === 0 ? "comparison-card-best" : ""}">
          <strong>${entry.profile}</strong><br />
          Result groups: ${entry.result_count}<br />
          Runtime: ${entry.metadata.runtime_ms} ms<br />
          Strategy: ${entry.metadata.strategy}<br />
          Candidates: ${entry.metadata.candidate_count}<br />
          Lower bound: ${entry.metadata.lower_bound}<br />
          Verified: ${entry.metadata.coverage_verified ? "Yes" : "No"}<br />
          Sampled: ${entry.metadata.sampled_candidates ? "Yes" : "No"}<br />
          Exact succeeded: ${entry.metadata.exact_succeeded ? "Yes" : "No"}
        </div>
      `
    )
    .join("");
}

async function loadHistory() {
  const response = await fetch("/api/runs");
  const runs = await response.json();
  if (!runs.length) {
    elements.history.innerHTML = "<div class='history-item'>No saved runs yet.</div>";
    return;
  }
  elements.history.innerHTML = runs
    .map(
      (run) => `
        <div class="history-item">
          <div><strong>${run.storage_name}</strong></div>
          <div class="history-meta">
            ${run.created_at} | mode=${run.mode} | results=${run.result_count}
          </div>
          <div><code>${run.numbers.join(", ")}</code></div>
          <div class="history-actions">
            <button type="button" onclick="viewRun(${run.run_id})">View</button>
            <button type="button" onclick="verifyRun(${run.run_id})">Verify</button>
            <button type="button" onclick="downloadRun(${run.run_id})">Export DB</button>
            <button type="button" onclick="deleteRun(${run.run_id})">Delete</button>
          </div>
        </div>
      `
    )
    .join("");
}

async function viewRun(runId) {
  const response = await fetch(`/api/runs/${runId}`);
  const run = await response.json();
  elements.summary.innerHTML = `
    <strong>Saved Run #${run.run_id}</strong><br />
    Storage name: ${run.storage_name}<br />
    Created at: ${run.created_at}<br />
    Parameters: m=${run.m}, n=${run.n}, k=${run.k}, j=${run.j}, s=${run.s}, mode=${run.mode}<br />
    Result groups: ${run.result_count}
  `;
  renderGroups(run.groups);
  await verifyRun(runId);
}

async function verifyRun(runId) {
  const response = await fetch(`/api/runs/${runId}/verify`);
  if (!response.ok) {
    elements.verification.innerHTML = "Verification failed.";
    elements.verification.className = "verification-card verification-fail";
    return;
  }
  const report = await response.json();
  renderVerification(report);
}

async function deleteRun(runId) {
  await fetch(`/api/runs/${runId}`, { method: "DELETE" });
  await loadHistory();
}

function downloadRun(runId) {
  window.open(`/api/runs/${runId}/download`, "_blank");
}

async function randomNumbers() {
  const response = await fetch("/api/select/random", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ m: getNumberField("m"), n: getNumberField("n") }),
  });
  const payload = await response.json();
  elements.numbers.value = payload.numbers.join(", ");
}

function buildPayload() {
  return {
    m: getNumberField("m"),
    n: getNumberField("n"),
    k: getNumberField("k"),
    j: getNumberField("j"),
    s: getNumberField("s"),
    mode: elements.mode.value,
    profile: elements.profile.value,
    quota: elements.mode.value === "AT_LEAST_T" ? getNumberField("quota") : null,
    numbers: parseNumbers(),
    allow_exact: true,
  };
}

async function solve() {
  const payload = buildPayload();

  const response = await fetch("/api/solve", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const error = await response.json();
    elements.summary.textContent = error.detail || "Solve failed.";
    return;
  }

  const result = await response.json();
  renderSummary(result);
  renderGroups(result.groups);
  renderVerification(result.verification);
  await loadHistory();
}

async function compareProfiles() {
  const response = await fetch("/api/compare", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(buildPayload()),
  });
  if (!response.ok) {
    const error = await response.json();
    elements.comparison.innerHTML = `<div class='summary-card'>${error.detail || "Comparison failed."}</div>`;
    return;
  }
  const result = await response.json();
  renderComparison(result.profiles);
}

function handleModeChange() {
  const showQuota = elements.mode.value === "AT_LEAST_T";
  elements.quotaWrapper.classList.toggle("hidden", !showQuota);
}

async function installApp() {
  if (!deferredInstallPrompt) {
    return;
  }
  deferredInstallPrompt.prompt();
  await deferredInstallPrompt.userChoice;
  deferredInstallPrompt = null;
  elements.installBtn.classList.add("hidden");
}

function registerPwaHelpers() {
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/service-worker.js");
    });
  }

  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    deferredInstallPrompt = event;
    elements.installBtn.classList.remove("hidden");
  });
}

elements.randomBtn.addEventListener("click", randomNumbers);
elements.solveBtn.addEventListener("click", solve);
elements.compareBtn.addEventListener("click", compareProfiles);
elements.installBtn.addEventListener("click", installApp);
elements.mode.addEventListener("change", handleModeChange);

handleModeChange();
loadHistory();
registerPwaHelpers();

window.viewRun = viewRun;
window.verifyRun = verifyRun;
window.deleteRun = deleteRun;
window.downloadRun = downloadRun;
