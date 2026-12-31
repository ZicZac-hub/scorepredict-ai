/* The V68 page. It draws what v68_site.py sends and adds nothing: a value that is missing is shown as missing.
   Every text goes in through textContent, so nothing from a data source can become markup. */
'use strict';
const TABS = { double: 'Double 5', matches: 'Matches', models: 'Models', record: 'Record', system: 'System' };
const ENGINES = ['V65', 'V66', 'V67'];
const state = { tab: 'double', leg: 0, open: new Set() };
let data = null, waiting = 0, drawnDay = null;

/* ---------- small helpers ---------- */
function el(tag, attrs, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'on') node.addEventListener('click', v);
    else if (k === 'cls') node.className = v;
    else if (k === 'width') node.style.width = v;
    else if (k === 'fill') node.style.background = v;
    else node.setAttribute(k, v === true ? '' : v);
  }
  node.append(...kids.flat(9).filter(k => k != null && k !== false).map(k => k instanceof Node ? k : document.createTextNode(String(k))));
  return node;
}
const zone = 'Australia/Sydney';
const at = (iso, opt) => iso ? new Intl.DateTimeFormat('en-AU', { timeZone: zone, ...opt }).format(new Date(iso)) : '–';
const when = iso => at(iso, { weekday: 'short', day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false });
const clock = iso => at(iso, { hour: '2-digit', minute: '2-digit', hour12: false });
const onDay = (d, opt) => new Intl.DateTimeFormat('en-AU', { timeZone: 'UTC', ...opt }).format(new Date(d + 'T00:00:00Z'));
const pct = (x, n = 1) => x == null ? '–' : (100 * x).toFixed(n) + '%';
const num = (x, n = 2) => x == null ? '–' : Number(x).toFixed(n);
const whole = x => x == null ? '–' : Number(x).toLocaleString('en-AU');
const mins = x => x == null ? '–' : x < 120 ? `${Math.round(x)} min` : `${(x / 60).toFixed(1)} h`;
const list = (rows, none) => rows && rows.length ? el('ul', {}, rows.map(r => el('li', {}, r))) : el('p', { cls: 'small' }, none || 'None.');
const section = (title, note, ...kids) => el('section', { id: title.toLowerCase().replace(/[^a-z0-9]+/g, '-') }, el('h2', {}, title), note && el('p', { cls: 'small' }, note), ...kids);
const meter = share => el('div', { cls: 'meter' }, el('i', { width: `${Math.max(0, Math.min(100, 100 * share))}%` }));
const tag = (text, kind) => el('span', { cls: 'tag ' + (kind || '') }, text);
function table(heads, rows, right = []) {
  if (!rows.length) return null;
  return el('div', { cls: 'scroll', tabindex: '0', role: 'group', 'aria-label': 'Table' }, el('table', { cls: 't' },
    el('thead', {}, el('tr', {}, heads.map((h, i) => el('th', { cls: right.includes(i) && 'r' }, h)))),
    el('tbody', {}, rows.map(r => el('tr', { cls: r.own && 'own' }, (r.cells || r).map((c, i) => el('td', { cls: right.includes(i) && 'r' }, c ?? '–')))))));
}
/* An opened part stays open when newer data arrives. */
function more(id, title, right, ...kids) {
  const node = el('details', { open: state.open.has(id) }, el('summary', {}, right && el('span', { cls: 'r' }, right), title), el('div', {}, kids));
  node.addEventListener('toggle', () => node.open ? state.open.add(id) : state.open.delete(id));
  return node;
}
/* The stored files are sorted by name. These are the orders a reader expects. */
const MOMENTS = ['midnight', 'T-120', 'T-90', 'T-60', 'T-45', 'T-25'], LEVELS = ['exceptional', 'high', 'moderate', 'low', 'insufficient'], KNOWN = ['V68', 'V67', 'V66', 'V65', 'V64', 'V63', 'V66 + Bookmakers', 'Bookmakers alone', 'Football alone', 'equal weights'];
const ordered = (x, order) => order.filter(k => x && x[k]).map(k => [k, x[k]]);
const lines = rows => rows.map(r => r.join(' and ')).join(', ');
const outcome = r => ({ home: 'home win', draw: 'draw', away: 'away win' })[r] || r;
const good = s => ({ won: 'good', successful: 'good', running: 'good', answered: 'good', lost: 'bad', failed: 'bad', invalid: 'bad', disconnected: 'bad', stale: 'bad', missed: 'bad' })[s];

/* ---------- Double 5 ---------- */
function digit(score) {
  const [a, b] = score.split('-');
  return el('span', { cls: 'digit', role: 'text', 'aria-label': `${a} to ${b}` }, el('i', {}, a), el('i', {}, b));
}
const lamp = (name, v, fresh) => el('span', { cls: `lamp ${v == null ? 'none' : v ? 'on' : ''} ${fresh ? 'new' : ''}`, role: 'img', 'aria-label': `${name}: ${v == null ? 'no answer' : v ? 'has this line' : 'does not have this line'}` });

function board(d) {
  const x = d.double, fresh = drawnDay !== d.day;
  const timer = !d.locked && d.lock_at ? el('span', {}, el('small', {}, 'Locks in '), el('span', { cls: 'big', id: 'timer', 'data-at': d.lock_at }, '')) : d.state === 'locked' ? el('span', {}, el('small', {}, 'First kickoff in '), el('span', { cls: 'big', id: 'timer', 'data-at': d.first_kickoff }, '')) : null;
  const head = el('div', { cls: 'status' }, el('span', {}, el('b', {}, d.label), ' ', el('small', {}, d.locked ? `since ${when(d.issued)} Sydney` : x ? `worked out ${when(d.cutoff)} from ${whole(d.seen && d.seen.worked_out)} matches with fresh prices. Prices expire ${when(d.preview_expires)} Sydney. This pair can change` : '')), timer);
  if (!x) {
    const seen = d.seen || {};
    const why = d.why || [seen.why || 'V68 has not looked at this day yet'];
    return el('div', { cls: 'board' }, head, why.map(w => el('p', {}, w + (/[.!?]$/.test(w) ? '' : '.'))),
      seen.at && el('p', { cls: 'small' }, `Last look ${when(seen.at)}: ${whole(seen.open_senior_matches)} open senior matches, ${whole(seen.worked_out)} with fresh prices and at least two forecasts, ${whole(seen.pairs_compared)} pairs compared.`),
      seen.football && seen.football.length ? [el('h3', {}, 'What football results alone would favour'), el('p', { cls: 'small' }, 'A first look without any price. It is not a prediction.'), table(['Pair', 'Five lines'], seen.football.map(f => [f.matches.join(' and '), pct(f.coverage)]), [1])] : null);
  }
  return el('div', { cls: 'board' }, head,
    el('div', { cls: 'pair' }, x.matches.map(m => el('div', {}, el('small', {}, `Match ${m.letter}, ${m.league}`), el('b', {}, `${m.home_team} v ${m.away_team}`), m.score ? el('div', { cls: 'big score' }, m.score) : null, el('small', {}, when(m.kickoff_utc))))),
    el('table', { cls: 'lines' },
      el('thead', {}, el('tr', {}, el('th', {}, 'Line'), el('th', {}, 'Match A'), el('th', {}, 'Match B'), el('th', {}, 'V65 V66 V67'), el('th', { cls: 'odds' }, 'Chance'))),
      el('tbody', {}, x.lines.map(l => el('tr', { cls: l.hit && 'hit' }, el('td', { cls: 'no' }, l.n), el('td', {}, digit(l.a)), el('td', {}, digit(l.b)), el('td', {}, el('span', { cls: 'lamps' }, ENGINES.map(k => lamp(k, l.votes[k], fresh)))), el('td', { cls: 'odds' }, pct(l.chance, 2)))))),
    el('div', { cls: 'legend' }, el('span', {}, el('i', { cls: 'lamp on' }), 'has this line in its own five'), el('span', {}, el('i', { cls: 'lamp' }), 'does not'), x.engines.some(e => e.state !== 'answered') && el('span', {}, el('i', { cls: 'lamp none' }), 'no answer')),
    el('div', { cls: 'sum' }, el('div', {}, el('small', {}, 'One of the five comes in'), el('div', { cls: 'big' }, pct(x.coverage))), el('div', {}, el('small', {}, 'All five miss'), el('div', { cls: 'big' }, pct(x.miss)))),
    meter(x.coverage),
    el('button', { cls: 'act', on: () => { state.open.add('why'); draw(); document.getElementById('why-this-pick').scrollIntoView({ block: 'start' }); } }, 'Why this pick?'));
}

