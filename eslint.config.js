// JavaScript の検査の設定。対象は site/js/(ブラウザで動く)、tests/viewer/(Node で動く)、この設定ファイル。
// 規則は @eslint/js の推奨。実行は package.json の scripts の lint(手元でも GitHub Actions でも同じ)。
import js from '@eslint/js';
import globals from 'globals';

export default [
  js.configs.recommended,
  { files: ['site/js/**/*.js'], languageOptions: { globals: globals.browser } },
  { files: ['tests/viewer/**/*.js', 'eslint.config.js'], languageOptions: { globals: globals.node } },
];
