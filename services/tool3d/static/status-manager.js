const API = '/api/status-manager';
const sceneBody = document.getElementById('scene-list');
const statusHead = document.getElementById('status-head');
const statusBody = document.getElementById('status-list');
const accountBody = document.getElementById('account-list');
const activityBody = document.getElementById('activity-list');
const pageError = document.getElementById('page-error');
const detailError = document.getElementById('detail-error');
const accountError = document.getElementById('account-error');
let scenes = [];
let selectedKey = '';
let statuses = [];
let tagClasses = [];
let accountStats = null;
let selectedAccount = '';
let activeView = 'scenes';
let accountRequest = 0;
let accountLoading = false;

function localDateValue() {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

function setText(id, value) {
  document.getElementById(id).textContent = value;
}

function formatNumber(value) {
  return Number(value || 0).toLocaleString('vi-VN');
}

function addCell(row, value, className = '') {
  const cell = document.createElement('td');
  cell.textContent = value || '—';
  if (className) cell.className = className;
  row.appendChild(cell);
  return cell;
}

function showError(element, message) {
  element.textContent = message;
  element.hidden = !message;
}

async function getJson(url) {
  const response = await fetch(url, { cache: 'no-store' });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
  return data;
}

function renderOverview(totals) {
  setText('total-scenes', formatNumber(totals.scene_count));
  setText('total-ids', formatNumber(totals.total_ids));
  setText('total-a', formatNumber(totals.a_done));
  setText('total-c', formatNumber(totals.c_done));
  setText('total-sc', formatNumber(totals.sc_done));
  setText('total-pass', formatNumber(totals.pass));
}

function renderScenes() {
  const query = document.getElementById('scene-search').value.trim().toLocaleLowerCase();
  const filtered = scenes.filter((scene) =>
    `${scene.name} ${scene.key} ${scene.review_key}`.toLocaleLowerCase().includes(query)
  );
  sceneBody.replaceChildren();
  document.getElementById('scene-empty').hidden = filtered.length !== 0;

  for (const scene of filtered) {
    const row = document.createElement('tr');
    row.className = `scene-row${scene.key === selectedKey ? ' selected' : ''}`;
    row.tabIndex = 0;
    row.setAttribute('aria-selected', scene.key === selectedKey ? 'true' : 'false');
    const nameCell = document.createElement('td');
    const name = document.createElement('span');
    name.className = 'scene-name';
    name.textContent = scene.name;
    nameCell.appendChild(name);
    const key = document.createElement('span');
    key.className = 'scene-key';
    key.textContent = `${scene.review_key ? `Mã mới nhất: ${scene.review_key.slice(0, 10)}` : 'Không có mã review'} · ${scene.copies} thư mục`;
    key.title = scene.warning || scene.key;
    nameCell.appendChild(key);
    row.appendChild(nameCell);

    if (scene.error) {
      const errorCell = addCell(row, `Không đọc được: ${scene.error}`, 'cell-error');
      errorCell.colSpan = 6;
    } else {
      addCell(row, formatNumber(scene.total_ids), 'numeric');
      addCell(row, formatNumber(scene.a_done), 'numeric');
      addCell(row, formatNumber(scene.c_done), 'numeric');
      addCell(row, formatNumber(scene.sc_done), 'numeric');
      addCell(row, formatNumber(scene.pass), 'numeric');
      addCell(row, scene.modified_at ? new Date(scene.modified_at).toLocaleString('vi-VN') : '—');
    }

    const select = () => selectScene(scene);
    row.addEventListener('click', select);
    row.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        select();
      }
    });
    sceneBody.appendChild(row);
  }
}