function consensus(d) {
  const x = d.double, a = x.alignment, so = a.so_far || {};
  return section('Triple model consensus', 'Three separate questions. More agreement has not been shown to mean more hits, so it has no weight in the choice.',
    el('div', { cls: 'verdict' },
      el('div', {}, el('small', {}, 'Chose this pair'), el('span', { cls: 'big' }, `${a.same_pair} of 3`), el('small', {}, a.same_pair_engines.join(', ') || 'none')),
      el('div', {}, el('small', {}, 'Lines shared by all three'), el('span', { cls: 'big' }, `${a.shared_by_all} of 5`), el('small', {}, `${a.shared_by_two} more shared by two`)),
      el('div', {}, el('small', {}, 'In their own top tenth'), el('span', { cls: 'big' }, a.high.known ? `${a.high.count} of ${a.high.known}` : '–'), el('small', {}, a.high.known < 3 ? 'insufficient history' : '')),
      el('div', {}, el('small', {}, 'Evidence'), el('span', { cls: 'big' }, x.quality.state), el('small', {}, x.matches.some(m => m.lineups) ? 'confirmed line-ups' : 'line-ups not confirmed'))),
    el('p', {}, el('b', {}, a.name), `. ${a.why}.`),
    el('p', { cls: 'small' }, so.settled ? `This level so far: ${so.won} of ${so.settled} finished doubles won${so.range ? `, which fits a real rate between ${pct(so.range[0], 0)} and ${pct(so.range[1], 0)}` : ''}.` : 'This level has no finished double yet, so no hit rate can be said.'),
    el('div', { cls: 'three' }, x.engines.map(e => el('div', {}, el('h3', {}, e.name), el('small', {}, e.about),
      e.state !== 'answered' ? el('p', { cls: 'bad' }, `No answer: ${e.why || 'unknown'}`) :
        el('dl', {}, el('dt', {}, 'Five lines here'), el('dd', {}, pct(e.coverage)), el('dt', {}, 'Percentile of its days'), el('dd', {}, e.percentile == null ? 'insufficient history' : num(e.percentile, 0)), el('dt', {}, 'Outcome'), el('dd', {}, e.results.map(outcome).join(', ')),
          el('dt', {}, 'Goals'), el('dd', {}, e.goals.map(g => `${num(g[0], 1)}–${num(g[1], 1)}`).join(', ')), el('dt', {}, 'Its own pair'), el('dd', {}, e.own_matches ? e.own_matches.join(' and ') : 'none'), el('dt', {}, 'Matches answered'), el('dd', {}, whole(e.answered)))))),
    Object.keys(a.shared_bookmakers).length ? el('p', { cls: 'small' }, `The engines are not independent: ${Object.entries(a.shared_bookmakers).map(([k, n]) => `${k} read ${n} of the same bookmakers`).join(', ')}.`) : null,
    x.quality.missing.length ? el('p', { cls: 'small' }, `Missing: ${x.quality.missing.join(', ')}.`) : null);
}

function officialPick(d) {
  const o = d.official;
  return section('Official V65 prediction', 'The official pick. V68 runs beside it and cannot change it.',
    o.state === 'none' ? el('p', {}, o.why + '.') : o.state === 'named' ? [el('p', {}, el('b', {}, o.matches.join(' and ')), ' ', tag('Matches chosen')), el('p', { cls: 'small' }, 'V65 has chosen these two matches. Its five scores lock at midnight Sydney.')] : [
      el('p', {}, el('b', {}, o.matches.map(m => m.name).join(' and ')), ' ', tag(data.states[o.state] || 'Locked', good(o.state))),
      el('p', { class: 'nums' }, lines(o.lines)),
      el('p', { cls: 'small' }, `All five together ${pct(o.coverage)}. Locked ${when(o.issued)}. ${o.engine || ''}`)]);
}

/* V68's five for the pairs that V65 and the owner named. The same engines, prices and rules as its own pick. */
function namedPairs(d) {
  const rows = d.named || [];
  if (!rows.length) return null;
  return section('V68 on the official pair and your pairs', 'V68 scores the pairs that V65 and you named with the same engines, prices, checks and priority as its own pick. V65\'s official five stays as it is.', rows.map(p => {
    const v = p.V65, only = v ? v.not_in_V68 : [], added = v && v.same_pair ? (p.lines || []).filter(l => l.in_V65 === false) : [];
    const top = el('div', { cls: 'status' }, el('span', {}, el('b', {}, p.title), ' ', tag(p.label, good(p.state)), ' ', el('small', {}, p.locked ? `locked ${when(p.issued)} Sydney` : p.lines ? `provisional, worked out ${when(p.cutoff)}. It locks from ${when(p.opens)}` : p.opens && p.state === 'waiting' && new Date(p.opens) > new Date(data.now) ? `locks from ${when(p.opens)} Sydney` : '')));
    const pair = el('div', { cls: 'pair' }, p.matches.map(m => el('div', {}, m.league && el('small', {}, m.league), el('b', {}, m.name), m.score ? el('div', { cls: 'big score' }, m.score) : null, m.kickoff_utc && el('small', {}, when(m.kickoff_utc)))));
    if (!p.lines) return el('div', { cls: 'board named' }, top, pair, (p.why || []).map(w => el('p', {}, w + (/[.!?]$/.test(w) ? '' : '.'))));
    return el('div', { cls: 'board named' }, top, pair,
      el('table', { cls: 'lines' }, el('thead', {}, el('tr', {}, el('th', {}, 'Line'), el('th', {}, 'Match 1'), el('th', {}, 'Match 2'), el('th', {}, v && v.same_pair ? 'In V65' : ''), el('th', { cls: 'odds' }, 'Chance'))),
        el('tbody', {}, p.lines.map(l => el('tr', { cls: l.hit && 'hit' }, el('td', { cls: 'no' }, l.n), el('td', {}, digit(l.a)), el('td', {}, digit(l.b)), el('td', {}, l.in_V65 == null ? '' : l.in_V65 ? 'yes' : el('b', {}, 'new')), el('td', { cls: 'odds' }, pct(l.chance, 2)))))),
      el('div', { cls: 'sum' }, el('div', {}, el('small', {}, 'One of the five comes in'), el('div', { cls: 'big' }, pct(p.coverage))), el('div', {}, el('small', {}, 'All five miss'), el('div', { cls: 'big' }, pct(p.miss)))), meter(p.coverage),
      v ? el('p', {}, !v.same_pair ? `V65 locked other matches later: ${v.matches.join(' and ')}. This five is no longer counted.` : only.length ? `V65 has ${lines(only)} where V68 has ${lines(added.map(l => [l.a, l.b]))}. V65 gives its own five ${pct(v.coverage)}.` : `The same five as V65, which gives them ${pct(v.coverage)}.`,
        v.same_pair && ['won', 'lost'].includes(v.state) ? [' V65 ', tag(data.states[v.state], good(v.state))] : null) : p.locked ? el('p', { cls: 'small' }, 'V65 has no locked five for this pair yet.') : null,
      p.claude ? el('p', { cls: 'small' }, `${p.claude.said}.`) : null,
      p.review ? el('p', {}, el('b', {}, `${p.review.scores.join(' and ')}: ${p.review.kind}. `), `The real pair stood at rank ${whole(p.review.rank)} of 10,000. `, [...p.review.what_broke_the_lines, ...p.review.notes].join('. ')) : null,
      more(`named-${p.track}`, 'Risks, engines and later looks', null,
        p.risks.length ? [el('h3', {}, 'What would end all five lines'), p.risks.map(w => el('div', { cls: 'risk' }, el('span', {}, w.text), el('span', { cls: 'nums' }, pct(w.ends_all, 0)), meter(w.ends_all)))] : null,
        el('h3', {}, 'The three engines on this pair'), table(['Engine', 'Its own five', 'Together'], p.engines.map(e => [e.name, e.lines ? lines(e.lines) : e.why || 'no answer', pct(e.coverage)]), [2]), el('p', { cls: 'small' }, `${p.shared_by_all} of 5 lines are shared by all three. ${STEPS[p.step] || ''}`),
        el('h3', {}, 'Second five, for comparison'), el('p', {}, `${lines(p.second.lines)}, together ${pct(p.second.coverage)}.`),
        p.moments.length ? [el('h3', {}, 'The same calculation later'), table(['Before the first kickoff', 'Time', 'State', 'Lines kept', 'Chance'], p.moments.map(m => [m.name, clock(m.at), [m.state, m.why && m.state !== 'forecast' ? el('div', { cls: 'small' }, m.why.join('; ')) : null], m.kept == null ? '–' : `${m.kept} of 5`, pct(m.coverage)]), [4])] : null,
        p.missing.length ? el('p', { cls: 'small' }, `Missing: ${p.missing.join(', ')}.`) : null),
      p.research ? el('div', { cls: 'seg' }, p.research.map((m, i) => el('button', { on: () => { state.tab = 'matches'; state.leg = legs().findIndex(x => x.pair === p.track && x.n === i); draw(); document.getElementById('main').scrollTo({ top: 0 }); } }, `Research: ${m.name}`))) : null);
  }));
}
/* Every match with research of this day: V68's own two, then the named pairs'. */
function legs() {
  const d = data.day;
  return [...(d.research || []).map((m, i) => ({ m, n: i, pair: 'V68', name: `Match ${'AB'[i]}`, on: d.double.lines.map(l => l['ab'[i]]), at: d.research_at || d.cutoff, finds: ((d.helper || {}).finds || [])[i] })),
    ...(d.named || []).flatMap(p => (p.research || []).map((m, i) => ({ m, n: i, pair: p.track, name: p.title, on: p.lines.map(l => l['ab'[i]]), at: p.research_at || p.cutoff, finds: (p.finds || [])[i] })))];
}

