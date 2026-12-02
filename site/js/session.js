// 位置合わせの操作ルール。描画(Three.js)に依存しない。
// 点は「いま画面に出ている座標(スキャンの現在の変換をかけた後)」で渡す。

import {
  composeTransforms,
  distance,
  fitRigidTransform,
  identityTransform,
  meanErrorMm,
  minTriangleAngleDeg,
} from './align.js';

export const PAIRS_REQUIRED = 3;
export const MIN_POINT_SEPARATION_M = 0.01; // 同じスキャンで、これより近い点は選べない(1 cm)
export const MIN_TRIANGLE_ANGLE_DEG = 10; // 3点でできる三角形の最小の角がこれ未満だと一直線とみなす

const RETRY_HINT = '元に戻して別の順番でつないでください。';

export class AlignSession {
  // names: スキャンの名前を、つなぐ順番(A、B、C、...)に並べた配列
  constructor(names) {
    if (!Array.isArray(names) || names.length < 2) throw new Error('スキャンは2つ以上必要です');
    this.names = [...names];
    this.transforms = new Map(this.names.map((n) => [n, identityTransform()]));
    this.connections = []; // { base, moving, errorMm } つないだ順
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

  // 後からつないだ側(動かしたスキャン)のつなぎ情報。なければ null。
  getConnection(name) {
    return this.connections.find((c) => c.moving === name) ?? null;
  }

  selectBase(name) {
    if (name !== null) {
      this.#assertKnown(name);
      if (name === this.moving) return reject('基準と動かすスキャンは別のスキャンにしてください。');
    }
    this.base = name;
    this.picks = [];
    return { ok: true };
  }

  selectMoving(name) {
    if (name !== null) {
      this.#assertKnown(name);
      if (this.isConnected(name)) {
        return reject(`スキャン ${name} はすでにつないであるので、動かすスキャンには選べません。${RETRY_HINT}`);
      }
      if (name === this.base) return reject('基準と動かすスキャンは別のスキャンにしてください。');
    }
    this.moving = name;
    this.picks = [];
    return { ok: true };
  }

  // いま選ぶ点の案内。基準と動かすスキャンが決まっていないときは null。
  expectedPick() {
    if (!this.base || !this.moving || this.picks.length >= PAIRS_REQUIRED * 2) return null;
    const side = this.picks.length % 2 === 0 ? 'base' : 'moving';
    return {
      side,
      scan: side === 'base' ? this.base : this.moving,
      pair: Math.floor(this.picks.length / 2) + 1,
      total: PAIRS_REQUIRED,
    };
  }

  pickPoint(scan, point) {
    const expected = this.expectedPick();
    if (!expected) return reject('先に基準のスキャンと動かすスキャンを選んでください。');
    if (scan !== expected.scan) {
      const side = expected.side === 'base' ? '基準' : '動かす';
      return reject(`いま選ぶのは${side}スキャン ${expected.scan} の点です。`);
    }
    const sameScan = this.picks.filter((p) => p.scan === scan).map((p) => p.point);
    if (sameScan.some((p) => distance(p, point) < MIN_POINT_SEPARATION_M)) {
      return reject('同じスキャンで、すでに選んだ点とほぼ同じ場所です(1 cm以内)。別の場所を選んでください。');
    }
    if (sameScan.length === 2 && minTriangleAngleDeg(sameScan[0], sameScan[1], point) < MIN_TRIANGLE_ANGLE_DEG) {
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

  // scan を元の位置に戻す。後からそれにつないだスキャンも一緒に戻す。戻したスキャン名の配列を返す。
  reset(name) {
    this.#assertKnown(name);
    const targets = new Set();
    if (this.getConnection(name)) targets.add(name);
    const addChildren = (parent) => {
      for (const c of this.connections) {
        if (c.base === parent && !targets.has(c.moving)) {
          targets.add(c.moving);
          addChildren(c.moving);
        }
      }
    };
    addChildren(name);
    this.#release(targets);
    return [...targets];
  }

  resetAll() {
    const targets = new Set(this.connections.map((c) => c.moving));
    this.#release(targets);
    return [...targets];
  }

  // すべてのスキャンが1つにつながったか。
  isComplete() {
    const roots = this.names.filter((n) => this.isConnected(n) && !this.getConnection(n));
    return this.names.every((n) => this.isConnected(n)) && roots.length === 1;
  }

  // 動かせるスキャンが残っていないのに組み上がっていないときの説明。問題なければ null。
  stuckMessage() {
    const unconnected = this.names.filter((n) => !this.isConnected(n));
    if (unconnected.length > 0 || this.isComplete()) return null;
    return `動かせるスキャンが残っていませんが、まだ1つにつながっていません。${RETRY_HINT}`;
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
    const { base, moving } = this;
    this.transforms.set(moving, composeTransforms(fit, this.transforms.get(moving)));
    const errorMm = meanErrorMm(fit, movingPoints, basePoints);
    this.connections.push({ base, moving, errorMm });
    this.picks = [];
    this.base = null;
    this.moving = null;
    return { ok: true, applied: true, base, moving, errorMm };
  }

  #release(targets) {
    this.connections = this.connections.filter((c) => !targets.has(c.moving));
    for (const name of targets) this.transforms.set(name, identityTransform());
    this.picks = [];
    this.base = null;
    this.moving = null;
  }

  #assertKnown(name) {
    if (!this.transforms.has(name)) throw new Error(`知らないスキャン名です:${name}`);
  }
}

function reject(reason) {
  return { ok: false, reason };
}
