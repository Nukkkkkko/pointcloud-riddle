// 位置合わせの操作ルール。描画(Three.js)に依存しない。
// 点は「スキャンの現在の変換をかけた後の座標(スキャナ座標。画面に出すときの置き場所は含めない)」で渡す。

import {
  composeTransforms,
  distance,
  fitRigidTransform,
  identityTransform,
  meanErrorMm,
  minTriangleAngleDeg,
} from './align.js';

export const PAIRS_REQUIRED = 3;
export const MIN_POINT_SEPARATION_M = 0.01; // 基準の側(動かす側)で、すでに選んだ点とこれより近い点は選べない(1 cm)
export const MIN_TRIANGLE_ANGLE_DEG = 10; // 3点でできる三角形の最小の角がこれ未満だと一直線とみなす

export class AlignSession {
  // names: スキャンの名前の配列。thresholdMm: つながったとみなす、ずれの境の値(mm。manifest の段の設定から渡す)
  constructor(names, thresholdMm) {
    if (!Array.isArray(names) || names.length < 2) throw new Error('スキャンは2つ以上必要です');
    if (!(Number.isFinite(thresholdMm) && thresholdMm > 0)) throw new Error('ずれの境の値は正の数にしてください');
    this.names = [...names];
    this.thresholdMm = thresholdMm;
    this.transforms = new Map(this.names.map((n) => [n, identityTransform()]));
    this.connections = []; // { base, moving, errorMm, prev: つなぐ前の moving の変換 } つないだ順
    this.base = null;
    this.moving = null;
    this.picks = []; // { scan, point } 基準、動かす、基準、動かす、... の順
  }

  getTransform(name) {
    this.#assertKnown(name);
    return this.transforms.get(name);
  }

  isConnected(name) {
    return this.connections.some((c) => c.base === name || c.moving === name);
  }

  // 基準の側のスキャン。base と、base につないだスキャンの全部(つなぎ先をたどる。base が先頭)。決まっていなければ空。
  get baseScans() {
    return this.base ? this.#groupOf(this.base) : [];
  }

  // 基準と動かすスキャンを決める。基準が、すでにつないだスキャンの組の一部なら、基準の側は組全体になる(baseScans)。
  // 動かすスキャンがその組に入っていれば、例外にする。
  select(base, moving) {
    this.#assertKnown(base);
    this.#assertKnown(moving);
    if (this.#groupOf(base).includes(moving)) throw new Error(`${moving} は基準 ${base} とすでにつながっている組です`);
    this.base = base;
    this.moving = moving;
  }

  #groupOf(name) {
    const group = [name];
    for (const member of group) {
      for (const c of this.connections) {
        const other = c.base === member ? c.moving : c.moving === member ? c.base : null;
        if (other && !group.includes(other)) group.push(other);
      }
    }
    return group;
  }

  // いま選ぶ点の案内。基準と動かすスキャンが決まっていないときは null。scans は、その側のスキャン(基準の側は組全体)。
  expectedPick() {
    if (!this.base || !this.moving || this.picks.length >= PAIRS_REQUIRED * 2) return null;
    const side = this.picks.length % 2 === 0 ? 'base' : 'moving';
    return {
      side,
      scan: side === 'base' ? this.base : this.moving,
      scans: side === 'base' ? this.baseScans : [this.moving],
      pair: Math.floor(this.picks.length / 2) + 1,
      total: PAIRS_REQUIRED,
    };
  }

  // scan は expectedPick().scan か、基準の側なら baseScans のどれか(呼ぶ側の StageFlow と画面が保つ)。
  // 重複と一直線の確かめは、スキャン名ではなく、同じ側(基準の側、動かす側)の点の全体で行う。
  pickPoint(scan, point) {
    const turn = this.picks.length % 2;
    const sameSide = this.picks.filter((_, i) => i % 2 === turn).map((p) => p.point);
    if (sameSide.some((p) => distance(p, point) < MIN_POINT_SEPARATION_M)) {
      return reject('すでに選んだ点とほぼ同じ場所です(1 cm以内)。別の場所を選んでください。');
    }
    if (sameSide.length === 2 && minTriangleAngleDeg(sameSide[0], sameSide[1], point) < MIN_TRIANGLE_ANGLE_DEG) {
      return reject('3点がほぼ一直線に並んでいて、向きが決まりません。別の場所を選んでください。');
    }
    this.picks.push({ scan, point: [...point] });
    if (this.picks.length < PAIRS_REQUIRED * 2) return { ok: true, applied: false, picked: this.picks.length };
    return this.#apply();
  }

  // 最後に選んだ点を1つ取り消す。取り消す点がなければ ok: false。
  undo() {
    if (this.picks.length === 0) return reject('取り消せる点がありません。');
    this.picks.pop();
    return { ok: true };
  }

  // 先頭の keep 個のつながりを残して、それ以降のつながりを、つないだ順の逆に取り消し(動かしたスキャンは、つなぐ前の位置に戻る)、
  // 選びかけの点も消す(省くと全部戻す)。基準と動かすスキャンは決め直す(select)必要がある。
  resetAll(keep = 0) {
    for (const { moving, prev } of this.connections.splice(keep).reverse()) this.transforms.set(moving, prev);
    this.picks = [];
    this.base = null;
    this.moving = null;
  }

  #apply() {
    const basePoints = this.picks.filter((_, i) => i % 2 === 0).map((p) => p.point);
    const movingPoints = this.picks.filter((_, i) => i % 2 === 1).map((p) => p.point);
    let fit;
    try {
      fit = fitRigidTransform(movingPoints, basePoints);
    } catch (e) {
      this.picks.pop();
      return reject(`${e.message}。最後の点を選び直してください。`);
    }
    const errorMm = meanErrorMm(fit, movingPoints, basePoints);
    if (errorMm > this.thresholdMm) {
      this.picks = [];
      return { ok: true, applied: false, rejected: true, errorMm };
    }
    const { base, moving } = this;
    const prev = this.transforms.get(moving);
    this.transforms.set(moving, composeTransforms(fit, prev));
    this.connections.push({ base, moving, errorMm, prev });
    this.picks = [];
    this.base = null;
    this.moving = null;
    return { ok: true, applied: true, base, moving, errorMm };
  }

  #assertKnown(name) {
    if (!this.transforms.has(name)) throw new Error(`知らないスキャン名です:${name}`);
  }
}

function reject(reason) {
  return { ok: false, reason };
}
