import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { createContext, runInContext } from 'node:vm';

const html = readFileSync(new URL('../studio.html', import.meta.url), 'utf8');
const update = html.slice(html.indexOf('function updateFeedback()'), html.indexOf('function openFeedback('));
const feedback = html.slice(html.indexOf('async function feedback('), html.indexOf('function refresh('));
const nodes = new Map();
const elements = id => {
    if (!nodes.has(id)) nodes.set(id, {open:true, dataset:{}, value:'', replaceChildren() {}, append() {}});
    return nodes.get(id);
};
let revision = null;
let events = [];
let approve = false;
const testimony = {
    unhandled:['Unavailable editing capability: pacing.'],
    status:'confirmation', id:'feedback-id',
    semantic_proposal:{labels:['Larger captions']},
};
const context = createContext({
    $: elements,
    revision: () => revision,
    feedbackTarget:{job:{id:'original', options:{}, files:['original.mp4']}, index:0},
    project:{jobs:[]},
    say: (message, id) => { elements(id).textContent = message; },
    revisionKey: '',
    node: () => ({append(){}}),
    video: () => ({}),
    active: () => false,
    messages:{},
    window:{confirm: () => approve},
    api: async (route, body) => {
        events.push([route,body]);
        return route === 'feedback' ? [testimony] : {id:'revision'};
    },
});
runInContext(update + '\n' + feedback, context);
await runInContext("feedback('revise')", context);
assert.deepEqual(events.map(([route]) => route), ['feedback']);
assert.match(elements('feedbackStatus').textContent, /skipped/);

approve = true;
events = [];
await runInContext("feedback('revise')", context);
assert.deepEqual(events.map(([route]) => route), ['feedback','auto']);
assert.equal(events[1][1].confirm_feedback, true);
assert.equal(events[0][1].verdict, 'revise');

revision = {id:'failed',state:'failed',error:'Unable to decode',options:{feedback_unhandled:testimony.unhandled}};
runInContext('updateFeedback()', context);
assert.equal(elements('feedbackStatus').textContent, 'Revision failed. Unable to decode');
assert.equal(elements('decision').hidden, true);

revision = {id:'done',state:'completed',files:['revision.mp4'],options:{feedback_unhandled:testimony.unhandled}};
runInContext('updateFeedback()', context);
assert.match(elements('feedbackStatus').textContent, /Supported changes rendered/);
assert.equal(elements('decision').hidden, false);
await runInContext("feedback('keep')", context);
assert.equal(events.at(-1)[1].verdict,'keep');
assert.equal(events.at(-1)[1].job,'done');
console.log('Confirmation, cancellation, render failure, partial completion and later approval passed.');
