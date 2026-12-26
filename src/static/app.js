const elements = {
  notice: document.querySelector("#notice"),
  error: document.querySelector("#error"),
  groupForm: document.querySelector("#group-form"),
  groupName: document.querySelector("#group-name"),
  groupSelect: document.querySelector("#group-select"),
  workspace: document.querySelector("#workspace"),
  memberForm: document.querySelector("#member-form"),
  memberName: document.querySelector("#member-name"),
  memberList: document.querySelector("#member-list"),
  expenseForm: document.querySelector("#expense-form"),
  description: document.querySelector("#expense-description"),
  amount: document.querySelector("#expense-amount"),
  payer: document.querySelector("#expense-payer"),
  equalOptions: document.querySelector("#equal-options"),
  customOptions: document.querySelector("#custom-options"),
  balances: document.querySelector("#balances"),
  settlements: document.querySelector("#settlements"),
  expenses: document.querySelector("#expenses"),
  summaryExpenses: document.querySelector("#summary-expenses"),
  summaryMembers: document.querySelector("#summary-members"),
  summaryTransfers: document.querySelector("#summary-transfers"),
  expenseCount: document.querySelector("#expense-count"),
  todayLabel: document.querySelector("#today-label"),
  connectionStatus: document.querySelector("#connection-status"),
};

let groups = [];
let members = [];
let selectedGroupId = "";
let noticeTimer;
const unavailableMessage = "Sunucuya şu an ulaşılamıyor. Birkaç saniye bekleyip tekrar deneyin.";

function showNotice(message) {
  clearTimeout(noticeTimer);
  elements.error.hidden = true;
  elements.notice.textContent = message;
  elements.notice.hidden = false;
  noticeTimer = setTimeout(() => {
    elements.notice.hidden = true;
  }, 3500);
}

function showError(message) {
  clearTimeout(noticeTimer);
  elements.notice.hidden = true;
  elements.error.textContent = message;
  elements.error.hidden = false;
}

function formatCents(cents) {
  const amount = Math.abs(cents);
  const lira = String(Math.floor(amount / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const kurus = String(amount % 100).padStart(2, "0");
  return `${cents < 0 ? "-" : ""}${lira},${kurus} ₺`;
}

function parseMoney(value) {
  const normalized = value.trim();
  const match = normalized.match(/^(\d+)(?:[,.](\d{1,2}))?$/);
  if (!match) {
    throw new Error("Tutarı 150,75 veya 150.75 biçiminde girin.");
  }
  const lira = BigInt(match[1]);
  const kurus = BigInt((match[2] || "").padEnd(2, "0"));
  const cents = lira * 100n + kurus;
  if (cents <= 0n || cents > 1_000_000_000n) {
    throw new Error("Tutar 0,01 ₺ ile 10.000.000,00 ₺ arasında olmalıdır.");
  }
  return Number(cents);
}

function errorMessage(detail) {
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        const location = Array.isArray(item.loc) ? item.loc.join(" → ") : "";
        return location ? `${location}: ${item.msg}` : item.msg;
      })
      .filter(Boolean)
      .join(" ");
  }
  return "İşlem tamamlanamadı. Lütfen tekrar deneyin.";
}

async function updateConnectionStatus() {
  try {
    const response = await fetch("/health");
    const healthy = response.ok;
    elements.connectionStatus.classList.toggle("connection-status-offline", !healthy);
    elements.connectionStatus.lastChild.textContent = healthy
      ? " Bağlantı aktif"
      : " Bağlantı bekleniyor";
  } catch {
    elements.connectionStatus.classList.add("connection-status-offline");
    elements.connectionStatus.lastChild.textContent = " Bağlantı bekleniyor";
  }
}

async function request(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
  });
  let body = null;
  if (response.status !== 204) {
    try {
      body = await response.json();
    } catch {
      throw new Error(unavailableMessage);
    }
  }
  if (!response.ok) {
    throw new Error(errorMessage(body && body.detail));
  }
  return body;
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) {
    node.className = className;
  }
  if (text !== undefined) {
    node.textContent = text;
  }
  return node;
}

function emptyMessage(container, message) {
  container.replaceChildren(element("p", "empty-state", message));
}

function memberById(id) {
  return members.find((member) => member.id === id);
}

function memberInitials(name) {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toLocaleUpperCase("tr-TR");
}

function renderGroups() {
  const previous = selectedGroupId;
  elements.groupSelect.replaceChildren(new Option("Grup seçin", ""));
  groups.forEach((group) => {
    elements.groupSelect.add(new Option(group.name, String(group.id)));
  });
  if (groups.some((group) => String(group.id) === previous)) {
    elements.groupSelect.value = previous;
  }
}

