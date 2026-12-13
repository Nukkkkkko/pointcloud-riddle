// 画面の組み立て。読み込み、パネルの操作、ビューアと StageFlow(段の流れ)の結びつけ。

import { judgeAnswer } from './finale.js';
import { displayTransform, placeScans, placementOf, scanBounds } from './layout.js';
import { LoadError, loadScans } from './loader.js';
import { StageFlow, statusText } from './stages.js';
import { PointViewer } from './viewer.js';

const DATA_URL = 'data';
const BANNER_MS = 2200; // 正解の文、ステージクリアの文を出しておく時間。そのあとクリアのカード、次のステージの説明に替える
const SNAP_MS = 800; // つながったスキャンが、くっつきに行く時間
const ORBIT_MS = 7000; // 正解のあとに、視点が答えのあとに出す点のまわりを1周する時間
const $ = (id) => document.getElementById(id);

function showBanner(text, status) {
  $('load-error').textContent = text;
  $('load-error').hidden = false;
  $('status').textContent = status;
}

function showLoadError(error) {
  const text = error instanceof LoadError ? error.message : `データを読み込めませんでした:(${error.message})`;
  showBanner(text, '読み込めませんでした。');
}

// 畳んだパネルの見出しの行に出す1行。「次に選ぶ点」と、最後のメッセージ。
let lastMessage = { text: '', kind: '' };

function renderSummary() {
  const el = $('panel-summary');
  el.textContent = [$('next-pick').textContent, lastMessage.text].filter(Boolean).join(' / ');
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
    button.classList.remove('is-new'); // 表示切替が出たときに光らせた印を消す
    const collapsed = panel.classList.toggle('collapsed');
    button.textContent = collapsed ? 'パネルを開く' : 'パネルを畳む';
    button.setAttribute('aria-expanded', String(!collapsed));
  });
  // スマホ(狭い画面)では、最初から畳んでおいて3D表示を広く取る。
  if (window.matchMedia('(max-width: 700px)').matches) button.click();
}

// 操作方法の窓:開いたときに出し、パネルの「？」でまた開く。窓の外(暗い所)を押しても閉じる
// (押したときも窓の外のときだけ。窓の中から外へドラッグしたときは閉じない)。
function setupHelp() {
  const help = $('help-dialog');
  $('help-button').addEventListener('click', () => help.showModal());
  let downOutside = false;
  help.addEventListener('pointerdown', (e) => (downOutside = e.target === help));
  help.addEventListener('click', (e) => {
    if (downOutside && e.target === help) help.close();
  });
  help.showModal();
}

function main() {
  setupPanelToggle();
  setupHelp();
  let viewer;
  try {
    viewer = new PointViewer($('viewport'));
  } catch (e) {
    showBanner(`3D表示を始められませんでした(WebGL):${e.message}`, '3D表示を始められませんでした。');
    return;
  }
  loadScans(DATA_URL)
    .then((data) => start(viewer, data))
    .catch(showLoadError);
}