function renderStatuses() {
  const query = document.getElementById('id-search').value.trim().toLocaleLowerCase();
  const filtered = statuses.filter((row) =>
    `${row.id} ${row.class_name} ${row.A} ${row.C} ${row.SC} ${row.status}`.toLocaleLowerCase().includes(query)
  );
  const headers = [
    ['ID', false], ['Class', false], ['Nguồn', false], ['Tổng tag', true],
    ...tagClasses.map((name) => [name, true]),
    ['A', false], ['Account A', false], ['Ngày A', false],
    ['C', false], ['Account C', false], ['Ngày C', false],
    ['SC', false], ['Account SC', false], ['Ngày SC', false],
    ['Status', false], ['Ngày xác nhận', false],
  ];
  const headerRow = document.createElement('tr');
  for (const [label, numeric] of headers) {
    const header = document.createElement('th');
    header.textContent = label;
    if (numeric) header.className = 'numeric';
    headerRow.appendChild(header);
  }
  statusHead.replaceChildren(headerRow);
  statusBody.replaceChildren();
  const empty = document.getElementById('status-empty');
  empty.hidden = filtered.length !== 0;
  if (!statuses.length) {
    empty.textContent = 'Chọn Scene để xem chi tiết trạng thái.';
  } else if (!filtered.length) {
    empty.textContent = 'Không tìm thấy ID phù hợp.';
  }

  if (filtered.length) {
    const totalRow = document.createElement('tr');
    totalRow.className = 'tag-total-row';
    const countsAvailable = filtered.every((item) => item.tag_counts_available);
    addCell(totalRow, 'TỔNG TAG');
    addCell(totalRow, '');
    addCell(totalRow, '');
    addCell(
      totalRow,
      countsAvailable ? formatNumber(filtered.reduce((sum, item) => sum + item.tag_total, 0)) : '—',
      'numeric',
    );
    for (const className of tagClasses) {
      addCell(
        totalRow,
        countsAvailable
          ? formatNumber(filtered.reduce((sum, item) => sum + (item.tag_counts[className] || 0), 0))
          : '—',
        'numeric',
      );
    }
    for (let index = 0; index < 11; index += 1) addCell(totalRow, '');
    statusBody.appendChild(totalRow);
  }

  for (const item of filtered) {
    const row = document.createElement('tr');
    addCell(row, item.id);
    addCell(row, item.class_name);
    addCell(row, item.source_review_key ? item.source_review_key.slice(0, 10) : '');
    addCell(row, item.tag_counts_available ? formatNumber(item.tag_total) : '—', 'numeric');
    for (const className of tagClasses) {
      addCell(
        row,
        item.tag_counts_available ? formatNumber(item.tag_counts[className] || 0) : '—',
        'numeric',
      );
    }
    addCell(row, item.A);
    addCell(row, item.A_account);
    addCell(row, item.A_date);
    addCell(row, item.C);
    addCell(row, item.C_account);
    addCell(row, item.C_date);
    addCell(row, item.SC);
    addCell(row, item.SC_account);
    addCell(row, item.SC_date);
    const statusCell = addCell(row, item.status);
    if (item.status === 'PASS' || (item.status && item.status.endsWith('_Done'))) {
      const badge = document.createElement('span');
      badge.className = `status-value${item.status === 'PASS' ? ' pass' : ' done'}`;
      badge.textContent = item.status;
      statusCell.replaceChildren(badge);
    }
    addCell(row, item.status_date);
    statusBody.appendChild(row);
  }
}

function renderAccountTotals(totals) {
  setText('account-total-accounts', formatNumber(totals.account_count));
  setText('account-total-scenes', formatNumber(totals.scene_count));
  setText('account-total-ids', formatNumber(totals.unique_ids));
  setText('account-total-confirmations', formatNumber(totals.confirmations));
  setText('account-total-a', formatNumber(totals.a_done));
  setText('account-total-c', formatNumber(totals.c_done));
  setText('account-total-sc', formatNumber(totals.sc_done));
}

function renderAccounts() {
  const query = document.getElementById('account-search').value.trim().toLocaleLowerCase();
  const accounts = (accountStats?.accounts || []).filter((item) =>
    item.account.toLocaleLowerCase().includes(query)
  );
  accountBody.replaceChildren();
  const accountEmpty = document.getElementById('account-empty');
  accountEmpty.hidden = accounts.length !== 0;
  if (!accounts.length) {
    accountEmpty.textContent = accountStats?.accounts.length
      ? 'Không tìm thấy Account phù hợp.'
      : 'Không có lượt hoàn tất trong ngày này.';
  }
  for (const item of accounts) {
    const row = document.createElement('tr');
    row.className = `account-row${item.account === selectedAccount ? ' selected' : ''}`;
    row.tabIndex = 0;
    row.setAttribute('aria-selected', item.account === selectedAccount ? 'true' : 'false');
    addCell(row, item.account, 'account-name');
    addCell(row, formatNumber(item.a_done), 'numeric');
    addCell(row, formatNumber(item.c_done), 'numeric');
    addCell(row, formatNumber(item.sc_done), 'numeric');
    addCell(row, formatNumber(item.confirmations), 'numeric');
    addCell(row, formatNumber(item.unique_ids), 'numeric');
    addCell(row, formatNumber(item.scene_count), 'numeric');
    const select = () => {
      selectedAccount = selectedAccount === item.account ? '' : item.account;
      renderAccounts();
      renderActivities();
    };
    row.addEventListener('click', select);
    row.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        select();
      }
    });
    accountBody.appendChild(row);
  }
}

function renderActivities() {
  const query = document.getElementById('activity-search').value.trim().toLocaleLowerCase();
  const rows = (accountStats?.details || []).filter((item) =>
    (!selectedAccount || item.account === selectedAccount)
    && `${item.account} ${item.scene} ${item.id} ${item.stage}`.toLocaleLowerCase().includes(query)
  );
  activityBody.replaceChildren();
  const empty = document.getElementById('activity-empty');
  empty.hidden = rows.length !== 0;
  empty.textContent = accountStats
    ? (accountStats.details.length ? 'Không có ID phù hợp với bộ lọc.' : 'Không có lượt hoàn tất trong ngày này.')
    : (accountLoading ? 'Đang tải thống kê...' : 'Chọn ngày để tải thống kê.');
  setText('activity-title', selectedAccount ? `Chi tiết ID · ${selectedAccount}` : 'Chi tiết ID đã hoàn tất');
  setText('activity-subtitle', selectedAccount
    ? 'Đang lọc theo account đã chọn.'
    : 'Đang hiển thị tất cả account.');
  document.getElementById('clear-account-filter').hidden = !selectedAccount;

  for (const item of rows) {
    const row = document.createElement('tr');
    addCell(row, item.account);
    addCell(row, item.scene);
    addCell(row, item.id);
    const stageCell = addCell(row, item.stage);
    const badge = document.createElement('span');
    badge.className = 'activity-stage';
    badge.textContent = item.stage;
    stageCell.replaceChildren(badge);
    addCell(row, item.date);
    activityBody.appendChild(row);
  }
}