function renderMembers() {
  elements.memberList.replaceChildren();
  elements.payer.replaceChildren(new Option("Üye seçin", ""));
  elements.equalOptions.replaceChildren();
  elements.customOptions.replaceChildren();

  if (members.length === 0) {
    elements.memberList.append(element("li", "empty-state", "Henüz üye eklenmedi."));
    return;
  }

  members.forEach((member) => {
    const chip = element("li", "member-chip");
    chip.append(
      element("span", "member-avatar", memberInitials(member.name)),
      element("span", "", member.name),
    );
    elements.memberList.append(chip);
    elements.payer.add(new Option(member.name, String(member.id)));

    const equalLabel = element("label", "check-row");
    const equalInput = document.createElement("input");
    equalInput.type = "checkbox";
    equalInput.value = String(member.id);
    equalInput.checked = true;
    equalLabel.append(equalInput, element("span", "", member.name));
    elements.equalOptions.append(equalLabel);

    const customRow = element("label", "custom-share-row");
    const customName = element("span", "", member.name);
    const customInput = document.createElement("input");
    customInput.type = "text";
    customInput.inputMode = "decimal";
    customInput.placeholder = "Pay (₺)";
    customInput.dataset.memberId = String(member.id);
    customInput.setAttribute("aria-label", `${member.name} payı (₺)`);
    customRow.append(customName, customInput);
    elements.customOptions.append(customRow);
  });
}

function renderBalances(balances) {
  elements.balances.replaceChildren();
  if (balances.length === 0) {
    const row = element("tr");
    const cell = element("td", "empty-state", "Bu grupta henüz bakiye yok.");
    cell.colSpan = 3;
    row.append(cell);
    elements.balances.append(row);
    return;
  }
  balances.forEach((balance) => {
    const row = element("tr");
    row.append(element("td", "", balance.name));
    const state = balance.balance_cents > 0
      ? "alacaklı"
      : balance.balance_cents < 0
        ? "borçlu"
        : "hesap kapalı";
    const amount = balance.balance_cents === 0
      ? "0,00 ₺"
      : formatCents(balance.balance_cents);
    row.append(element(
      "td",
      balance.balance_cents > 0 ? "positive" : balance.balance_cents < 0 ? "negative" : "",
      state,
    ));
    row.append(element(
      "td",
      balance.balance_cents > 0 ? "positive" : balance.balance_cents < 0 ? "negative" : "",
      amount,
    ));
    elements.balances.append(row);
  });
}

function renderSettlements(transfers) {
  elements.settlements.replaceChildren();
  if (transfers.length === 0) {
    emptyMessage(elements.settlements, "Şu an kapatılması gereken bir borç yok.");
    return;
  }
  transfers.forEach((transfer) => {
    const row = element("div", "settlement-row");
    const text = `${transfer.from_name} → ${transfer.to_name}: ${formatCents(
      transfer.amount_cents,
    )}`;
    row.append(element("span", "settlement-transfer", text));
    const button = element("button", "button button-secondary button-small", "Ödendi");
    button.type = "button";
    button.addEventListener("click", () => recordSettlement(transfer, button));
    row.append(button);
    elements.settlements.append(row);
  });
}

function renderExpenses(expenses) {
  elements.expenses.replaceChildren();
  elements.expenseCount.textContent = `${expenses.length} kayıt`;
  if (expenses.length === 0) {
    emptyMessage(elements.expenses, "Henüz harcama eklenmedi.");
    return;
  }
  [...expenses].reverse().forEach((expense) => {
    const payer = memberById(expense.paid_by);
    const row = element("div", "expense-row");
    const main = element("div", "expense-main");
    const icon = element("span", "expense-icon", "₺");
    const details = element("div", "expense-details");
    details.append(element("div", "expense-description", expense.description));
    details.append(element(
      "div",
      "expense-meta",
      `${payer ? payer.name : "Bilinmeyen üye"} ödedi · ${expense.expense_date}`,
    ));
    main.append(icon, details);
    row.append(main, element("span", "expense-amount", formatCents(expense.amount_cents)));
    elements.expenses.append(row);
  });
}

