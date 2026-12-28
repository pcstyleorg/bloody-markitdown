const { execFileSync } = require('node:child_process');
const { readFileSync } = require('node:fs');
const assert = require('node:assert/strict');

console.log(process.version, process.arch, process.report.getReport().header.glibcVersionRuntime);
assert.equal(process.versions.node.split('.')[0], '18');
const file = '/work/testdata/files/test.docx';
const expected = readFileSync('testdata/expected/test.docx.md', 'utf8');
const cli = execFileSync('build/package/markitdown', [file], { encoding: 'utf8' });
assert.equal(cli.trimEnd(), expected.trimEnd());

const requests = [
    { id: 1, method: 'initialize', params: { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'lambda', version: '1' } } },
    { method: 'notifications/initialized' },
    { id: 2, method: 'tools/call', params: { name: 'convert_to_markdown', arguments: { uri: `file://${file}` } } },
];
const input = requests.map(r => JSON.stringify({ jsonrpc: '2.0', ...r }) + '\n').join('');
const output = execFileSync('build/package/markitdown-mcp', [], { input, encoding: 'utf8' });
const response = output.trim().split('\n').map(JSON.parse).find(r => r.id === 2);
assert.equal(response.result.content[0].text, expected);