function start(viewer, { scans, stages, centerPointScale, scanGapM, grid, pick, finale }) {
  const flow = new StageFlow(
    scans.map((s) => s.name),
    stages,
  );
  const { session } = flow;
  // 最初の置き場所。点はスキャナ座標のまま、画面に出すときだけ置き場所を足す(つなぐとSはTの置き場所に重なる)。
  const placements = placeScans(new Map(scans.map((s) => [s.name, scanBounds(s.positions)])), flow.stage, scanGapM);
  viewer.setScans(scans, centerPointScale, pick);
  viewer.setGrid(grid);
  viewer.setFinale(finale.scans);
  $('answer-title').textContent = finale.texts.title;
  $('answer-label').textContent = finale.texts.label;
  $('answer-button').textContent = finale.texts.button;
  $('finale-banner').textContent = finale.texts.correct;
  $('clear-title').textContent = finale.texts.correct;
  $('article-link').textContent = finale.texts.article;
  $('article-link').href = finale.articleUrl;
  $('clear-close').textContent = finale.texts.close;
  $('clear-badge').textContent = finale.texts.badge;

  // 表示の欄の行は全部のスキャン分を作り、いま表示してよいものだけを見せる(FR6)。
  const scanRows = new Map();
  for (const { name } of scans) {
    const li = document.createElement('li');
    // スキャン名は manifest.json 由来なので、innerHTML ではなく textContent / setAttribute で組み立てる。
    const checkbox = document.createElement('input');
    checkbox.type = 'checkbox';
    checkbox.checked = true;
    checkbox.setAttribute('aria-label', `スキャン ${name} を表示`);
    checkbox.setAttribute('data-testid', `scan-visible-${name.toLowerCase()}`);
    const label = document.createElement('span');
    label.className = 'scan-name';
    label.textContent = `スキャン ${name}`;
    // 押すと、そのスキャンが画面に収まる位置へ視点を戻す(見失ったときの戻り道)。
    const look = document.createElement('button');
    look.type = 'button';
    look.textContent = '見る';
    look.setAttribute('aria-label', `スキャン ${name} を見る`);
    look.setAttribute('data-testid', `scan-focus-${name.toLowerCase()}`);
    li.append(checkbox, label, look);
    look.addEventListener('click', () => viewer.focus([name]));
    checkbox.addEventListener('change', (e) => viewer.setVisible(name, e.target.checked));
    $('scan-list').appendChild(li);
    scanRows.set(name, { li, checkbox });
  }

  // snap: つながったばかりのスキャンの名前。そのスキャンは、くっつきに行く動きで動かす。
  // 次のステージで新しく出るスキャンは、くっつく動きが終わってから出す。
  function refresh(snap = null) {
    let visible = flow.visibleScans();
    if (snap) {
      const shown = visible.filter((name) => !scanRows.get(name).li.hidden);
      if (shown.length < visible.length) setTimeout(() => refresh(), SNAP_MS);
      visible = shown;
    }
    for (const [name, { li, checkbox }] of scanRows) {
      li.hidden = !visible.includes(name);
      viewer.setVisible(name, !li.hidden && checkbox.checked);
      const placement = placementOf(name, placements, session.connections);
      const transform = displayTransform(placement, session.getTransform(name));
      viewer.setTransform(name, transform, placement, name === snap ? SNAP_MS : 0);
    }
    // 表示切替が初めて出たときは、光らせて「NEW」を付ける(触るまで)。パネルが畳まれていれば、開くボタンも光らせる。
    if ($('color-mode').hidden && flow.intensitySwitch()) {
      $('color-mode').classList.add('is-new');
      if ($('panel').classList.contains('collapsed')) $('panel-toggle').classList.add('is-new');
    }
    $('status').textContent = statusText(scans, visible);
    $('stage-hint').textContent = flow.hint();
    $('color-mode').hidden = !flow.intensitySwitch();
    $('next-pick').textContent = flow.guide();
    renderSummary();
    // 全部のステージが済んだら、説明と「1つ取り消す」を隠し、答えの欄を出す(正解のあとは欄も隠す)。
    $('stage-hint').hidden = $('undo-button').hidden = flow.nextPick() === null;
    $('answer-form').hidden = !flow.answerOpen() || !$('stage-banner').hidden;
    if (!flow.answered) showClear(null);
    viewer.showFinale(flow.answered);
    $('undo-button').disabled = session.picks.length === 0;
    $('reset-all-button').disabled = !flow.canReset();
    viewer.setPickMarkers(
      session.picks.map((p, i) => ({
        scan: p.scan,
        point: p.point,
        number: Math.floor(i / 2) + 1,
        side: i % 2 === 0 ? 'base' : 'moving',
      })),
    );
  }

  // 表示の欄のチェックを外したスキャンは含めない。全部外れていれば何もしない。
  $('focus-all-button').addEventListener('click', () => {
    const shown = flow.visibleScans().filter((name) => viewer.isVisible(name));
    if (shown.length > 0) viewer.focus(shown);
  });
  $('undo-button').addEventListener('click', () => {
    const result = session.undo();
    setMessage(result.ok ? '最後に選んだマークを取り消しました。' : result.reason, result.ok ? '' : 'error');
    refresh();
  });
  $('reset-all-button').addEventListener('click', () => {
    flow.resetAll();
    for (const { checkbox } of scanRows.values()) checkbox.checked = true; // 表示のチェックは入れ直す(Aが現れたときも表示で出す)
    $('answer-input').value = '';
    $('answer-message').textContent = '';
    setMessage(flow.index > 0 ? `ステージ${flow.index + 1}の最初に戻しました。` : 'すべて元の位置に戻しました。');
    showStage(null);
    refresh();
  });
  // 正解のあとの見せ方。'banner'(大きな文)→ 少したつと 'card'(クリアのカード)→ 閉じると 'badge'(隅のボタン)。null で全部隠す。
  let bannerTimer = 0;
  function showClear(state) {
    clearTimeout(bannerTimer);
    $('finale-banner').hidden = state !== 'banner';
    $('clear-card').hidden = state !== 'card';
    $('clear-badge').hidden = state !== 'badge';
    if (state === 'banner') bannerTimer = setTimeout(() => showClear('card'), BANNER_MS);
  }
  $('clear-close').addEventListener('click', () => showClear('badge'));

  // ステージの見せ方。'banner'(済んだときの大きな文)→ 少したつと 'intro'(次のステージの見出しと説明。CSS で約5秒で消える)。
  // 全部のステージが済んだら intro は出さず、大きな文のあとに答えの欄を出す。null で全部隠す。
  let stageTimer = 0;
  function showStage(state) {
    clearTimeout(stageTimer);
    if (state === 'intro' && flow.nextPick() === null) state = null;
    $('stage-banner').hidden = state !== 'banner';
    $('stage-intro').hidden = state !== 'intro';
    $('answer-form').hidden = !flow.answerOpen() || !$('stage-banner').hidden;
    if (state === 'banner') stageTimer = setTimeout(() => showStage('intro'), BANNER_MS);
    if (state !== 'intro') return;
    $('stage-intro-title').textContent = flow.stage.title;
    $('stage-intro-hint').textContent = flow.hint();
    $('stage-intro-notice').textContent = flow.stage.notice;
  }
  $('clear-badge').addEventListener('click', () => showClear('card'));

  // 答えを判定する。空なら何もしない。判定を待つ間に全部戻したり、欄が閉じたりしたら、結果は捨てる。
  async function submitAnswer() {
    const resets = flow.resets;
    let verdict;
    try {
      verdict = await judgeAnswer($('answer-input').value, finale.hashes, globalThis.crypto?.subtle);
    } catch {
      verdict = 'unavailable'; // digest が例外を投げても、黙らずに判定できない文を出す
    }
    if (verdict === 'empty' || flow.resets !== resets || !flow.answer(verdict)) return;
    const kind = { correct: 'ok', wrong: 'error', unavailable: 'warn' }[verdict];
    setMessage(finale.texts[verdict], kind);
    // 答えの欄の下にも出す。同じ文が続いても、もう一度目に入るように、いったん消してから入れる
    const message = $('answer-message');
    message.textContent = '';
    requestAnimationFrame(() => {
      message.textContent = finale.texts[verdict];
      message.className = `message ${kind}`;
    });
    refresh();
    if (verdict === 'correct') {
      showClear('banner');
      viewer.orbitFinale(ORBIT_MS); // 答えのあとに出す点のまわりを、視点が1周する(ドラッグすると止まる)
    }
  }
  $('answer-button').addEventListener('click', submitAnswer);
  // 日本語入力の変換を確定する Enter では判定しない。Safari は確定の Enter で isComposing が false になることがあるので、
  // compositionstart〜compositionend の間かも見て、フラグは次のタスクで下ろす(compositionend の直後の keydown も変換中として扱う)。
  // keyCode 229 は、変換中のキーのしるし(Safari の備え)。押しっぱなしの Enter(repeat)では判定し直さない。
  let composing = false;
  $('answer-input').addEventListener('compositionstart', () => (composing = true));
  $('answer-input').addEventListener('compositionend', () => setTimeout(() => (composing = false)));
  $('answer-input').addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.repeat && !e.isComposing && e.keyCode !== 229 && !composing) submitAnswer();
  });

  $('intensity-switch').addEventListener('change', (e) => {
    $('color-mode').classList.remove('is-new');
    const intensity = e.target.checked;
    viewer.setColorMode(intensity ? 'intensity' : 'rgb');
    $('intensity-legend').hidden = !intensity;
    $('color-mode-label').textContent = `いまの表示:${intensity ? '反射強度' : 'RGB'}`;
  });
  const sizeInput = $('point-size');
  const updateSize = () => {
    viewer.setPointSize(Number(sizeInput.value));
    $('point-size-value').textContent = Number(sizeInput.value).toFixed(3);
  };
  sizeInput.addEventListener('input', updateSize);
  updateSize();

  viewer.onTap = ({ clientX, clientY, pointerType }) => {
    const expected = flow.nextPick();
    if (!expected) return; // クリア後は、何も選ばず何も出さない(FR12.2)
    const names = expected.scans.join('と'); // 基準の側は、つないだ組の名前
    if (!expected.scans.every((name) => viewer.isVisible(name))) {
      setMessage(`スキャン ${names} が非表示です。表示にチェックを入れてください。`, 'warn');
      return;
    }
    const hit = viewer.pickPoint(expected.scans, clientX, clientY, pointerType);
    if (!hit) {
      setMessage(
        `スキャン ${names} の色のついたマークに当たりませんでした。マークの上をもう一度選んでください。`,
        'warn',
      );
      return;
    }
    const { index, stage } = flow;
    const result = flow.pick(hit.scan, hit.point);
    if (!result.ok) setMessage(result.reason, 'error');
    else setMessage(result.message ?? '', result.applied ? 'ok' : result.rejected ? 'error' : '');
    refresh(result.applied ? stage.moving : null);
    if (flow.index !== index) {
      $('stage-banner').textContent = stage.cleared;
      showStage('banner');
    }
  };

  refresh();
  viewer.focus(flow.visibleScans());
  // 最初の操作方法の窓を閉じてから、ステージ1の見出しと説明を出す(窓の裏で消えてしまわないように)
  const help = $('help-dialog');
  if (help.open) help.addEventListener('close', () => showStage('intro'), { once: true });
  else showStage('intro');
}

main();
