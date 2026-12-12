// 段の流れ。どのスキャンを見せるか、次に何を選ぶか、結果の文言を決める。描画(Three.js)と画面(DOM)に依存しない。
// このイテレーションは段1だけ。段の設定は manifest の stages(基準 base、動かす moving、現れる reveal、境の値 thresholdMm、説明 hint)。

import { AlignSession } from './session.js';

const CLEARED_TEXT = '段1クリア。続きの段は、まだありません。';

// 判定の結果(applied か rejected)の文言。
function resultMessage({ applied, errorMm }) {
  const mm = errorMm.toFixed(1);
  return applied ? `つながりました(ずれ ${mm} mm)。` : `つながりませんでした(ずれ ${mm} mm)。点を選び直してください。`;
}

// 状態の行(FR6.1)。scans のうち visibleNames の分だけを数える。
export function statusText(scans, visibleNames) {
  const shown = scans.filter((s) => visibleNames.includes(s.name));
  const points = shown.reduce((sum, s) => sum + s.count, 0);
  return `${shown.length} つのスキャン、合計 ${points.toLocaleString('ja-JP')} 点`;
}

export class StageFlow {
  // names: 全スキャンの名前(表示の順)。stages: 段の設定の配列。段1(stages[0])を遊ぶ。
  constructor(names, stages) {
    this.names = [...names];
    this.stages = stages;
    this.stage = stages[0];
    this.session = new AlignSession(this.names, this.stage.thresholdMm);
    this.#start();
  }

  // 動かすスキャンがつながったら、段をクリアしている。
  #cleared() {
    return this.session.isConnected(this.stage.moving);
  }

  // 表示するスキャン。どの段の reveal にも入っていないもの、とクリアした段の reveal。
  visibleScans() {
    const hidden = new Set(this.stages.flatMap((s) => s.reveal));
    if (this.#cleared()) this.stage.reveal.forEach((n) => hidden.delete(n));
    return this.names.filter((n) => !hidden.has(n));
  }

  // 次に選ぶ点。クリアしたあとは null。
  nextPick() {
    return this.#cleared() ? null : this.session.expectedPick();
  }

  // 欄の上の説明(FR7.1)。段の設定の hint の {base}、{moving} を、段のスキャン名に入れ替える。知らない名前はそのまま。
  hint() {
    const { base, moving } = this.stage;
    return this.stage.hint.replace(/\{(base|moving)\}/g, (_, key) => (key === 'base' ? base : moving));
  }

  guide() {
    const next = this.nextPick();
    return next ? `次に選ぶ点:スキャン ${next.scan} の点 ${next.pair}/${next.total}` : CLEARED_TEXT;
  }

  // 点(位置合わせの座標。いまの変換をかけた、置き場所を除くスキャナ座標)を1つ選ぶ。クリア後は何も選ばず { ok: false }(理由はなし)。
  // 3組そろって判定したときは、結果に message(つながった、つながらなかった)を付ける。
  pick(scan, point) {
    if (this.#cleared()) return { ok: false };
    const result = this.session.pickPoint(scan, point);
    return result.applied || result.rejected ? { ...result, message: resultMessage(result) } : result;
  }

  // 段1の最初に戻る。
  resetAll() {
    this.session.resetAll();
    this.#start();
  }

  #start() {
    this.session.select(this.stage.base, this.stage.moving);
  }
}
