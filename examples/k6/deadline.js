// SPDX-License-Identifier: Apache-2.0
// One local k6 clock. Call beginWorkload at the planned origin, before any queueing.
import { sleep } from 'k6';
import exec from 'k6/execution';
import { Trend } from 'k6/metrics';

const receipt = new Trend('dwa_completed_ms', true);
const now = () => exec.instance.currentTestRunDuration;
const validId = id => typeof id === 'string' && /^[a-zA-Z0-9_-]{1,64}$/.test(id);

export function beginWorkload(run, workload, policy = null) {
  const origin = now();
  const name = workload && workload.workload;
  if (!validId(run) || !validId(name) || !Array.isArray(workload.slots) || !workload.slots.length)
    exec.test.abort('Expected a run ID and a workload with planned slots');
  if (policy !== null && !['control', 'reactive', 'upstream'].includes(policy))
    exec.test.abort('Unknown policy');

  const pending = new Map();
  for (const {slot, due_ms} of workload.slots) {
    if (!validId(slot) || pending.has(slot) ||
        !Number.isInteger(due_ms) || due_ms < 0 || due_ms > 86400000)
      exec.test.abort('Invalid or duplicate planned slot');
    pending.set(slot, due_ms);
  }

  // send(tags) must return one synchronous HTTP response immediately on receipt.
  return function measure(slot, send) {
    if (!pending.has(slot)) exec.test.abort('Unplanned or repeated slot');
    const due = pending.get(slot);
    pending.delete(slot);
    const tags = {
      dwa_run: run, dwa_workload: name, dwa_slot: slot, dwa_due_ms: String(due)
    };
    if (policy !== null) tags.dwa_policy = policy;
    let wait;
    while ((wait = due - (now() - origin)) > 0) sleep(wait / 1000);
    const response = send({...tags});
    const at = Math.floor(now() - origin);
    if (!response || response.status !== 200 || response.error_code)
      exec.test.abort('Expected one successful HTTP 200 response');
    receipt.add(at, tags);
    return response;
  };
}