async function loadAccountStats() {
  const requestId = ++accountRequest;
  const selectedDate = document.getElementById('account-date').value;
  if (!selectedDate) {
    accountLoading = false;
    accountStats = null;
    renderAccounts();
    renderActivities();
    showError(accountError, 'Hãy chọn ngày thống kê.');
    return;
  }
  accountLoading = true;
  accountStats = null;
  for (const id of [
    'account-total-accounts', 'account-total-scenes', 'account-total-ids',
    'account-total-confirmations', 'account-total-a', 'account-total-c', 'account-total-sc',
  ]) setText(id, '—');
  renderAccounts();
  renderActivities();
  showError(accountError, '');
  try {
    const result = await getJson(`${API}/accounts?date=${encodeURIComponent(selectedDate)}`);
    if (requestId !== accountRequest || selectedDate !== document.getElementById('account-date').value) return;
    accountLoading = false;
    accountStats = result;
    if (!result.accounts.some((item) => item.account === selectedAccount)) selectedAccount = '';
    renderAccountTotals(result.totals);
    renderAccounts();
    renderActivities();
  } catch (error) {
    if (requestId === accountRequest) {
      accountLoading = false;
      renderAccounts();
      renderActivities();
      showError(accountError, `Không tải được thống kê Account: ${error.message}`);
    }
  }
}

function activateView(name) {
  activeView = name;
  const scenesSelected = name === 'scenes';
  document.getElementById('tab-scenes').setAttribute('aria-selected', scenesSelected ? 'true' : 'false');
  document.getElementById('tab-scenes').tabIndex = scenesSelected ? 0 : -1;
  document.getElementById('tab-accounts').setAttribute('aria-selected', scenesSelected ? 'false' : 'true');
  document.getElementById('tab-accounts').tabIndex = scenesSelected ? -1 : 0;
  document.getElementById('scene-view').hidden = !scenesSelected;
  document.getElementById('account-view').hidden = scenesSelected;
  if (!scenesSelected && !accountStats) loadAccountStats();
}

async function selectScene(scene) {
  const requestedKey = scene.key;
  selectedKey = requestedKey;
  renderScenes();
  setText('detail-title', scene.name);
  setText('detail-subtitle', `Gộp ${scene.copies} thư mục${scene.review_key ? ` · Mã cập nhật mới nhất: ${scene.review_key}` : ''}${scene.warning ? ` · Cảnh báo: ${scene.warning}` : ''}`);
  statuses = [];
  tagClasses = [];
  renderStatuses();
  showError(detailError, scene.error || '');
  if (scene.error) return;
  try {
    const detail = await getJson(`${API}/scene?key=${encodeURIComponent(requestedKey)}`);
    if (selectedKey !== requestedKey) return;
    statuses = detail.statuses;
    tagClasses = detail.tag_classes || [];
    renderStatuses();
  } catch (error) {
    showError(detailError, error.message);
  }
}

async function loadOverview() {
  showError(pageError, '');
  try {
    const result = await getJson(API);
    scenes = result.scenes;
    renderOverview(result.totals);
    renderScenes();
    const selected = scenes.find((scene) => scene.key === selectedKey);
    if (selected) await selectScene(selected);
    else {
      selectedKey = '';
      statuses = [];
      tagClasses = [];
      renderScenes();
      renderStatuses();
    }
  } catch (error) {
    showError(pageError, `Không tải được dữ liệu trạng thái: ${error.message}`);
  }
}

document.getElementById('scene-search').addEventListener('input', renderScenes);
document.getElementById('id-search').addEventListener('input', renderStatuses);
document.getElementById('tab-scenes').addEventListener('click', () => activateView('scenes'));
document.getElementById('tab-accounts').addEventListener('click', () => activateView('accounts'));
document.getElementById('account-date').addEventListener('change', () => {
  selectedAccount = '';
  loadAccountStats();
});
document.getElementById('account-search').addEventListener('input', renderAccounts);
document.getElementById('activity-search').addEventListener('input', renderActivities);
document.getElementById('clear-account-filter').addEventListener('click', () => {
  selectedAccount = '';
  renderAccounts();
  renderActivities();
});
document.getElementById('account-date').value = localDateValue();
document.getElementById('refresh').addEventListener('click', () => {
  loadOverview();
  if (activeView === 'accounts') loadAccountStats();
});
loadOverview();
