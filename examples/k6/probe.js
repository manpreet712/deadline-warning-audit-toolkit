// SPDX-License-Identifier: Apache-2.0
// Single-process measurement check. Each copy uses the same schedule and no scaling.
import { sleep } from 'k6';
import http from 'k6/http';
import exec from 'k6/execution';
import { Trend } from 'k6/metrics';
const receipt = new Trend('dwa_completed_ms', true);
const plan = JSON.parse(open('./plan.json'));
const elapsed = () => exec.instance.currentTestRunDuration;
export const options = { vus: 1, iterations: 1, maxRedirects: 0, throw: true };

export default function () {
  const port = __ENV.DWA_PORT;
  if (!/^[0-9]{1,5}$/.test(port)) throw Error('Use local_capture.py');
  for (const w of plan.workloads) {
    const copies = __ENV.DWA_SINGLE === '1' ? [null] : ['control', 'reactive', 'upstream'];
    for (const policy of copies) {
      const start = elapsed();
      for (const {slot, due_ms} of w.slots) {
        const wait = due_ms - (elapsed() - start);
        if (wait > 0) sleep(wait / 1000);
        // Deliberate queueing in front of the client. HTTP timing excludes it.
        if (slot === 'b') sleep(0.400);
        const tags = {
          dwa_run: plan.run, dwa_workload: w.workload,
          dwa_slot: slot, dwa_due_ms: String(due_ms)
        };
        if (policy !== null) tags.dwa_policy = policy;
        const response = http.get('http://127.0.0.1:' + port + '/work', {tags, timeout: '2s'});
        const at = Math.floor(elapsed() - start);
        if (response.status !== 200 || response.body !== 'ok') exec.test.abort('No valid response');
        receipt.add(at, tags);
      }
    }
  }
}
