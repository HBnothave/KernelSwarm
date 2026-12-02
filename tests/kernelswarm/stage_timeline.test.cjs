const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// Exercise the same pure timeline used by the UI with a deterministic clock.
const sourcePath = ['../../src/kernelswarm/web/app.js', '../src/kernelswarm/web/app.js']
  .map(p => path.resolve(__dirname, p)).find(p => fs.existsSync(p));
assert.ok(sourcePath, 'product app.js is present');
const source = fs.readFileSync(sourcePath, 'utf8');
const start = source.indexOf('function createStageTimeline(');
const end = source.indexOf('\nconst stageTimeline =', start);
assert.ok(start >= 0 && end > start);
const createTimeline = vm.runInNewContext(source.slice(start, end) + '\ncreateStageTimeline;');
const ids = ['spec', 'prior', 'design', 'implement', 'verify', 'optimize', 'deliver'];
function task(statuses, status = 'running', id = 'one') {
  return Object.freeze({id, status, stages: Object.freeze(ids.map((key, i) =>
    Object.freeze({id: key, status: statuses[i] || 'pending', duration_ms: 0.25})))});
}
const done = ids.map(() => 'done');
const states = result => Array.from(result.statuses);

test('instant completion still presents every stage for one second without mutating measurements', () => {
  const timeline = createTimeline(ids), t = task(done, 'completed');
  timeline.reset(t, true);
  const original = JSON.stringify(t);
  for (let i = 0; i < ids.length; i++) {
    const now = i * 1000;
    const current = timeline.update(t, now);
    assert.equal(current.statuses[i], 'running');
    assert.equal(current.delay, 1000);
    assert.equal(timeline.update(t, now + 999).statuses[i], 'running');
    assert.ok(states(current).slice(i + 1).every(s => s === 'pending'));
    timeline.update(t, now + 1000);
  }
  assert.deepEqual(states(timeline.update(t, 7000)), done);
  assert.equal(timeline.update(t, 7000).behind, false);
  assert.equal(JSON.stringify(t), original);
});

test('750 ms polling does not restart the current stage timer', () => {
  const timeline = createTimeline(ids), t = task(done, 'completed');
  timeline.reset(t, true);
  timeline.update(t, 0);
  assert.equal(timeline.update(t, 750).delay, 250);
  assert.equal(timeline.update(t, 1000).statuses[1], 'running');
  assert.equal(timeline.update(t, 1500).delay, 500);
  assert.equal(timeline.update(t, 2000).statuses[2], 'running');
});

test('a real slow stage is never completed early or given another artificial second', () => {
  const timeline = createTimeline(ids), running = task(['running']);
  timeline.reset(running, true);
  assert.equal(timeline.update(running, 0).delay, null);
  assert.equal(timeline.update(running, 5000).statuses[0], 'running');
  const finished = timeline.update(task(['done', 'running']), 5100);
  assert.equal(finished.statuses[0], 'done');
  assert.equal(finished.statuses[1], 'running');
  assert.equal(finished.delay, null);
});

test('approval pause does not animate unstarted work; approval continues the same timeline', () => {
  const timeline = createTimeline(ids), waiting = task(['done', 'done', 'done'], 'awaiting_approval');
  timeline.reset(waiting, true);
  for (const now of [0, 1000, 2000]) timeline.update(waiting, now);
  const paused = timeline.update(waiting, 3000);
  assert.equal(paused.behind, false);
  assert.equal(paused.delay, null);
  assert.equal(paused.statuses[3], 'pending');
  timeline.update(waiting, 20000);
  const resumed = timeline.update(task(done, 'completed'), 21000);
  assert.equal(resumed.statuses[3], 'running');
  assert.equal(resumed.delay, 1000);
});

test('a failed gate stops presentation before optimization and delivery', () => {
  const timeline = createTimeline(ids);
  const failed = task(['done', 'done', 'done', 'done', 'failed'], 'failed');
  timeline.reset(failed, true);
  for (const now of [0, 1000, 2000, 3000, 4000, 5000]) timeline.update(failed, now);
  const result = timeline.update(failed, 6000);
  assert.deepEqual(states(result), ['done', 'done', 'done', 'done', 'failed', 'pending', 'pending']);
  assert.equal(result.delay, null);
  assert.equal(result.behind, false);
});

test('cancellation stops queued presentation immediately', () => {
  const timeline = createTimeline(ids), t = task(done, 'completed');
  timeline.reset(t, true);
  timeline.update(t, 0);
  const result = timeline.update(task(['done', 'running'], 'cancelled'), 100);
  assert.equal(result.delay, null);
  assert.equal(result.behind, false);
  assert.equal(result.statuses[2], 'pending');
});

test('history selection and switching tasks do not replay old timers', () => {
  const timeline = createTimeline(ids), t = task(done, 'completed');
  timeline.reset(t, true);
  timeline.update(t, 0);
  timeline.reset(t, false);
  assert.deepEqual(states(timeline.update(t, 100)), done);
  const next = task(['done'], 'awaiting_approval', 'two');
  assert.equal(timeline.update(next, 200).statuses[0], 'done');
  timeline.reset(next, true);
  assert.equal(timeline.update(next, 300).statuses[0], 'running');
});

test('a background-tab time jump still gives the next stage its own visible interval', () => {
  const timeline = createTimeline(ids), t = task(done, 'completed');
  timeline.reset(t, true);
  timeline.update(t, 0);
  const result = timeline.update(t, 30000);
  assert.equal(result.statuses[0], 'done');
  assert.equal(result.statuses[1], 'running');
  assert.equal(result.statuses[2], 'pending');
  assert.equal(result.delay, 1000);
});
