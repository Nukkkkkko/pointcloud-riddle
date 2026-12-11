// 最後の答えの正規化、ハッシュ、判定。Three.js にも画面にも依存しない。
// 正規化とハッシュは、データ生成(datagen/src/pcgen/finale.py)と同じ結果になること。
// 共通の例は tests/fixtures/answer_vectors.json にあり、両方のテストが読む。

// 前後から除く空白は、半角の空白・タブ・CR・LF だけ(JS の trim は、垂直タブや BOM まで除くので使わない)。
const EDGE_SPACES = /^[ \t\r\n]+|[ \t\r\n]+$/g;

// NFKC にそろえ、前後の空白を除き、小文字にする。
export function normalizeAnswer(text) {
  return text.normalize('NFKC').replace(EDGE_SPACES, '').toLowerCase();
}

// 正規化した表記の UTF-8 の SHA-256(小文字の16進)。subtle は Web Crypto の SubtleCrypto。
export async function answerHash(text, subtle) {
  const bytes = new TextEncoder().encode(normalizeAnswer(text));
  const digest = await subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, '0')).join('');
}

// 入力を判定して 'empty'、'unavailable'、'correct'、'wrong' のどれかを返す。
// 正規化すると空なら、Web Crypto を確かめる前に 'empty'。
// subtle は、ブラウザでは globalThis.crypto?.subtle(http の LAN の IP で開くと undefined)。
export async function judgeAnswer(input, hashes, subtle) {
  if (normalizeAnswer(input) === '') return 'empty';
  if (!subtle) return 'unavailable';
  return hashes.includes(await answerHash(input, subtle)) ? 'correct' : 'wrong';
}
