const fs = require('fs');
const path = 'part2-vm/config/openclaw.json';
let content = fs.readFileSync(path, 'utf-8');
const updated = content.replace(/ROUTER_URL_FROM_PART1_BUILD_REPORT/g, 'https://openclaw-llm-router.fasg-router.workers.dev/v1');
fs.writeFileSync(path, updated, 'utf-8');
console.log('Done.');
try {
  const data = JSON.parse(updated);
  const str = JSON.stringify(data);
  const match = str.match(/"baseURL":"([^"]+)"/);
  console.log('baseURL =', match ? match[1] : 'updated - check file manually');
} catch(e) {
  console.log('File updated - JSON parse skipped');
}
