// SPDX-License-Identifier: Apache-2.0
// Single-process measurement check. Each copy uses the same schedule and no scaling.
import { sleep } from 'k6';
import http from 'k6/http';
import exec from 'k6/execution';
import { beginWorkload } from './deadline.js';

const plan = JSON.parse(open('./plan.json'));
export const options = { vus: 1, iterations: 1, maxRedirects: 0, throw: true };

export default function () {
  const port = __ENV.DWA_PORT;
  if (!/^[0-9]{1,5}$/.test(port)) exec.test.abort('Use local_capture.py');
  for (const w of plan.workloads) {
    const copies = __ENV.DWA_SINGLE === '1' ? [null] : ['control', 'reactive', 'upstream'];
    for (const policy of copies) {
      const measure = beginWorkload(plan.run, w, policy);
      for (const {slot} of w.slots) {
        const response = measure(slot, tags => {
          // Deliberate queueing in front of the client. HTTP timing excludes it.
          if (slot === 'b') sleep(0.400);
          return http.get('http://127.0.0.1:' + port + '/work', {tags, timeout: '2s'});
        });
        if (response.body !== 'ok') exec.test.abort('Unexpected response body');
      }
    }
  }
}