/* What Claude found on the web. It never touches the pick above. */
const share = (a, b) => b ? `${a} of ${b}` : '–';
function claudeHelper(d) {
  const h = d.helper || {}, p = h.pick, r = data.system.helper.record, s = data.system.helper;
  const state = s.state === 'ready' ? null : el('p', { cls: 'small' }, `Claude's state: ${s.state || 'not asked yet'}${s.checked ? `, checked ${when(s.checked)}` : ''}.`);
  return section('Claude helper, unofficial', 'Claude looks on the web for line-ups, absences and prices that API-Football does not have yet. A test with weight zero: it changes neither V68\'s pick nor V65\'s.', state,
    h.damaged ? el('p', { cls: 'bad' }, 'The saved unofficial pick failed its check, so it is withheld.') : null,
    p && p.state === 'made' ? [el('h3', {}, 'Unofficial pick with web prices ', p.result ? tag(data.states[p.result] || p.result, good(p.result)) : tag('Unofficial')), el('p', {}, el('b', {}, p.matches.map(m => `${m.home_team} v ${m.away_team}`).join(' and '))), el('p', { class: 'nums' }, lines(p.lines)),
      el('p', { cls: 'small' }, `All five together ${pct(p.coverage)}. ${p.same_pair_as_V68 ? 'The same two matches as V68\'s own pick.' : `V68's own pick has ${pct(p.V68_coverage)}.`} Made ${when(p.made)}. ${p.matches.map(m => `${m.home_team}: prices from ${m.prices === 'the web' ? `${m.bookmakers.length} bookmakers on ${m.sites.join(', ')}` : 'API-Football'}`).join('. ')}.${p.scores && p.scores[0] ? ` Real scores ${p.scores.join(' and ')}.` : ''}`)] :
      el('p', {}, p ? `No unofficial pick for this day: ${p.why}.` : 'The unofficial pick is made after V68\'s lock, when Claude finds prices for a match that API-Football has none for.'),
    el('p', { cls: 'small' }, `Compared with API-Football so far: ${r.prices.compared} of the ${r.prices.needed} price lists needed before you can judge it${r.prices.apart ? `. Middle difference ${pct(r.prices.apart.middle)} of the chance, ${num(r.prices.shared_of_five, 1)} of the five likeliest scores the same` : ''}. Line-ups: ${r['line-ups'].of ? `${share(r['line-ups'].right, r['line-ups'].of)} players right` : 'none compared yet'}.`));
}
/* What is present, missing or old at every chosen match, V65's and the owner's own as well. */
const CHECKED = { present: 'good', conflict: 'bad' };
function dataCheck(d) {
  const cards = (d.helper || {}).checks || [], t = data.system.claude_today;
  return section('Data check of the chosen matches', 'What had been received for each match of V65\'s official pair, V68\'s pair and your own pairs. Claude checks V65\'s official pair, your own pairs and V68\'s pair before they lock. A lock waits for that check for half an hour at most. After it he looks only for what is missing. A fact counts only with a page it really opened, a line-up only with two sites. Weight zero.',
    (d.helper || {}).before_the_lock ? el('p', {}, el('b', {}, `${d.helper.before_the_lock.said}.`)) : null,
    cards.length ? cards.map(c => more('check' + c.fixture_id, c.match, `${c.found.length} of ${c.items.length} there`, el('p', { cls: 'small' }, `${c.for.join(', ')}. Checked ${when(c.at)}. Claude's cost for this match: $${num(c.cost, 2)}.`),
      table(['', 'State', 'What', 'Source'], c.items.map(x => [x.item, tag(x.state, CHECKED[x.state] || ''), x.item === 'kickoff time' && x.state !== 'conflict' && x.state !== 'missing' ? when(x.words) : x.words, x.source ? [x.source, el('div', { cls: 'small' }, x.at ? when(x.at) : '')] : '–'])),
      c.conflicts.length ? [el('h3', {}, 'Sources that disagree'), list(c.conflicts.map(k => `${k.about} "${k.one}" (${k.sites[0]}) against "${k.other}" (${k.sites[1]})`))] : null,
      c.favourite && c.favourite_could_fail ? el('p', {}, el('b', {}, `How ${c.favourite.team} could fail, Claude's opinion: `), c.favourite_could_fail) : null)) : el('p', {}, 'No chosen match of this day has been checked yet.'),
    el('p', { cls: 'small' }, `Claude today (UTC): $${num(t.total, 2)} of $${num(t.limit, 2)}.`), moreMoney(t.question));
}
/* More than the daily limit needs the owner's own answer on GitHub (``v68_budget``). */
function moreMoney(q) {
  if (!q) return null;
  const at = /^https:\/\/github\.com\//.test(q.address || '') ? el('a', { href: q.address, target: '_blank', rel: 'noopener' }, 'Answer on GitHub') : null;
  return q.state === 'asked' ? el('p', {}, el('b', {}, `Claude has questions waiting and today's money is used. Allow up to $${num(q.suggested, 2)}? `), at) :
    q.state === 'allowed' ? el('p', { cls: 'small' }, 'You allowed more for today. Tomorrow the usual limit counts again.') :
    q.state === 'refused' ? el('p', { cls: 'small' }, 'You said no to more for today.') : null;
}
function claudeFinds(f) {
  if (!f) return null;
  const n = f.news, l = f.lineups, real = f.real, p = f.prices;
  return section('What Claude found, unofficial', 'From web pages Claude opened. The line-up of a team counts only when two different sites show it. API-Football stays the source of the forecast.',
    n ? [el('h3', {}, 'Who may miss the match'), list(n.absent.map(a => `${a.name} (${a.side === 'home' ? f.teams[0] : f.teams[1]}): ${a.sure ? 'out' : 'doubtful'}, ${a.why}. Named by ${a.sites.join(', ')}`), `Nobody was found on ${n.opened} opened pages. That does not mean that everybody is fit.`), el('p', { cls: 'small' }, `Looked up ${when(n.received)}.`)] : el('p', { cls: 'small' }, 'Absences have not been looked up for this match yet.'),
    l ? [el('h3', {}, 'Line-ups ', tag(l.state, l.state === 'confirmed by two sites' ? 'good' : '')), l.home || l.away ? el('div', { cls: 'cols' }, [l.home, l.away].map((names, i) => names ? el('div', {}, el('h3', {}, f.teams[i]), list(names)) : null)) : null, el('p', { cls: 'small' }, `Looked up ${when(l.received)}${l.sites.length ? ` on ${l.sites.join(', ')}` : ''}.`)] : el('p', { cls: 'small' }, 'Line-ups are looked up from about 50 minutes before the kickoff.'),
    real ? el('p', {}, `Beside the real line-ups: ${real.right} of ${real.of} players right${real.said_absent_but_started.length ? `. Said to be out but started: ${real.said_absent_but_started.join(', ')}` : ''}.`) : null,
    p && p.state === 'compared' ? el('p', {}, `Its web prices differ from API-Football's by ${pct(p.apart)} of the chance. ${p.shared_of_five} of the five likeliest scores are the same: ${p.five_likeliest.web.join(', ')} on the web, ${p.five_likeliest['API-Football'].join(', ')} at API-Football.`) : null);
}

function risks(d) {
  const x = d.double, f = x.fifth, a = x.alternative;
  return section('Risk analysis', 'An uncovered result rules out all five lines. A score needed on four lines leaves one other chance.',
    el('div', { cls: 'cols' }, ['A', 'B'].map(letter => el('div', {}, el('h3', {}, `Match ${letter}`), x.weaknesses.filter(w => w.match === letter).map(w => el('div', { cls: 'risk' }, el('span', {}, w.text.split(': ').slice(1).join(': ')), el('span', { cls: 'nums' }, pct(w.ends_all, 0)), meter(w.ends_all)))))),
    el('p', { cls: 'small' }, `${STEPS[(x.rule || {}).step] || 'Line five may move when all five need one result.'} ${f ? `${(f.swaps || [{ out: f.original, in: f.replacement }]).map(s => `${s.in.line.join(' and ')} stands instead of ${s.out.line.join(' and ')}`).join(', and ')}. That costs ${pct(f.coverage_before - f.coverage_after, 2)} of chance.` : 'These are the five likeliest pairs.'}`),
    (x.beside || []).length ? [el('h3', {}, 'Other fives on this pair'), table(['Rule', 'Five lines', 'Together'], x.beside.map(k => [[el('b', {}, k.name), ' ', k.rule], k.different ? lines(k.lines) : 'the same five', pct(k.coverage, 2)]), [2]), el('p', { cls: 'small' }, 'Shown for comparison and counted apart. They are not the pick.')]
      : a.different ? [el('h3', {}, 'Alternative five'), el('p', {}, lines(a.lines)), el('p', { cls: 'small' }, `${pct(a.coverage)} together. ${a.rule}. It is shown for comparison and counted apart, and it is not the pick.`)] : null);
}
const STEPS = {
  'both teams': 'Both teams are covered: in neither match do all five lines need one result, and no team stands on zero goals in all five.',
  'result only': 'In neither match do all five lines need one result. A line with a goal for every team would have cost too much here.',
  'rule B': 'Covering both teams would have cost too much here, so the older rule for line five was used.' };

function timeline(d) {
  const rows = d.timeline || [];
  return section('Prediction timeline', d.locked ? 'What changed before the lock, and the same calculation repeated later. Later moments never change the locked five.' : 'Every change of the provisional pair or its lines.',
    d.moments && d.moments.length ? table(['Moment', 'Time', 'State', 'Lines kept', 'Chance', 'Result'], d.moments.map(m => [m.name, clock(m.at), [m.state, m.why && m.state !== 'forecast' ? el('div', { cls: 'small' }, m.why.join('; ')) : null], m.kept == null ? '–' : `${m.kept} of 5`, pct(m.coverage), m.result || '–']), [4]) : null,
    rows.length ? table(['Time', 'Change', 'Pair', 'Chance'], rows.map(c => [when(c.at), c.what, [c.matches.join(' and '), el('div', { cls: 'small' }, lines(c.lines))], pct(c.coverage)]), [3]) : el('p', { cls: 'small' }, 'No provisional pair has been written down for this day.'));
}

function review(d) {
  const r = d.review;
  if (!r) return null;
  return section('After the match', null,
    el('p', {}, el('b', {}, `${r.scores.join(' and ')}: ${r.kind}`), `. The real pair stood ${r.rank}${['th', 'st', 'nd', 'rd'][r.rank % 100 > 10 && r.rank % 100 < 14 ? 0 : r.rank % 10] || 'th'} of 10,000.`),
    table(['', 'Match A', 'Match B'], [['Real score', ...r.matches.map(m => m.score)], ['Its chance before', ...r.matches.map(m => pct(m.chance))], ['Its rank', ...r.matches.map(m => m.rank)], ['On a line', r.covered.A ? 'yes' : 'no', r.covered.B ? 'yes' : 'no']]),
    el('p', {}, `With their own five on this pair: ${Object.entries(r.each_model_would_have_won).map(([k, v]) => `${k} ${v ? 'would have won' : 'would have lost'}`).join(', ')}. The alternative five ${r.alternative_five_won ? 'would have won' : 'would have lost'}.`),
    r.fifth_line_change ? el('p', {}, `The changed lines ${r.fifth_line_change}.`) : null, list([...r.what_broke_the_lines, ...r.notes, ...r.explanation], 'Nothing to add.'), el('p', { cls: 'small' }, r.says + '.'));
}

function pageDouble() {
  const d = data.day, x = d.double;
  return [
    el('div', { cls: 'days', role: 'group', 'aria-label': 'Match days in Sydney' }, data.days.map(r => el('button', { 'aria-pressed': String(r.day === d.day), on: () => ask(r.day) }, el('b', {}, r.today ? 'Today' : onDay(r.day, { weekday: 'short', day: 'numeric', month: 'short' })), el('small', {}, data.states[r.state])))),
    board(d), namedPairs(d), x ? consensus(d) : null, review(d),
    x ? section('Why this pick?', 'From V68\'s saved records. A gap is said as a gap.', more('why', 'Read the whole explanation', null, el('dl', { cls: 'why' }, d.why_this.map(r => [el('dt', {}, r.q), el('dd', {}, Array.isArray(r.a) ? list(r.a) : r.a)])))) : null,
    x ? risks(d) : null, officialPick(d), dataCheck(d), claudeHelper(d),
    x && d.alternatives.length ? section('Alternative pairs', 'The next best pairs of the day. They were eligible and not chosen.', table(['Pair', 'Kickoffs', 'Five lines'], d.alternatives.map(a => [[a.matches.join(' and '), el('div', { cls: 'small' }, a.leagues.join(', '))], a.kickoffs.map(clock).join(', '), pct(a.coverage, 2)]), [2]),
      d.rules && more('rules', 'What other ways of choosing would have taken', null, table(['Rule', 'Pair', 'Five lines'], Object.entries(d.rules).map(([k, r]) => [k, r.matches.join(' and '), pct(r.coverage, 2)]), [2]))) : null,
    x ? section('Alternative exact scores', 'Score pairs that stood close to the five and why each is no line.', d.left_out.length ? table(['Rank', 'Pair of scores', 'Chance', 'Why not'], d.left_out.map(l => [l.rank, l.line.join(' and '), pct(l.chance, 2), l.why])) : el('p', { cls: 'small' }, 'Written down at the lock.')) : null,
    (d.candidates.length || d.refused) ? section('Matches compared', `${whole(d.seen && d.seen.worked_out)} matches could be worked out. The ones with the most certain scores come first.`, d.candidates.length ? more('cand', `Show ${d.candidates.length} matches`, null, table(['Match', 'Kickoff', 'Likeliest', 'Its five scores', 'Bookmakers', 'Prices'], d.candidates.map(c => [[`${c.home_team} v ${c.away_team}`, el('div', { cls: 'small' }, c.league)], clock(c.kickoff_utc), c.likeliest[0], pct(c.five_scores), c.bookmakers, mins(c.price_age_minutes)]), [3, 4, 5])) : null,
      d.refused && more('refused', 'Why other matches were left out', null, table(['Reason', 'Matches'], Object.entries(d.refused), [1]))) : null,
    timeline(d),
    section('Tomorrow and the next seven days', 'Prices usually arrive in the last day before a kickoff. Until then a day is only being researched.', table(['Day', 'State', 'Pair', 'Five lines'], data.ahead.map(a => [el('button', { on: () => { ask(a.day); document.getElementById('main').scrollTo({ top: 0 }); } }, el('u', {}, onDay(a.day, { weekday: 'short', day: 'numeric', month: 'short' }))), a.label, a.matches ? a.matches.join(' and ') : a.open == null ? 'not looked at yet' : `${a.open} open matches, ${a.worked} worked out`, pct(a.coverage)]), [3])),
  ];
}

/* ---------- Matches ---------- */
function heat(m, scores) {
  const on = new Set(scores), top = Math.max(...m.grid.flat());
  const cells = [el('span', { cls: 'ax' }, '')].concat([0, 1, 2, 3, 4, 5].map(a => el('span', { cls: 'ax' }, a)));
  m.grid.forEach((row, h) => { cells.push(el('span', { cls: 'ax' }, h)); row.forEach((p, a) => cells.push(el('span', { cls: on.has(`${h}-${a}`) ? 'on' : '', fill: `rgba(22,160,90,${(.06 + .82 * p / top).toFixed(3)})`, title: `${h}-${a}: ${pct(p, 2)}` }, p >= .005 ? (100 * p).toFixed(p < .0995 ? 1 : 0) : ''))); });
  return el('div', { cls: 'scroll' }, el('div', { cls: 'heat', role: 'img', 'aria-label': 'Chance of every score up to 5-5 in percent' }, cells));
}
const wdl = x => x && x.matches ? `${x.won}-${x.drawn}-${x.lost}` : '–';
const goals = x => x && x.matches ? `${num(x.scored, 1)} : ${num(x.conceded, 1)}` : '–';

function squad(s, name) {
  return el('div', {}, el('h3', {}, name), el('p', { cls: 'small' }, `Line-up ${s.lineup || 'not known'}${s.formation || s.usual ? `, formation ${s.formation || s.usual}` : ''}`),
    s.players.length ? table(['Player', 'Starts', 'Minutes', 'Goals', 'Assists'], s.players.map(p => [p.absence ? [p.name || p.id, ' ', tag(p.absence, 'bad')] : p.name || p.id, pct(p.start_chance, 0), whole(p.minutes), p.goals ?? '–', p.assists ?? '–']), [1, 2, 3, 4]) : el('p', { cls: 'small' }, 'No player statistics are stored for this team.'));
}

function bookmakers(d) {
  const p = d.prices || {}, v = d.movement || {};
  return section('Bookmaker intelligence', 'Exact-score and goal prices. V65 and V67 read them, V66 does not.',
    p.why ? el('p', {}, p.why) : el('p', {}, `${Array.isArray(p.bookmakers) ? p.bookmakers.length : p.bookmakers} separate price lists. Without any one of them the forecast would move by at most ${pct(p.largest_move_without_one)}.`),
    p.distance_from_middle ? table(['Bookmaker', 'Distance from the middle', 'Highest price'], Object.entries(p.distance_from_middle).map(([k, x]) => [k, pct(x), p.capped && p.capped[k] ? `${p.capped[k].price} on ${p.capped[k].scores} scores: a limit, not an opinion` : 'no artificial limit seen']), [1]) : null,
    p.outliers && p.outliers.length ? el('p', { cls: 'small' }, `Far from the others: ${p.outliers.join(', ')}.`) : null,
    v.goal_rates_moved ? el('p', {}, `The goals these prices imply moved by ${v.goal_rates_moved.map(x => (x > 0 ? '+' : '') + num(x)).join(' and ')} over the stored history.${v.abnormal ? ' That is unusually much.' : ''}`) : el('p', { cls: 'small' }, 'No price movement can be said: too few stored moments.'),
    v.moments ? table(['Before kickoff', 'Goals implied', 'Note'], v.moments.map(m => [m.moment, m.rates ? m.rates.map(r => num(r)).join(' : ') : '–', m.why || '']), []) : null);
}

function aiResearch(m) {
  return section('AI research centre', 'Outside AI models that were really asked. They saw no forecast, and their answers have no weight.',
    m.ai.length ? m.ai.map(a => more(`ai-${m.fixture.fixture_id}-${a.service}`, a.service, when(a.received), el('p', {}, `Likely scores: ${a.answer.likely_scores.join(', ')}. ${a.answer.how_the_favourite_could_fail}`),
      a.answer.news.length ? [el('h3', {}, 'What it found on the web'), el('ul', {}, a.answer.news.map(n => el('li', {}, n.fact, ' ', /^https?:\/\//.test(n.source) ? el('a', { href: n.source, target: '_blank', rel: 'noopener noreferrer' }, new URL(n.source).hostname) : null)))] : null,
      el('h3', {}, 'For and against'), list([...a.answer.reasons_for, ...a.answer.reasons_against]), el('p', { cls: 'small' }, `${a.model}. ${a.searched_the_web ? `Searched the web. ${a.sources_dropped} addresses it named were not in its results and were dropped.` : 'No web search.'}`))) : el('p', {}, 'No outside AI answer is stored for this match. The System page says why for each service.'));
}

function pageMatches() {
  const r = legs();
  if (!r.length) return section('Match research', null, el('p', {}, 'V68 has no pair for this day yet, so there are no two matches to look at. Choose another day on Double 5.'));
  if (!r[state.leg]) state.leg = 0;
  const leg = r[state.leg], m = leg.m, d = m.dossier, v = m.view, f = m.fixture;
  const both = (label, get) => [label, ...d.teams.map(get)];
  return [el('div', { cls: 'seg', role: 'group', 'aria-label': 'Match' }, r.map((x, i) => el('button', { 'aria-pressed': String(i === state.leg), on: () => { state.leg = i; draw(); } }, el('small', {}, x.name), ' ', x.m.name))),
    section(`${leg.name} research`, `${f.league}, ${when(f.kickoff_utc)} Sydney. Evidence received by ${when(leg.at)}.`,
      d && d.findings.length ? list(d.findings) : el('p', { cls: 'small' }, d ? 'Nothing unusual stands out.' : 'The research file of this match is being written. It appears a few minutes after the pair is chosen.'),
      el('div', { cls: 'cols' }, el('div', {}, el('h3', {}, 'Chance of every score, in percent'), el('p', { cls: 'small' }, `${f.home_team} down, ${f.away_team} across. Outlined scores stand on a line.`), heat(m, leg.on)),
        el('div', {}, el('h3', {}, 'What V68 expects'), table(['', ''], [[`${f.home_team} win`, pct(v.result.home)], ['Draw', pct(v.result.draw)], [`${f.away_team} win`, pct(v.result.away)], ['Goals', `${num(v.goals[0])} : ${num(v.goals[1])}`], ['Both teams score', pct(v.both)], ['Over 2.5 goals', pct(v.over['2.5'])], [`${f.home_team} without conceding`, pct(v.home_clean)], [`${f.away_team} without conceding`, pct(v.away_clean)]], [1])))),
    d ? section('Team comparison', 'Verified results known at that moment. Won-drawn-lost, and goals a match.', table(['', ...d.teams.map(t => t.team)], [...['5', '10', '20', '50'].flatMap(n => [both(`Last ${n}`, t => t.windows[n] ? [wdl(t.windows[n]), el('div', { cls: 'small' }, goals(t.windows[n]))] : '–')]),
      both('At home', t => `${wdl(t.home)}, ${goals(t.home)}`), both('Away', t => `${wdl(t.away)}, ${goals(t.away)}`), both('This season', t => `${wdl(t.season)}, ${goals(t.season)}`), both('Clean sheets in 20', t => t.windows['20'] ? t.windows['20'].clean_sheets : '–'), both('Without a goal in 20', t => t.windows['20'] ? t.windows['20'].without_a_goal : '–'),
      both('Attack (1 is average)', t => num(t.attack)), both('Goals allowed (1 is average, lower is better)', t => num(t.defence)), both('Against stronger sides', t => t.stronger ? wdl(t.stronger) + ` of ${t.stronger.matches}` : '–'), both('Against weaker sides', t => t.weaker ? wdl(t.weaker) + ` of ${t.weaker.matches}` : '–'),
      both('Behind at half-time, not lost', t => t.comeback && t.comeback.matches ? `${t.comeback.not_lost} of ${t.comeback.matches}` : '–'), both('Ahead at half-time, won', t => t.ahead && t.ahead.matches ? `${t.ahead.won} of ${t.ahead.matches}` : '–'), both('Days of rest', t => num(t.rest, 1)), both('Matches in 7, 14, 28 days', t => t.busy.join(', ')), both('League place', t => t.table ? `${t.table.position} of ${t.table.teams}` : '–'),
      both('Usual scores', t => t.usual.map(u => `${u[0]} (${u[1]})`).join(', ')), both('Measured shots and xG', t => t.measured.with_a_measurement ? `${t.measured.with_a_measurement} matches${t.measured.xg ? `, xG ${num(t.measured.xg.mean)}` : ''}${t.measured.shots_on_target ? `, on target ${num(t.measured.shots_on_target.mean, 1)}` : ''}` : 'none stored')]),
      el('h3', {}, 'Meetings'), d.meetings.known ? table(['Day', 'Score', 'Ground'], d.meetings.latest.slice(0, 6).map(x => [x.day, x.score, x.at_this_ground ? 'here' : 'away'])) : el('p', { cls: 'small' }, 'No earlier meeting is known.'), el('p', { cls: 'small' }, d.meetings.note + '.')) : null,
    d ? section('Player analysis', 'Only numbers the provider really delivered.', el('div', { cls: 'cols' }, squad(d.home, f.home_team), squad(d.away, f.away_team))) : null,
    d ? section('Injuries and line-ups', `Absence list: ${(d.absences || {}).state || 'not known'}. An empty list does not mean that everybody is fit.`, el('div', { cls: 'cols' }, [['home', f.home_team], ['away', f.away_team]].map(([k, name]) => el('div', {}, el('h3', {}, name), list(d[k].absent.map(a => `${a.name}: ${a.state || 'listed'}${a.reason ? ', ' + a.reason : ''}`), 'Nobody is listed.'))))) : null,
    claudeFinds(leg.finds),
    d ? bookmakers(d) : null,
    d && d.courses.draws ? section('Match simulation', `${whole(d.courses.draws)} drawn courses of this match, at most ${pct(d.courses.largest_gap_to_exact, 2)} away from the exact calculation. Research only.`, table(['If', f.home_team, 'Draw', f.away_team], [['from the start', pct(d.courses.result.home), pct(d.courses.result.draw), pct(d.courses.result.away)], ...Object.entries(d.courses.what_if).map(([k, w]) => [k, pct(w.home), pct(w.draw), pct(w.away)])], [1, 2, 3]),
      el('p', { cls: 'small' }, `No goal by half-time ${pct(d.courses.no_goal_by_half_time)}. Four goals or more ${pct(d.courses.four_goals_or_more)}. The side that scores first wins ${pct(d.courses.scorer_of_first_goal_wins)}.`)) : null,
    aiResearch(m),
    d ? section('What is not known', 'The project\'s sources do not deliver these, so no number stands in for them.', el('ul', {}, Object.entries(d.not_collected).map(([k, w]) => el('li', {}, `${k}: ${w}`)))) : null];
}

/* ---------- Models ---------- */
function pageModels() {
  const r = data.day.research, w = data.system.weights, x = data.day;
  return [
    section('V63 to V68 model comparison', 'The same match at the same moment. V63 and V64 are parts of V65 and have no vote of their own.',
      r ? r.map(m => [el('h3', {}, m.name), table(['Model', 'Home', 'Draw', 'Away', 'Goals', 'Likeliest scores'], m.models.map(k => ({ own: k.name === 'V68', cells: k.why ? [k.name, '–', '–', '–', '–', k.why] : [k.name, pct(k.result.home, 0), pct(k.result.draw, 0), pct(k.result.away, 0), `${num(k.goals[0], 1)} : ${num(k.goals[1], 1)}`, k.top.map(t => `${t[0]} ${pct(t[1], 0)}`).join(', ')] })), [1, 2, 3]),
        el('p', { cls: 'small' }, `Share of the chance that lies on other scores: ${Object.entries(m.apart).map(([k, p]) => `${k} ${pct(p, 0)}`).join(', ')}.`)]) : el('p', {}, 'This day has no pair yet.')),
    section('Model experiment centre', 'Everything here is counted for research. Only a reviewed release changes what V68 uses.',
      el('h3', {}, 'Shares in use'), table(['Engine', 'Share', 'When the days are drawn again'], ENGINES.map(k => [k, pct(w.weights[k]), (w.range_when_days_are_drawn_again || {})[k] ? w.range_when_days_are_drawn_again[k].map(p => pct(p, 0)).join(' to ') : '–']), [1]), el('p', { cls: 'small' }, w.why),
      data.system.candidate ? el('p', {}, `A new candidate for the shares waits for a person's review: ${Object.entries(data.system.candidate.weights).map(([k, p]) => `${k} ${pct(p)}`).join(', ')}. It is not applied.`) : el('p', { cls: 'small' }, 'No new candidate yet: 400 finished common matches are needed first.'),
      x.ways && x.ways.length ? [el('h3', {}, 'Other ways to write the five lines'), table(['Way', 'Five lines', 'Together'], x.ways.map(k => [[el('b', {}, k.name), ' ', k.about], lines(k.lines), pct(k.coverage, 2)]), [2])] : null,
      strategyRecord(),
      r && r[0].dossier ? [el('h3', {}, 'Score distributions from the same goals'), r.map(m => m.dossier && table([m.name, 'Likeliest scores', 'Differs from V68 by'], Object.entries(m.dossier.families).map(([k, q]) => [k, q.top.map(t => `${t[0]} ${pct(t[1], 0)}`).join(', '), pct(q.apart)]), [2]))] : null)];
}
function strategyRecord() {
  const rows = Object.entries((data.record.board || {}).strategies || {}).filter(([, v]) => v.pairs);     // gained and lost: against the issued five
  return rows.length ? [el('h3', {}, 'How those ways have done on finished doubles'), table(['Way', 'Doubles', 'Hits', 'Gained', 'Lost'], rows.map(([k, v]) => [k, v.pairs, v.hits, v.gained, v.lost]), [1, 2, 3, 4])] : null;
}

/* ---------- Record ---------- */
function csv() {
  const cell = v => { let s = String(v ?? ''); if (/^[=+\-@\t\r]/.test(s) && !/^\d/.test(s)) s = "'" + s; return `"${s.replace(/"/g, '""')}"`; };
  const rows = [['Sydney day', 'Match A', 'Match B', 'Line 1', 'Line 2', 'Line 3', 'Line 4', 'Line 5', 'Chance of five', 'Agreement', 'State', 'Score A', 'Score B', 'Winning line', 'Locked UTC', 'Seal'],
    ...data.record.history.map(h => [h.day, ...h.matches, ...h.lines.map(l => l.join(' & ')), h.coverage, h.level, h.state, ...(h.scores || ['', '']), h.line, h.issued, h.seal])];
  const link = el('a', { href: URL.createObjectURL(new Blob([rows.map(r => r.map(cell).join(',')).join('\r\n')], { type: 'text/csv' })), download: 'v68-testing-record.csv' });
  document.body.append(link); link.click(); link.remove();
}
const OTHERS = { B: 'Rule B, the earlier rule', H: 'Rule H, all five chosen together', '6 to 10': 'Second five, ranks 6 to 10' };
const span = g => g && g.mean != null ? `${g.mean > 0 ? '+' : ''}${num(g.mean, 4)}${g.low != null ? ` (${num(g.low, 4)} to ${num(g.high, 4)})` : ''}` : '–';

function helperRecord() {
  const r = data.system.helper.record, l = r['line-ups'], p = r.pick;
  return [el('h3', {}, 'Claude helper, unofficial'), el('p', { cls: 'small' }, 'Counted apart. Nothing of it is part of V68\'s record.'), table(['', 'So far'], [['Chosen matches finished, favourite failed', r.score.matches ? `${r.score.favourite_failed} of ${r.score.matches}, ${num(r.score.failures_expected, 1)} expected` : '–'], ['Goalkeepers named right', share(r.goalkeepers.right, r.goalkeepers.said)], ['Price lists compared with API-Football', `${r.prices.compared} of ${r.prices.needed}`], ['Middle difference of the chance', r.prices.apart ? pct(r.prices.apart.middle) : '–'], ['Same likeliest score', share(r.prices.same_likeliest, r.prices.compared)], ['Web prices refused: far from the teams\' results', r.prices.refused],
    ...Object.entries(l.by_state).map(([k, v]) => [`Line-ups ${k}: players right`, share(v.right, v.of)]), ['Said to be out but started', l.matches ? l.said_absent_but_started : '–'], ['Unofficial picks made', p.made], ['Finished', p.finished], ['Won', p.finished ? `${p.won} (${num(p.expected, 1)} expected)` : '–']], [1])];
}

function namedRecord(t) {
  const rows = t ? [['V65\'s official pair', t.official], ['Your own pairs', t.own]].filter(([, x]) => x && (x.sealed || x.without_a_five)) : [];
  return rows.length ? [el('h3', {}, 'V68 on the official pair and your pairs'), table(['Pairs', 'Locked', 'Finished', 'V68 won', 'Expected', 'V65 won on the same', 'V68 won when V65 lost', 'V68 lost when V65 won'], rows.map(([k, x]) => [k, x.sealed, x.settled, x.won, num(x.expected, 1), x.against_V65.both_finished ? `${x.against_V65.V65} of ${x.against_V65.both_finished}` : '–', x.against_V65.gained, x.against_V65.lost]), [1, 2, 3, 4, 5, 6, 7]),
    el('p', { cls: 'small' }, 'Counted apart from V68\'s own pick. A few pairs prove nothing about either engine.')] : null;
}

function pageRecord() {
  const b = data.record.board || {}, m = b.main || {}, p = b.promotion || { checks: {} }, t = b.matches || {}, r = data.record.replay, v = (b.against_V65 || {}).daily_double || {};
  const finished = data.record.history.filter(h => h.state !== 'pending');
  return [
    section('Accuracy', 'Only forecasts that were sealed before their first kickoff. Replays are counted apart, below.',
      el('div', { cls: 'verdict' }, el('div', {}, el('small', {}, 'Doubles won'), el('span', { cls: 'big' }, m.settled ? `${m.won} of ${m.settled}` : 'none finished'), el('small', {}, m.settled ? `${num(m.expected, 1)} expected from the stated chances` : 'the first result comes after the first locked day')),
        el('div', {}, el('small', {}, 'Same days, V65 official'), el('span', { cls: 'big' }, v.days ? `${v.V65} of ${v.days}` : '–'), el('small', {}, v.days ? `V68 won ${v.V68} of these ${v.days}` : 'no common finished day yet')),
        el('div', {}, el('small', {}, 'Matches compared'), el('span', { cls: 'big' }, whole(t.matches || 0)), el('small', {}, b.matches_waiting ? `${b.matches_waiting} wait for a result` : ''))),
      m.calibration ? [el('h3', {}, 'Said and happened'), table(['Stated chance', 'Doubles', 'Said', 'Won'], m.calibration.map(c => [`${pct(c.low, 0)} to ${pct(c.high, 0)}`, c.n, pct(c.stated), `${c.hits} (${pct(c.actual)})`]), [1, 2, 3])] : null,
      t.arms ? [el('h3', {}, 'Every match all engines had forecast'), table(['Model', 'Log loss', 'In its five', 'Exact', 'V68 is better by'], ordered(t.arms, KNOWN).map(([k, a]) => ({ own: k === 'V68', cells: [k, num(a.log_loss, 4), a.in_five, a.exact, k === 'V68' ? '–' : span(a.gain_of_V68)] })), [1, 2, 3])] : null,
      b.tracks ? [el('h3', {}, 'Lock moments, counted apart'), table(['Moment', 'Finished', 'Won', 'Expected', 'Not made'], ordered(b.tracks, MOMENTS).map(([k, a]) => [k === 'midnight' ? 'Midnight, the main one' : k, a.settled, a.won, num(a.expected, 1), ['missed', 'unavailable', 'no forecast'].reduce((n, s) => n + (a.states[s] || 0), 0)]), [1, 2, 3, 4])] : null,
      Object.keys(b.beside || {}).length ? [el('h3', {}, 'Other fives on the same pairs'), table(['Rule', 'Finished', 'Won', 'Expected', 'Won when V68 lost', 'Lost when V68 won'], ordered(b.beside, ['B', 'H', '6 to 10']).map(([k, a]) => [OTHERS[k] || k, a.pairs, a.hits, num(a.expected, 1), a.gained, a.lost]), [1, 2, 3, 4, 5])] : null,
      b.named_pair && (b.named_pair.days || b.named_pair.waiting) ? [el('h3', {}, "V65's named pair against its best pair of all matches at midnight"), table(['Pair', 'Finished days', 'Won', 'Expected'], [['The pair V65 named early (official)', b.named_pair.days, b.named_pair.named.hits, num(b.named_pair.named.expected, 1)], ['Best pair of all matches at midnight', b.named_pair.days, b.named_pair.all_matches.hits, num(b.named_pair.all_matches.expected, 1)]], [1, 2, 3]),
        el('p', { cls: 'small' }, `Both chosen by V65's own ranking. The same pair on ${b.named_pair.same_pair} of these days. ${b.named_pair.waiting} waiting for results. This is a comparison and changes no pick.`)] : null,
      namedRecord(b.named_by_others),
      b.levels ? [el('h3', {}, 'Agreement levels'), table(['Level', 'Forecasts', 'Finished', 'Won', 'Expected'], ordered(b.levels, LEVELS).map(([k, a]) => [k[0].toUpperCase() + k.slice(1), a.forecasts, a.settled, a.won, num(a.expected, 1)]), [1, 2, 3, 4])] : null,
      helperRecord(),
      Object.keys(data.record.outside_ai).length ? [el('h3', {}, 'Outside AI models'), table(['Service', 'Matches', 'Score in its five', 'V68 on the same'], Object.entries(data.record.outside_ai).map(([k, a]) => [k, a.matches, a.in_its_five, a.in_V68s_five]), [1, 2, 3])] : null),
    section('Can V68 replace V65?', 'Fixed before the first result. A program never decides it: the owner does.',
      table(['Needed', 'Now', 'Goal', ''], Object.entries(p.checks).map(([k, c]) => [k, whole(c.now), whole(c.needed), c.met ? tag('reached', 'good') : tag('not yet')]), [1, 2]), el('p', {}, el('b', {}, p.recommendation === 'ready for the owner\'s review' ? 'The numbers are ready for the owner\'s review.' : 'V65 stays the official pick.')), data.record.protocol && el('p', { cls: 'small' }, data.record.protocol.how_much_can_be_seen + '.')),
    section('Finished matches', null, finished.length ? table(['Day', 'Doubles', 'Scores', 'Result'], finished.map(h => [onDay(h.day, { day: 'numeric', month: 'short' }), h.matches.join(' and '), h.scores && h.scores[0] ? h.scores.join(' and ') : '–', tag(data.states[h.state] || h.state, good(h.state))])) : el('p', {}, 'No V68 double has finished yet.')),
    section('Historical results', 'Every V68 forecast with its seal.', data.record.history.length ? [el('button', { cls: 'act quiet', on: csv }, 'Download as CSV'), data.record.history.map(h => more('h' + h.day, `${onDay(h.day, { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' })}: ${h.matches.join(' and ')}`, data.states[h.state] || h.state, el('p', {}, lines(h.lines)), el('p', { cls: 'small' }, `${pct(h.coverage)} together. ${h.level}. Locked ${when(h.issued)}. Seal ${h.seal}.`)))] : el('p', {}, `The first forecast is for ${onDay(data.first_day, { day: 'numeric', month: 'long', year: 'numeric' })}.`),
      data.record.skipped.length ? list(data.record.skipped.map(s => `${s.day}: no qualified pick. ${(s.why || []).join('. ')}`)) : null),
    section('Backtesting', 'A replay of finished matches with only what was known before each. It is no live result and is never added to one.',
      r ? [el('p', {}, `${whole(r.matches)} matches from ${r.from} to ${r.to}.`), table(['Model', 'Log loss', 'In its five', 'Better than V65 by'], ordered(r.engines, KNOWN).map(([k, a]) => ({ own: k === 'V68', cells: [k, num(a.log_loss, 4), pct(a.in_five), k === 'V65' ? '–' : span(a.gain_on_v65)] })), [1, 2]),
        table(['Best pair of each day', 'Won', 'Expected'], ordered(r.doubles, KNOWN).map(([k, a]) => [k, `${a.hits} of ${a.doubles}`, num(a.expected, 1)]), [1, 2])] : el('p', {}, 'No replay is stored.'))];
}

/* ---------- System ---------- */
function pageSystem() {
  const s = data.system, alive = s.agents.filter(a => ['running', 'successful'].includes(a.state)).length, a = s.api.account || {}, db = s.database;
  return [
    section('AI agent live status', `${alive} of ${s.agents.length} workers reported recently. A worker can be waiting for a pair or a result. Only three workers ask external AI services. Check their answers below.`,
      s.agents.map(w => more('w' + w.id, `${w.n}. ${w.name}`, tag(w.state, good(w.state)), el('p', {}, w.summary || 'No report yet.'), w.error ? el('p', { cls: 'bad' }, `${w.error}. Tried again ${when(w.next_run)}.`) : null, w.problems.length ? el('div', { cls: 'bad' }, list(w.problems)) : null,
        el('dl', {}, [['Kind', w.kind], ['Does', w.duty], ['Can change', w.influence], ['Version', w.version], ['Last success', when(w.last_success)], ['Next run', when(w.next_run)], ['Matches', whole(w.matches)], ['Took', w.seconds == null ? '–' : `${w.seconds} s`], ['Requests', whole(w.requests)], ['Cost', w.dollars == null ? '–' : `$${num(w.dollars)}`], ['Sources', w.sources.join('; ') || '–']].map(([k, v]) => [el('dt', {}, k), el('dd', {}, v || '–')])),
        w.findings.length ? [el('h3', {}, 'Findings'), list(w.findings)] : null, w.missing.length ? [el('h3', {}, 'Missing'), list(w.missing)] : null, w.advice.length ? [el('h3', {}, 'Recommends'), list(w.advice)] : null))),
    section('API health', 'Requests of the football provider and the outside AI services.',
      table(['', ''], [['Football provider, whole account today', a.limit_day ? `${whole(a.used_today)} of ${whole(a.limit_day)}` : 'not asked in the last pass'], ['V68\'s own requests today', `${s.api.own_used} of ${s.api.own_limit}`], ['Newest list of matches', when(s.api.newest_fixture_list)], ['Request limits or skips', s.api.why_not || 'none reported'], ['Faults in the last pass', s.api.faults.length ? s.api.faults.join('; ') : 'none']]),
      table(['AI service', 'State', 'Last real answer', 'Model'], s.ai.map(k => [k.name, [tag(k.state || '–', good(k.state)), k.missing ? el('div', { cls: 'small' }, k.missing.join(', ')) : null], k.last_answer ? when(k.last_answer) : 'none', k.model || '–'])), el('p', { cls: 'small' }, `Claude today (UTC): $${num(s.claude_today.total, 2)} of $${num(s.claude_today.limit, 2)} for everything, V65 $${num(s.claude_today.V65, 2)}, V68 $${num(s.claude_today.V68, 2)}. The other services get at most ${s.ai_questions} questions a day. The helper's key: ${s.helper.state || 'not checked yet'}.`)),
    section('Database health', 'GitHub holds the original records. A private PostgreSQL database copies them by itself.',
      db ? table(['', ''], [['State', tag(db.state, db.state === 'healthy' ? 'good' : 'bad')], ['Checked', when(db.checked)], ['Last copy', when(db.last_copy)], ['V68 records copied', whole(db.records)], ['Forecasts copied', whole(db.forecasts)], ['Missing', whole(db.missing)], ['Damaged at the last full check', whole(db.damaged)], ['Size', db.size || '–'], ...(db.why ? [['Note', db.why]] : [])]) : el('p', {}, 'The copy has not been checked from here yet.'),
      el('h3', {}, 'Original records'), table(['Kind', 'Files'], Object.entries(s.records), [1]), el('p', { cls: 'small' }, `${s.integrity.summary || 'Not checked yet'}. ${s.auditor.summary || ''}`)),
    section('System monitoring', null, table(['', ''], [['Mode', s.mode === 'shadow' ? 'testing beside V65' : 'switched off'], ['Version', s.version], ['Code on this page', s.code], ['Code of the last pass', s.ran || '–'], ['Released commit', (s.revision || '–').slice(0, 12)], ['Shares', (s.weights.sha256 || '').slice(0, 12)], ['Stored', s.bytes ? `${(s.bytes / 1e6).toFixed(1)} MB` : '–'], ['To stop V68', s.rollback]])),
    section('Telegram notifications', s.telegram.mode === 'send' ? 'Messages are sent to the place the owner named.' : 'Dry run: messages are written here and nothing is sent. The owner names a place first.',
      s.telegram.log.length ? s.telegram.log.map((r, i) => more('tg' + i, r.kind, r.state, el('p', { style: 'white-space:pre-line' }, r.text.replace(/<[^>]+>/g, '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&')), el('p', { cls: 'small' }, when(r.written)))) : el('p', {}, 'No message has been written yet.'))];
}

/* ---------- drawing ---------- */
/* The same note as at the foot of every page of the match centre. */
function care() {
  const site = (href, name) => el('a', { href, target: '_blank', rel: 'noopener' }, name);
  return el('footer', {}, el('b', {}, '18+ only. Gamble responsibly. '), 'These scores are estimates and most exact-score bets lose. Only bet what you can afford to lose. Free help, 24 hours a day: ', el('a', { href: 'tel:1800858858' }, '1800 858 858'), ' or ', site('https://www.gamblinghelponline.org.au', 'gamblinghelponline.org.au'),
    '. To block yourself from betting sites: ', site('https://www.betstop.gov.au', 'betstop.gov.au'), '.');
}
const PAGES = { double: pageDouble, matches: pageMatches, models: pageModels, record: pageRecord, system: pageSystem };
function draw(keep = true) {
  const main = document.getElementById('main'), top = main.scrollTop;
  document.getElementById('nav').replaceChildren(el('div', { cls: 'mark' }, 'ZicZac V68'), ...Object.entries(TABS).map(([k, name]) => el('button', { 'aria-current': k === state.tab && 'page', on: () => { state.tab = k; draw(false); main.focus({ preventScroll: true }); } }, name)));
  if (!data) return;
  if (data.problem) { main.replaceChildren(el('div', { cls: 'page' }, el('p', { cls: 'empty', role: 'alert' }, data.problem))); return; }
  main.replaceChildren(el('div', { cls: 'page' },
    el('header', {}, el('div', {}, el('a', { cls: 'back', href: data.site, target: '_top' }, 'Back to the match centre'), el('h1', {}, state.tab === 'double' ? 'V68 Double 5' : TABS[state.tab]), el('p', {}, 'A test beside V65, which stays the official pick.')), el('small', { cls: 'checked', id: 'checked', role: 'status' }, '')),
    data.mode === 'off' ? el('p', { cls: 'bad' }, 'V68 is switched off. Saved records stay readable.') : null, PAGES[state.tab](), care()));
  main.scrollTop = keep ? top : 0;
  if (state.tab === 'double') drawnDay = data.day.day;
  tick();
}
function tick() {
  const t = document.getElementById('timer');
  if (t) {
    const left = Math.floor((new Date(t.dataset.at) - Date.now()) / 1000);
    t.textContent = left <= 0 ? 'now' : `${left >= 86400 ? Math.floor(left / 86400) + ' d ' : ''}${[Math.floor(left % 86400 / 3600), Math.floor(left % 3600 / 60), left % 60].map(n => String(n).padStart(2, '0')).join(':')}`;
  }
  const c = document.getElementById('checked');
  if (c && data) c.textContent = `Records read ${clock(data.now)} Sydney`;
}

/* ---------- Streamlit ---------- */
const tell = (type, extra) => parent.postMessage({ isStreamlitMessage: true, type: 'streamlit:' + type, ...extra }, '*');
function ask(day) {
  waiting = Date.now();
  if (day && data && data.day && day !== data.day.day) { data = { ...data, day: { ...data.day, day } }; }
  tell('setComponentValue', { value: { at: waiting, day: day || (data && data.day && data.day.day) || null, have: day ? null : data && data.mark }, dataType: 'json' });
}
addEventListener('message', event => {
  if (event.source !== parent || !event.data || event.data.type !== 'streamlit:render') return;
  const got = (event.data.args || {}).data;
  if (!got) return;
  if (got.same) { if (data) data.now = got.now; tick(); return; }
  if (data && data.mark === got.mark && data.day && got.day && data.day.label && data.day.day === got.day.day) { data.now = got.now; tick(); return; }
  const wanted = (event.data.args || {}).section, first = !data;
  data = got;
  if (first && TABS[wanted]) state.tab = wanted;
  draw();
});
setInterval(tick, 1000);
setInterval(() => { if (!document.hidden) ask(); }, 60000);
document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - waiting > 45000) ask(); });
draw();
tell('componentReady', { apiVersion: 1 });
