// 画面の組み立て。読み込み、パネルの操作、ビューアとセッション(位置合わせのルール)の結びつけ。

import { LoadError, loadScans } from './loader.js';
import { AlignSession } from './session.js';
import { PointViewer } from './viewer.js';

const DATA_URL = 'data';
const $ = (id) => document.getElementById(id);

function showBanner(text, statusText) {
  $('load-error').textContent = text;
  $('load-error').hidden = false;
  $('status').textContent = statusText;
}

function showLoadError(error) {
  const text = error instanceof LoadError ? error.message : `データを読み込めませんでした:(${error.message})`;
  showBanner(text, '読み込めませんでした。');
}

// 畳んだパネルの見出しの行に出す1行。「次に選ぶ点」と、最後のメッセージ・ずれ。
let lastMessage = { text: '', kind: '' };

function renderSummary() {
  const el = $('panel-summary');
  el.textContent = [$('next-pick').textContent, lastMessage.text, $('align-result').textContent]
    .filter(Boolean)
    .join(' / ');
  el.className = `panel-summary ${lastMessage.kind}`.trim();
}

function setMessage(text, kind = '') {
  const el = $('align-message');
  el.textContent = text;
  el.className = `message ${kind}`.trim();
  lastMessage = { text, kind };
  renderSummary();
}

function setupPanelToggle() {
  const panel = $('panel');
  const button = $('panel-toggle');
  button.addEventListener('click', () => {
    const collapsed = panel.classList.toggle('collapsed');
    button.textContent = collapsed ? 'パネルを開く' : 'パネルを畳む';
    button.setAttribute('aria-expanded', String(!collapsed));
  });
  // スマホ(狭い画面)では、最初から畳んでおいて3D表示を広く取る。
  if (window.matchMedia('(max-width: 700px)').matches) button.click();
}

function main() {
  setupPanelToggle();
  let viewer;
  try {
    viewer = new PointViewer($('viewport'));
  } catch (e) {
    showBanner(`3D表示を始められませんでした(WebGL):${e.message}`, '3D表示を始められませんでした。');
    return;
  }
  loadScans(DATA_URL)
    .then(({ scans }) => start(viewer, scans))
    .catch(showLoadError);
}