async function loadGroupData() {
  elements.workspace.hidden = !selectedGroupId;
  if (!selectedGroupId) {
    return;
  }
  const base = `/groups/${selectedGroupId}`;
  const [memberData, expenseData, balanceData, settlementData] = await Promise.all([
    request(`${base}/members`),
    request(`${base}/expenses`),
    request(`${base}/balances`),
    request(`${base}/settlements/suggest`),
  ]);
  members = memberData;
  renderMembers();
  renderExpenses(expenseData);
  renderBalances(balanceData);
  renderSettlements(settlementData);
  const totalExpenses = expenseData.reduce(
    (total, expense) => total + expense.amount_cents,
    0,
  );
  elements.summaryExpenses.textContent = formatCents(totalExpenses);
  elements.summaryMembers.textContent = String(memberData.length);
  elements.summaryTransfers.textContent = String(settlementData.length);
}

async function loadGroups(preferredId = "") {
  groups = await request("/groups");
  if (preferredId && groups.some((group) => String(group.id) === String(preferredId))) {
    selectedGroupId = String(preferredId);
  } else if (!groups.some((group) => String(group.id) === selectedGroupId)) {
    selectedGroupId = "";
  }
  renderGroups();
  elements.groupSelect.value = selectedGroupId;
  await loadGroupData();
}

async function recordSettlement(transfer, button) {
  button.disabled = true;
  try {
    await request(`/groups/${selectedGroupId}/settlements`, {
      method: "POST",
      body: JSON.stringify({
        from_member_id: transfer.from_member_id,
        to_member_id: transfer.to_member_id,
        amount_cents: transfer.amount_cents,
      }),
    });
    await loadGroupData();
    showNotice("Ödeme kaydedildi, bakiyeler güncellendi.");
  } catch (error) {
    showError(error.message);
  } finally {
    button.disabled = false;
  }
}

elements.groupForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const group = await request("/groups", {
      method: "POST",
      body: JSON.stringify({ name: elements.groupName.value }),
    });
    elements.groupForm.reset();
    await loadGroups(group.id);
    showNotice("Grup oluşturuldu.");
  } catch (error) {
    showError(error.message);
  }
});

elements.groupSelect.addEventListener("change", async () => {
  selectedGroupId = elements.groupSelect.value;
  try {
    await loadGroupData();
    elements.error.hidden = true;
  } catch (error) {
    showError(error.message);
  }
});

elements.memberForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selectedGroupId) {
    return;
  }
  try {
    await request(`/groups/${selectedGroupId}/members`, {
      method: "POST",
      body: JSON.stringify({ name: elements.memberName.value }),
    });
    elements.memberForm.reset();
    await loadGroupData();
    showNotice("Üye eklendi.");
  } catch (error) {
    showError(error.message);
  }
});

document.querySelectorAll('input[name="split-type"]').forEach((radio) => {
  radio.addEventListener("change", () => {
    const isCustom = document.querySelector('input[name="split-type"]:checked').value
      === "custom";
    elements.equalOptions.hidden = isCustom;
    elements.customOptions.hidden = !isCustom;
  });
});

elements.expenseForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selectedGroupId) {
    return;
  }
  if (!elements.payer.value) {
    showError("Ödeyeni seçin.");
    return;
  }
  try {
    const splitType = document.querySelector('input[name="split-type"]:checked').value;
    const body = {
      description: elements.description.value,
      amount_cents: parseMoney(elements.amount.value),
      paid_by: Number(elements.payer.value),
      split_type: splitType,
    };
    if (splitType === "equal") {
      body.participant_ids = [...elements.equalOptions.querySelectorAll(
        'input[type="checkbox"]:checked',
      )].map((input) => Number(input.value));
    } else {
      body.shares = [...elements.customOptions.querySelectorAll("input")]
        .filter((input) => input.value.trim() !== "")
        .map((input) => ({
          member_id: Number(input.dataset.memberId),
          amount_cents: parseMoney(input.value),
        }));
    }
    await request(`/groups/${selectedGroupId}/expenses`, {
      method: "POST",
      body: JSON.stringify(body),
    });
    elements.expenseForm.reset();
    document.querySelector('input[name="split-type"][value="equal"]').checked = true;
    elements.equalOptions.hidden = false;
    elements.customOptions.hidden = true;
    renderMembers();
    await loadGroupData();
    showNotice("Harcama kaydedildi.");
  } catch (error) {
    showError(error.message);
  }
});

elements.todayLabel.textContent = new Intl.DateTimeFormat("tr-TR", {
  day: "numeric",
  month: "long",
  year: "numeric",
}).format(new Date());

updateConnectionStatus();
setInterval(updateConnectionStatus, 30000);
loadGroups().catch((error) => showError(error.message));
