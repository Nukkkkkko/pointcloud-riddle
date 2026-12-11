import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { webcrypto } from 'node:crypto';

import { answerHash, judgeAnswer, normalizeAnswer } from '../../site/js/finale.js';

// データ生成(Python)のテストと同じ例を読む。片方だけ直して食い違うのを防ぐ。
const { cases } = JSON.parse(readFileSync(new URL('../fixtures/answer_vectors.json', import.meta.url), 'utf-8'));
const subtle = webcrypto.subtle;
const hashOf = (text) => cases.find((c) => c.input === text).sha256;

// 共通の例には、JS の trim が除く垂直タブや BOM を残す例、NFKC と小文字の順番の例も入っている。
test('正規化が、共通の例のとおりになる(NFKC、前後の半角の空白・タブ・CR・LF だけを除く、小文字)(FR5.1、AC6)', () => {
  assert.ok(cases.length > 0);
  for (const c of cases) assert.equal(normalizeAnswer(c.input), c.normalized, c.name);
});

test('ハッシュが、共通の例の SHA-256 のとおりになる(FR5.1、AC6)', async () => {
  for (const c of cases) assert.equal(await answerHash(c.input, subtle), c.sha256, c.name);
});

test('判定:ハッシュの一覧にあれば correct、なければ wrong(FR5.3、AC2)', async () => {
  const hashes = [hashOf('トナカイ'), hashOf('となかい\n')];
  assert.equal(await judgeAnswer('ﾄﾅｶｲ', hashes, subtle), 'correct');
  assert.equal(await judgeAnswer('となかい', hashes, subtle), 'correct');
  assert.equal(await judgeAnswer('しか', hashes, subtle), 'wrong');
  assert.equal(await judgeAnswer('ト ナカイ', hashes, subtle), 'wrong');
});

test('判定:正規化すると空になる入力は empty で、判定しない(FR5.4)', async () => {
  for (const input of ['', '   \t\r\n ', '　　']) {
    assert.equal(await judgeAnswer(input, [hashOf('トナカイ')], subtle), 'empty', JSON.stringify(input));
  }
});

test('判定:Web Crypto がなければ unavailable(NFR6)', async () => {
  assert.equal(await judgeAnswer('トナカイ', [hashOf('トナカイ')], undefined), 'unavailable');
});

test('判定:空の確かめは Web Crypto の確かめより先。Web Crypto がなくても、空は empty(FR5.4、NFR6)', async () => {
  assert.equal(await judgeAnswer('  ', [hashOf('トナカイ')], undefined), 'empty');
});
