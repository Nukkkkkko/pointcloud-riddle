// ステージの流れ。どのスキャンを見せるか、次に何を選ぶか、結果の文言を決める。描画(Three.js)と画面(DOM)に依存しない。
// ステージの設定は manifest の stages(基準 base、動かす moving、現れる reveal、境の値 thresholdMm、説明 hint、済んだときの文 cleared)。
// ステージを順に進める。2つ目からは、基準の側が、それまでにつないだスキャンの組になる(session.js の baseScans)。
// 最後のステージが済んだあとは、何も選べない(ステージ3)。

import { AlignSession } from './session.js';

// 判定の結果(applied か rejected)の文言。
function resultMessage({ applied, errorMm }) {
  const mm = errorMm.toFixed(1);
  return applied
    ? `つながりました(ずれ ${mm} mm)。`
    : `つながりませんでした(ずれ ${mm} mm)。マークを選び直してください。`;
}

// 状態の行(FR6.1)。scans のうち visibleNames の分だけを数える。
export function statusText(scans, visibleNames) {
  const shown = scans.filter((s) => visibleNames.includes(s.name));
  const points = shown.reduce((sum, s) => sum + s.count, 0);
  return `${shown.length} つのスキャン 合計 ${points.toLocaleString('ja-JP')} 点`;
}

export class StageFlow {
  // names: 全スキャンの名前(表示の順)。stages: ステージの設定の配列(遊ぶ順)。
  constructor(names, stages) {
    this.names = [...names];
    this.stages = stages;
    this.index = 0; // いま遊んでいるステージ。stages.length なら、全部済んだあと(ステージ3)
    this.baseNames = ''; // 基準の側のスキャン名(組なら「・」でつなぐ)。ステージを始めるときに決め、全部済んだあとも残す
    this.answered = false; // 最後の答えが正解だったか。全部戻すで消える
    this.resets = 0; // 全部戻すを押した数
    this.session = new AlignSession(this.names, stages[0].thresholdMm);
    this.#start();
  }

  // いま遊んでいるステージ(全部済んだあとは、最後のステージ)。
  get stage() {
    return this.stages[this.#current()];
  }

  #current() {
    return Math.min(this.index, this.stages.length - 1);
  }

  #finished() {
    return this.index >= this.stages.length;
  }

  // 表示するスキャン。まだ済んでいないステージの reveal に入っているもの以外。
  visibleScans() {
    const hidden = new Set(this.stages.slice(this.index).flatMap((s) => s.reveal));
    return this.names.filter((n) => !hidden.has(n));
  }

  // 次に選ぶ点。全部済んだあとは null。
  nextPick() {
    return this.#finished() ? null : this.session.expectedPick();
  }

  // 欄の上の説明(FR7.1)。ステージの設定の hint の {base}、{moving} を、スキャン名に入れ替える。知らない名前はそのまま。
  hint() {
    return this.stage.hint.replace(/\{(base|moving)\}/g, (_, key) =>
      key === 'base' ? this.baseNames : this.stage.moving,
    );
  }

  // 表示切替(RGB と反射強度)を出すか。intensitySwitch のステージから先は、ずっと出す(反射強度のまま隠れないように)。
  intensitySwitch() {
    return this.stages.slice(0, this.#current() + 1).some((s) => s.intensitySwitch);
  }

  guide() {
    const next = this.nextPick();
    return next
      ? `次に選ぶマーク:スキャン ${next.scans.join('と')} のマーク ${next.pair}/${next.total}`
      : this.stage.cleared;
  }

  // 点(位置合わせの座標。いまの変換をかけた、置き場所を除くスキャナ座標)を1つ選ぶ。全部済んだあとは何も選ばず { ok: false }(理由はなし)。
  // 3組そろって判定したときは、結果に message(つながった、つながらなかった)を付ける。
  // つながって次のステージがあるときは、message に、そのステージの済んだときの文を足して次へ進む(最後のステージは guide が出す)。
  pick(scan, point) {
    if (this.#finished()) return { ok: false };
    const result = this.session.pickPoint(scan, point);
    if (!(result.applied || result.rejected)) return result;
    let message = resultMessage(result);
    if (result.applied) {
      if (this.index + 1 < this.stages.length) message += this.stage.cleared;
      this.#advance();
    }
    return { ...result, message };
  }

  // 答えの欄を出すか。全部のステージが済んで、まだ正解していないとき。
  answerOpen() {
    return this.#finished() && !this.answered;
  }

  // 答えの判定の結果(finale.js の judgeAnswer)を受け取る。欄が出ていなければ受け取らず false を返す。
  // 受け取ったときは true を返し、'correct' なら正解した状態にする。
  answer(verdict) {
    if (!this.answerOpen()) return false;
    this.answered = verdict === 'correct';
    return true;
  }

  // 全部戻すで戻すものがあるか。いまのステージで、点を選びかけているか、つないだ分がある(ステージごとに1つつなぐので、前のステージの分は index 個)。
  canReset() {
    return this.session.picks.length > 0 || this.session.connections.length > this.#current();
  }

  // いまのステージの最初に戻る(それまでのステージでつないだ分は残す)。全部済んだあとは、最後のステージの最初に戻る。
  resetAll() {
    this.answered = false;
    this.resets++; // 判定を待つ間に全部戻したかを、呼ぶ側が見分けるための数
    this.index = this.#current();
    this.session.resetAll(this.index);
    this.#start();
  }

  #advance() {
    this.index++;
    if (this.#finished()) return;
    this.session.thresholdMm = this.stage.thresholdMm;
    this.#start();
  }

  #start() {
    this.session.select(this.stage.base, this.stage.moving);
    this.baseNames = this.session.baseScans.join('・');
  }
}
