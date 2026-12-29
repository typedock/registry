// Only run against the two reviewed official plugins, in a disposable process.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const vm = require('node:vm');

function load(slug) {
  const db = new Map(), routes = {};
  let id = 0;
  const ctx = {
    kv: {
      get: key => db.get(key),
      set: (key, value) => db.set(key, JSON.stringify(value)),
      list: ({prefix}) => [...db].filter(([k]) => k.startsWith(prefix))
        .map(([key, value]) => ({key, value}))
    },
    newId: () => String(++id), now: () => '2026-01-01T00:00:00Z',
    registerAdminMenu() {}, hasCapability: () => false,
    escapeHtml: s => String(s), getSiteOption: () => '',
    registerAdminRoute: (m, path, fn) => routes[m + path] = fn,
    registerRoute: (m, path, fn) => routes[m + path] = fn,
    registerComponent: (name, label, fn) => routes[name] = fn,
    addRedirectResolver: fn => routes.resolve = fn
  };
  const js = fs.readFileSync(process.argv[2] + '/' + slug + '/plugin.js', 'utf8');
  vm.runInNewContext(js + '\nboot(ctx)', {ctx});
  return {db, routes};
}

const form = load('form');
form.routes['POST/forms/create']({form: {name: 'contact', notify_email: 'none'}});
const html = form.routes.form({name: 'contact'}, {});
assert.match(html, /plugins\/form\/submit/);
const data = {name:'Test', email:'test@example.org', message:'Hello'};
for (const field of Object.keys(data)) assert.ok(html.includes('name="' + field + '"'));
const req = {headers:{accept:'application/json'}, form:{...data, form_name:'contact'}};
assert.equal(form.routes['POST/submit'](req).json.ok, true);
assert.equal(form.routes['POST/submit']({...req, form:{...req.form, _hp_website:'spam'}}).status, 400);
const records = [...form.db].filter(([k]) => k.startsWith('sub:'));
assert.equal(records.length, 1);
assert.deepEqual(JSON.parse(JSON.parse(records[0][1]).payload_json), data);
const redirect = load('redirect');
redirect.routes['POST/create']({form:{source_path:'/old', target_url:'/new', status_code:'301'}});
const hit = redirect.routes.resolve('/old', '');
assert.equal(hit.target, '/new');
assert.equal(hit.status, 301);
assert.equal(JSON.parse(redirect.db.get('rule:1')).hits, 1);
assert.ok(!redirect.routes.resolve('/other', ''));
console.log('Form submission, spam rejection, redirect and KV counter passed.');