function start(viewer, scans) {
  const names = scans.map((s) => s.name);
  const session = new AlignSession(names);
  viewer.setScans(scans);
  $('status').textContent =
    `${names.length} つのスキャン、合計 ${scans.reduce((s, x) => s + x.count, 0).toLocaleString('ja-JP')} 点`;

  const testId = (prefix, name) => `${prefix}-${name.toLowerCase()}`;
  const scanRows = new Map();
  for (const name of names) {
    const li = document.createElement('li');
    // スキャン名は manifest.json 由来なので、innerHTML ではなく textContent / setAttribute で組み立てる。
    const checkbox = document.createElement('input');
    checkbox.type = 'checkbox';
    checkbox.checked = true;
    checkbox.setAttribute('aria-label', `スキャン ${name} を表示`);
    checkbox.setAttribute('data-testid', testId('scan-visible', name));
    const label = document.createElement('span');
    label.className = 'scan-name';
    label.textContent = `スキャン ${name}`;
    const state = document.createElement('span');
    state.className = 'scan-state';
    const resetButton = document.createElement('button');
    resetButton.type = 'button';
    resetButton.textContent = '戻す';
    resetButton.setAttribute('data-testid', testId('scan-reset', name));
    li.append(checkbox, label, state, resetButton);
    checkbox.addEventListener('change', (e) => viewer.setVisible(name, e.target.checked));
    resetButton.addEventListener('click', () => {
      const reset = session.reset(name);
      lastResult = '';
      setMessage(reset.length ? `元の位置に戻しました:${reset.join('、')}` : `スキャン ${name} は動かしていません。`);
      refresh();
    });
    $('scan-list').appendChild(li);
    scanRows.set(name, li);
  }

  let lastResult = '';

  function fillSelect(select, current, isDisabled) {
    select.replaceChildren(new Option('(選択なし)', ''));
    for (const name of names) {
      const option = new Option(`スキャン ${name}`, name);
      option.disabled = isDisabled(name);
      select.appendChild(option);
    }
    select.value = current ?? '';
  }

  function scanStateText(name) {
    const connection = session.getConnection(name);
    if (connection) return `${connection.base} につなぎ済み(ずれ ${connection.errorMm.toFixed(2)} mm)`;
    return session.isConnected(name) ? '基準としてつなぎ済み' : '未接続';
  }

  function nextPickText() {
    if (session.isComplete()) return 'すべてのスキャンがつながりました。';
    const expected = session.expectedPick();
    if (!expected) return '基準と動かすスキャンを選んでください。';
    const side = expected.side === 'base' ? '基準' : '動かす';
    return `次に選ぶ点:${side}の点 ${expected.pair}/${expected.total}(スキャン ${expected.scan})`;
  }

  function refresh() {
    fillSelect($('base-select'), session.base, (n) => n === session.moving);
    fillSelect($('moving-select'), session.moving, (n) => session.isConnected(n) || n === session.base);
    $('next-pick').textContent = nextPickText();
    $('align-result').textContent = lastResult;
    renderSummary();
    $('undo-button').disabled = session.picks.length === 0;
    $('reset-all-button').disabled = session.connections.length === 0;
    for (const [name, li] of scanRows) {
      li.querySelector('.scan-state').textContent = scanStateText(name);
      li.querySelector('button').disabled = !session.isConnected(name);
      viewer.setTransform(name, session.getTransform(name));
    }
    viewer.setPickMarkers(
      session.picks.map((p, i) => ({
        point: p.point,
        number: Math.floor(i / 2) + 1,
        side: i % 2 === 0 ? 'base' : 'moving',
      })),
    );
    const stuck = session.stuckMessage();
    $('align-stuck').hidden = !stuck;
    $('align-stuck').textContent = stuck ?? '';
  }

  function select(kind, value) {
    const result = kind === 'base' ? session.selectBase(value || null) : session.selectMoving(value || null);
    if (!result.ok) setMessage(result.reason, 'error');
    else setMessage('');
    refresh();
  }

  $('base-select').addEventListener('change', (e) => select('base', e.target.value));
  $('moving-select').addEventListener('change', (e) => select('moving', e.target.value));
  $('undo-button').addEventListener('click', () => {
    const result = session.undo();
    setMessage(result.ok ? '最後に選んだ点を取り消しました。' : result.reason, result.ok ? '' : 'error');
    refresh();
  });
  $('reset-all-button').addEventListener('click', () => {
    session.resetAll();
    lastResult = '';
    setMessage('すべて元の位置に戻しました。');
    refresh();
  });
  for (const input of document.querySelectorAll('input[name="color-mode"]')) {
    input.addEventListener('change', (e) => {
      viewer.setColorMode(e.target.value);
      $('intensity-legend').hidden = e.target.value !== 'intensity';
    });
  }
  const sizeInput = $('point-size');
  const updateSize = () => {
    viewer.setPointSize(Number(sizeInput.value));
    $('point-size-value').textContent = Number(sizeInput.value).toFixed(3);
  };
  sizeInput.addEventListener('input', updateSize);
  updateSize();

  viewer.onTap = ({ clientX, clientY, pointerType }) => {
    const expected = session.expectedPick();
    if (!expected) {
      setMessage('先に基準のスキャンと動かすスキャンを選んでください。', 'warn');
      return;
    }
    if (!viewer.isVisible(expected.scan)) {
      setMessage(`スキャン ${expected.scan} が非表示です。表示にチェックを入れてください。`, 'warn');
      return;
    }
    const point = viewer.pickPoint(expected.scan, clientX, clientY, pointerType);
    if (!point) {
      setMessage(`スキャン ${expected.scan} の点に当たりませんでした。点の近くをもう一度選んでください。`, 'warn');
      return;
    }
    const result = session.pickPoint(expected.scan, point);
    if (!result.ok) setMessage(result.reason, 'error');
    else if (result.applied) {
      lastResult = `ずれ ${result.errorMm.toFixed(2)} mm(スキャン ${result.moving} を ${result.base} にくっつけました)`;
      setMessage('くっつけました。', 'ok');
    } else setMessage('');
    refresh();
  };

  refresh();
}

main();
