'use strict';
/* Draws the website from the data sent by matchday_site.py. Text from feeds is
   always added as text, never as HTML. */
(() => {
  const ZONE = 'Australia/Sydney';
  const $ = id => document.getElementById(id);
  const motion = window.zzMotion;
  let data = null;
  const state = { page: 'home', day: null, league: 'All', list: 0, game: null, dday: null, dwin: null };
  try { Object.assign(state, JSON.parse(sessionStorage.getItem('zz') || '{}')); } catch (e) { /* storage off */ }

  /* ---------- small helpers */
  function el(tag, props, ...kids) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props || {})) {
      if (value === null || value === undefined || value === false) continue;
      if (key === 'on') node.addEventListener('click', value);
      else if (key === 'style') node.style.cssText = value;
      else node.setAttribute(key === 'cls' ? 'class' : key, value === true ? 'true' : value);
    }
    for (const kid of kids.flat()) if (kid !== null && kid !== undefined && kid !== false) node.append(kid);
    if (tag === 'button') node.type = 'button';
    return node;
  }
  const ICONS = {
    home: 'M4 11 12 4l8 7v9h-5v-6H9v6H4z', matches: 'M6.500 5h11A2.500 2.500 0 0 1 20 7.500v10a2.500 2.500 0 0 1-2.500 2.500h-11A2.500 2.500 0 0 1 4 17.500v-10A2.500 2.500 0 0 1 6.500 5zM4 10h16M8.500 3v4M15.500 3v4',
    score: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 8l3.800 2.800-1.400 4.400H9.600l-1.400-4.400zM12 8V3.200M15.800 10.800l4.600-1.500M14.400 15.200l2.800 3.800M9.600 15.200l-2.800 3.800M8.200 10.800 3.600 9.300',
    five: 'M6 3.500h6A2.500 2.500 0 0 1 14.500 6v6a2.500 2.500 0 0 1-2.500 2.500H6A2.500 2.500 0 0 1 3.500 12V6A2.500 2.500 0 0 1 6 3.500zM18 9.500a2.500 2.500 0 0 1 2.500 2.500v6a2.500 2.500 0 0 1-2.500 2.500h-6A2.500 2.500 0 0 1 9.500 18',
    left: 'm15 5-7 7 7 7', right: 'm9 5 7 7-7 7', tick: 'm4.500 12.500 5 5L19.500 7', cross: 'M6 6l12 12M18 6 6 18', pause: 'M9 6v12M15 6v12', play: 'M8 5.500v13l10.500-6.500z',
  };
  function icon(name, size, width) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('width', size || 24); svg.setAttribute('height', size || 24);
    svg.setAttribute('aria-hidden', 'true'); if (width) svg.style.strokeWidth = width;
    path.setAttribute('d', ICONS[name]); svg.append(path); return svg;
  }
  /* A flat shirt in the team's colours. Unknown teams: white at home, dark away. */
  function svg(tag, attrs, ...kids) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    node.append(...kids); return node;
  }
  function kit(team, away) {
    const known = kitOf(team) !== PLAIN;
    const [body, sleeve, , pattern, other] = (known ? kitOf(team) : away ? '#12241D,#12241D' : '#FFFFFF,#FFFFFF').split(',');
    const line = { stroke: 'rgba(238,246,241,.72)', 'stroke-width': 1, 'stroke-linejoin': 'round' };
    const band = (x, y, width, height) => svg('rect', { x, y, width, height, fill: other });
    const marks = { stripes: [band(8, 3, 1.8, 18), band(11.1, 3, 1.8, 18), band(14.2, 3, 1.8, 18)], hoops: [band(6, 8.5, 12, 2.6), band(6, 14, 12, 2.6)],
      halves: [band(12, 3, 6, 18)], centre: [band(10.3, 3, 3.4, 18)], diagonal: [svg('path', { d: 'M18 9v12H8z', fill: other })] }[pattern] || [];
    return el('span', { cls: 'kit', 'aria-hidden': 'true' }, svg('svg', { viewBox: '0 0 24 24', class: 'shirt' },
      svg('path', { d: 'M8 3 4 5 2 9l3 2 1-1V21h12V10l1 1 3-2-2-4-4-2z', fill: sleeve }),
      svg('path', { d: 'M8 3 6.500 9.500V21h11V9.500L16 3z', fill: body }), ...marks,
      svg('path', { d: 'M8 3 4 5 2 9l3 2 1-1v11h12V10l1 1 3-2-2-4-4-2c-.500 1.500-2 2.500-4 2.500S8.500 4.500 8 3z', fill: 'none', ...line }),
      svg('path', { d: 'M8 3c.500 1.500 2 2.500 4 2.500S15.500 4.500 16 3z', fill: '#eef3ef', ...line })));
  }
  const sep = () => el('span', { cls: 'sep' }, ' · ');
  /* Both teams of a match, one under the other, each beside its shirt. */
  const teams = (home, away) => el('b', { cls: 'teams' }, el('span', { cls: 'team' }, kit(home), home), el('span', { cls: 'vs' }, ' v '), el('span', { cls: 'team' }, kit(away, true), away));
  const kits = (home, away) => el('span', { cls: 'kits' }, kit(home), kit(away, true));
  /* Stadium-board digits: "2-1" becomes three tiles. */
  const flaps = (score, cls) => el('span', { cls: 'digits ' + (cls || ''), role: 'img', 'aria-label': String(score).replace('-', ' to ') },
    [...String(score)].map(c => el('span', { cls: 'flap num' + (c === '-' ? ' sep' : '') }, c)));
  const chip = (text, cls) => num(text, 'chip ' + (cls || ''));
  const chev = () => el('span', { cls: 'chev' }, icon('right', 18, 2.600));
  const link = (title, note, run) => el('button', { cls: 'card row', on: run }, el('span', { cls: 'grow' }, el('b', { cls: 'h' }, title), note && el('small', {}, note)), chev());
  const bar = (value, cls) => el('span', { cls: 'bar ' + (cls || ''), 'aria-hidden': 'true' }, el('i', { 'data-w': Math.max(0, Math.min(100, value)) }));
  const num = (text, cls) => el('span', { cls: 'num ' + (cls || '') }, text);
  const liveText = L => L.finished ? `FT ${dash(L.score)}` : `Live ${dash(L.score)} · ${L.label}`;
  const dash = score => String(score).replace('-', '–');
  const pct = value => (value >= 10 ? Math.round(value) : value.toFixed(1)) + '%';
  const time = iso => new Intl.DateTimeFormat('en-AU', { timeZone: ZONE, hour: 'numeric', minute: '2-digit', hour12: true }).format(new Date(iso)).replace(/ /g, ' ').toLowerCase();
  const onDay = (day, options) => new Intl.DateTimeFormat('en-AU', { timeZone: 'UTC', ...options }).format(new Date(day + 'T12:00:00Z'));
  const longDay = day => `${onDay(day, { weekday: 'long' })} ${onDay(day, { day: 'numeric', month: 'short' })}`;
  const shortDay = day => `${onDay(day, { weekday: 'short' })} ${onDay(day, { day: 'numeric', month: 'short' })}`;
  const plural = (n, word) => `${n.toLocaleString('en-AU')} ${word}${n === 1 ? '' : /ch$|ss$/.test(word) ? 'es' : 's'}`;
  const started = iso => new Date(iso) <= new Date();

  function go(page, extra) {
    Object.assign(state, { page }, extra || {});
    if (extra && Object.prototype.hasOwnProperty.call(extra, 'game') && !Object.prototype.hasOwnProperty.call(extra, 'scope')) state.scope = null;
    try { sessionStorage.setItem('zz', JSON.stringify(state)); } catch (e) { /* storage off */ }
    draw(true);
  }
  const set = extra => go(state.page, extra);

  /* ---------- data views */
  const gamesOn = day => data.games.filter(g => g.day === day);
  const gameOf = item => {
    const found = (data.highlight_games || data.games).find(g => g.id === item.id);
    return { ...{ league: '', hda: null }, ...found, ...item,
      state: item.status === 'void' ? 'void' : item.final ? 'done' : started(item.ko) ? 'live' : 'next' };
  };
  function leagues(list) {
    const count = new Map();
    for (const g of list) count.set(g.league, (count.get(g.league) || 0) + (g.big ? 1000 : 1));
    return ['All', ...[...count].sort((a, b) => b[1] - a[1]).map(x => x[0])];
  }
  function filtered() {
    const list = gamesOn(state.day);
    return state.league === 'All' ? list : list.filter(g => g.league === state.league);
  }
  const scoreDate = scoreDay => ({ scoreDay, game: null, scope: null, scoreLeague: 'All', scoreList: 0 });
  const openScore = (g, scope = 'fixture') => go('score', { ...scoreDate(g.day), game: g.id, scope });

  /* ---------- shared pieces */
  function modes(active) {
    return el('div', { cls: 'modes' }, [['score', '1 game'], ['five', '5 doubles'], ['wdl', 'Win/draw']]
      .map(([page, name]) => el('button', { 'aria-current': active === page && 'page', on: () => go(page) }, name)), el('span', { cls: 'ind', 'aria-hidden': 'true' }));
  }
  function dayStrip() {
    return el('div', { cls: 'days', role: 'group', 'aria-label': 'Pick a day' }, data.days.map(day => el('button', { 'aria-pressed': String(day === state.day), on: () => set({ day, league: 'All', list: 0 }) },
      el('span', {}, onDay(day, { weekday: 'short' })), num(onDay(day, { day: 'numeric' })))));
  }
  // Each prediction view owns its date, independent of the short fixture calendar.
  function predictionCalendar(days, day, today, label, pick) {
    const at = days.indexOf(day), start = Math.max(0, Math.min(at - 2, days.length - 5));
    const step = (by, iconName, label) => el('button', {
      cls: 'nudge', 'aria-label': label, disabled: !days[at + by], on: () => pick(days[at + by]),
    }, icon(iconName, 20));
    const jump = el('select', { 'aria-label': 'Choose date' },
      [...days].reverse().map(d => el('option', { value: d, selected: d === day },
        onDay(d, { day: 'numeric', month: 'short', year: 'numeric' }))));
    jump.addEventListener('change', () => pick(jump.value));
    return el('div', { cls: 'prediction-calendar' },
      el('div', { cls: 'days prediction-days', role: 'group', 'aria-label': label },
        step(-1, 'left', 'Previous date'),
        days.slice(start, start + 5).map(d => el('button', {
          'aria-label': longDay(d), 'aria-pressed': String(d === day), on: () => pick(d),
        }, el('span', {}, onDay(d, { weekday: 'short' })), num(onDay(d, { day: 'numeric' })))),
        step(1, 'right', 'Next date')),
      el('div', { cls: 'result-filters' }, jump,
        el('button', { cls: 'history-link', on: () => pick(today) }, 'Today')));
  }
  /* Days to pick from, newest first on screen, so tomorrow is always one tap away. */
  function dayPicker(days, chosen, pick) {
    const span = days.length > 5 ? 4 : days.length, last = days.length - 1;
    let end = state.dwin === null ? last : Math.max(span - 1, Math.min(last, state.dwin));
    const here = days.indexOf(chosen);
    // Position the initial strip around the pick. Once browsed, respect the user's window.
    if (state.dwin === null && here >= 0 && here <= end - span) end = Math.max(span - 1, here);
    const step = (by, name, label) => el('button', { cls: 'nudge', 'aria-label': label, disabled: (by < 0 ? end - span < 0 : end >= last) && 'disabled', on: () => set({ dwin: end + by }) }, icon(name, 20, 2.600));
    return el('div', { cls: 'days' }, days.length > span && step(-1, 'left', 'Earlier days'),
      days.slice(end - span + 1, end + 1).map(day => el('button', { 'aria-pressed': String(day === chosen), on: () => pick(day) },
        el('span', {}, onDay(day, { weekday: 'short' })), num(onDay(day, { day: 'numeric' })))),
      days.length > span && step(1, 'right', 'Later days'));
  }
  function chips(names = leagues(gamesOn(state.day)), selected = state.league, choose = league => set({ league, list: 0 })) {
    if (names.length < 3) return null;
    const row = el('div', { cls: 'chips' }, names.map(name => el('button', { 'aria-pressed': String(name === selected), on: () => choose(name) }, name === 'All' ? 'All games' : name)));
    /* Arrows for people using a mouse, who cannot swipe the row sideways. */
    const slide = (by, name, label) => el('button', { cls: 'nudge', 'aria-label': label, on: () => row.scrollBy({ left: by * Math.round(row.clientWidth * 0.800), behavior: 'smooth' }) }, icon(name, 20, 2.600));
    return el('div', { cls: 'chiprow' }, slide(-1, 'left', 'Previous leagues'), row, slide(1, 'right', 'More leagues'));
  }
  function pager(total, size, key = 'list') {
    const pages = Math.ceil(total / size);
    if (pages < 2) return null;
    const at = Math.min(state[key] || 0, pages - 1);
    const turn = (step, name, label) => el('button', { cls: 'round', 'aria-label': label, disabled: (at + step < 0 || at + step >= pages) && 'disabled', on: () => set({ [key]: at + step }) }, icon(name, 22, 2.600));
    return el('div', { cls: 'pager' }, turn(-1, 'left', 'Previous games'), el('span', {}, `${at * size + 1} to ${Math.min(total, (at + 1) * size)} of ${total}`), turn(1, 'right', 'Next games'));
  }
  const none = text => el('p', { cls: 'empty' }, text);
  const noGames = () => none(state.day < data.today ? 'No games to show for this day.' : `Scores for ${onDay(state.day, { weekday: 'long' })} come out about a day before kick-off.`);

  const outcomeLabel = key => ({win:'Win', draw:'Draw', loss:'Loss'}[key] || '—');
  const outcomeColor = key => ({win:'good', draw:'warntext', loss:'bad'}[key]);
  const rateText = value => value == null ? '—' : value.toFixed(1) + '%';
  const actualOutcome = g => { if (g.state !== 'done' || !/^\d+-\d+$/.test(g.final || '')) return null; const [h,a] = g.final.split('-').map(Number); return h > a ? 'win' : h < a ? 'loss' : 'draw'; };
  const correctOutcome = g => { const actual = actualOutcome(g); return actual && g.outcome_pick ? actual === g.outcome_pick : null; };
  const resultTag = correct => correct == null ? null : el('b', { cls: correct ? 'good' : 'bad' }, correct ? 'HIT' : 'LOSS');
  function ratePanel() {
    const p = data.outcome_summary || {};
    return el('section', { cls: 'card panel outcome-panel' },
      el('h2', {}, 'Win rate · Win / Loss / Draw'),
      el('div', { cls: 'num bignum' }, rateText(p.accuracy)),
      el('small', {}, p.total ? `${p.correct} correct of ${p.total} verified predictions · Loss rate ${rateText(p.loss_rate)} (${p.incorrect} incorrect)` : 'Awaiting verified final results'));
  }

  /* Each rate on its own, the exact five first: one good number must not stand in for the others. */
  function realResults() {
    const perf = data.performance || {}, wdl = data.outcome_summary || {};
    const line = (name, wins, total, page, cls) => el('button', { cls: 'stat', on: () => go(page) }, el('span', { cls: 'label' }, name),
      el('b', { cls: 'num', 'data-v': 'rate-' + name }, total ? `${wins} of ${total}` : 'None yet'),
      el('small', {}, total ? rateText(100 * wins / total) : ''), bar(total ? 100 * wins / total : 0, cls));
    const five = perf.five || {}, ten = perf.ten || {}, exact = perf.exact || {};
    return el('section', { cls: 'card panel' }, el('h2', {}, 'Real results so far'),
      line('Exact 5 doubles', five.wins, five.settled, 'five'), line('Exact 10 doubles', ten.wins, ten.settled, 'ten'),
      line('Exact score, top pick', exact.wins, exact.settled, 'highlights'), line('Win, draw or lose', wdl.correct, wdl.total, 'highlights', 'gold'),
      el('small', { cls: 'note' }, 'Locked before kick-off, checked against the verified 90-minute score.'));
  }
  /* Pauses or plays the decorative loops. Not shown to readers whose device already asks for less movement. */
  function calmButton(words) {
    if (motion.still) return null;
    const node = el('button', { cls: words ? 'calmtext' : 'calmbtn', 'data-new': 'true', on: () => motion.pause(!motion.paused()) });
    const say = () => { const off = motion.paused(), name = off ? 'Play motion' : 'Pause motion'; node.replaceChildren(icon(off ? 'play' : 'pause', 18), words ? name : ''); node.setAttribute('aria-label', name); };
    node.say = say; say(); return node;
  }
  addEventListener('zz-motion', () => document.querySelectorAll('.calmbtn,.calmtext').forEach(b => b.say && b.say()));
  /* The last verified results, passing by. Hits and misses alike. */
  function ticker() {
    const list = bars().slice(0, 12);
    if (list.length < 4) return null;
    const one = (g, copy) => el('span', { 'aria-hidden': copy && 'true' }, el('b', { cls: g.correct ? '' : 'miss' }, g.correct ? 'HIT' : 'MISS'), `${g.home} ${dash(g.final)} ${g.away}`);
    return el('div', { cls: 'tickrow' }, el('div', { cls: 'ticker', role: 'group', 'aria-label': 'Latest win, draw or lose results' }, el('div', { cls: 'track', style: `animation-delay:-${(performance.now() / 1000 % 70).toFixed(1)}s` }, list.map(g => one(g)), list.map(g => one(g, true)))), calmButton());
  }
  const soonest = () => data.games.filter(g => g.state === 'next' && !started(g.ko)).sort((a, b) => a.ko.localeCompare(b.ko))[0];
  function nextKickoff() {
    const g = soonest();
    return g && el('button', { cls: 'card row nextko', on: () => openScore(g) },
      el('span', { cls: 'grow' }, el('small', {}, 'Next kick-off'), el('b', {}, `${g.home} v ${g.away}`)), el('span', { cls: 'clock num', id: 'clock', 'data-ko': g.ko }));
  }
  function tick() {
    for (const left of document.querySelectorAll('.v64clock')) left.textContent = until(left.dataset.until);
    const box = $('clock');
    if (!box) return;
    const left = Math.floor((Date.parse(box.dataset.ko) - Date.now()) / 1000);
    if (left < 0) return draw();
    const two = n => String(n).padStart(2, '0'), text = `${two(Math.floor(left / 3600))}:${two(Math.floor(left % 3600 / 60))}:${two(left % 60)}`;
    box.replaceChildren(...[...text].map(c => el('span', {}, c)));
  }

  /* ---------- agents: only what their own records show */
  const STATUS = { running: 'Running now', completed: 'Just finished', idle: 'Waiting for next run', failed: 'Failed', unavailable: 'Could not run', stale: 'Stale', offline: 'Disconnected' };
  const ago = iso => {
    if (!iso) return 'never';
    const m = Math.round((Date.now() - new Date(iso)) / 60000);
    return m < 1 ? 'just now' : m < 90 ? `${m} min ago` : m < 2880 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} days ago`;
  };
  const clock = iso => iso ? new Date(iso).toLocaleString('en-AU', { timeZone: ZONE, day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) : 'Never';
  const agentName = id => ((data.agents.agents || []).find(a => a.id === id) || { name: id }).name;
  function agentCard(a) {
    const row = (name, value) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value));
    const learn = a.learning || {};
    // Old worker receipts used a truncated dictionary. Keep the full diagnostic on the research page.
    const message = /^(?:V66|engine) shadow · \{/.test(a.last_result || '')
      ? 'V66 shadow · See Agent Status for the full research receipt.' : a.last_result;
    return el('section', { cls: 'card panel agent' },
      el('div', { cls: 'agenthead' }, el('div', {}, el('h2', {}, a.name), el('small', {}, a.id)), el('span', { cls: 'state ' + a.status }, STATUS[a.status] || a.status)),
      el('p', {}, message || (a.last_success ? 'Finished without a message.' : 'No successful run on record yet.')),
      a.study_check && el('small', {}, 'Double 5 · ' + a.study_check + ' · ' + ago(a.study_at)),
      a.comparison && el('small', {}, 'Model check · ' + a.comparison + (a.comparison_at ? ' · ' + ago(a.comparison_at) : '')),
      a.problem && el('p', { cls: 'agentbad' }, `Check incomplete ${ago(a.problem_at)} · ${a.problem}`),
      el('details', { cls: 'review' }, el('summary', {}, `Last finished ${ago(a.last_success)}`),
        row('Last heartbeat', clock(a.heartbeat)), row('Last success', clock(a.last_success)), row('Next run due', clock(a.next_run)),
        row('Current task', a.task || 'None'), row('Waiting tasks', String(a.waiting || 0)), row('Completed tasks', String(a.completed || 0)),
        learn.signal && row(learn.signal, String(learn.value)),
        learn.signal && row('Recent baseline', learn.baseline == null ? `Learning (${learn.samples}/8)` : Number(learn.baseline.toFixed(4)).toString()),
        learn.follow_up && row('Asked to investigate', agentName(learn.follow_up)),
        row('Failed tasks', String(a.failed || 0)), row('Could not run', String(a.not_run || 0))));
  }
  function fiveStudy() {
    const study = (data.agents || {}).five_study;
    if (!study) return [];
    const r = study.results || {}, fit = study.training || {};
    const row = (label, value) => el('div', { cls: 'reviewrow' }, el('span', {}, label), el('b', {}, value));
    const render = (item, index) => {
      const outcome = item.status === 'verified' ? (item.won ? 'Won' : 'Lost') : item.status === 'void' ? 'Void' : 'Awaiting both finals';
      return el('details', { cls: 'review', open: index === 0 },
        el('summary', {}, shortDay(item.day) + ' · ' + outcome),
        el('p', {}, 'Locked ' + clock(item.issued) + ' Sydney time'),
        el('b', {}, 'A · ' + item.teams[0]), el('br'), el('b', {}, 'B · ' + item.teams[1]),
        ...item.lines.map((pair, i) => row('Line ' + (i + 1), 'A  ' + pair[0] + '     /     B  ' + pair[1])),
        item.scores && row('Final scores', item.scores.join(' / ')),
        row('Confirmed lineups', item.confirmed + ' of 2 games'), row('Injury coverage', item.injuries + ' of 2 games'));
    };
    return [el('section', { cls: 'card panel five-study', style: 'overflow-wrap:anywhere' },
      el('h2', {}, 'Double 5 research'),
      el('p', {}, 'Automatic picks lock 20–25 minutes before the first kick-off. Named pairs have their own earlier window. Skipped days have no official pick.'),
      study.engine && study.reference_engine && el('div', {},
        row('Exact Five Double', (study.current || study.engine) + ' from ' + shortDay(study.from_day)),
        el('p', {}, study.current ? 'Each match combines the blended model below with a second score model that has its own team strengths. The blended model keeps its own record. A preview can change until the official lock.' :
          'Each match combines the match model and accepted correct-score prices equally. A preview can change until the official lock.'),
        study.preview?.state === 'waiting for inputs' && el('small', {}, 'The blended preview is waiting for current inputs. Any early lines shown are from the match model.'),
        ...(study.preview?.readiness || []).map((p, i) => row(
          (study.preview.fixtures?.[i]?.home_team || 'Match ' + (i + 1)) + ' · ' + p.books + ' accepted',
          p.usable_until && Date.now() > Date.parse(p.usable_until) ? 'refresh due' : (p.reason || p.prices || 'waiting').replaceAll('_', ' ').toLowerCase())),
        r.blend && row(study.engine, r.blend.blend_hits + ' hits from ' + r.blend.settled),
        r.blend && row(study.reference_engine + ' on the same matches', r.blend.match_hits + ' hits from ' + r.blend.settled),
        r.blend && row('Five-line sets changed', r.blend.changed + ' · ' + r.blend.gained + ' gained · ' + r.blend.lost + ' lost'),
        ...Object.entries(r.blend?.settled ? { ...r.blend.expected } : {}).map(([k, x]) => row('Expected hits, ' + (k === 'blend' ? study.engine : study.reference_engine).toLowerCase(), x.toFixed(2))),
        ...Object.entries(r.blend?.settled ? r.blend.misses || {} : {}).filter(([, n]) => n > 0).map(([k, n]) => row((k[0].toUpperCase() + k.slice(1)).replaceAll('_', ' '), String(n))),
        ...(r.blend?.skipped_days || []).filter(s => s.checks).map(s => row(shortDay(s.day) + ' · no pick', s.refused_for_prices + ' match checks refused for prices, ' + s.refused_for_other_reasons + ' for other reasons')),
        r.blend?.evidence === 'insufficient' && el('small', {}, 'Too few verified doubles to establish an improvement.')),

      ...(study.slates || []).map(s => el('div', {}, el('b', {}, shortDay(s.day) + ' · ' + s.reason),
        s.checked != null && el('p', {}, s.eligible + ' of ' + s.checked + ' nearby matches eligible · ' + s.confirmed + ' with confirmed lineups'))),
      el('small', {}, 'Last checked ' + clock(study.checked) + ' Sydney time'),
      ...(r.recent || []).map(render),
      r.verified != null && row('Live study', r.wins + ' wins from ' + r.verified + ' verified'),
      r.skipped != null && row('Excluded from win rate', r.pending + ' pending · ' + r.skipped + ' skipped · ' + r.void + ' void'),
      !!r.invalid && el('p', { cls: 'agentbad' }, r.invalid + ' records withheld for review'),
      r.matched ? row('Same ' + plural(r.matched, 'day'), r.study_wins + ' study wins · ' + r.official_wins + ' official wins') :
        el('p', {}, 'Comparison starts when both picks have verified scores on the same day.'),
      fit.pairs != null && el('details', { cls: 'review' }, el('summary', {}, 'Historical tests'),
        row('Earlier match pairs', String(fit.pairs)), row('Tested on later dates', String(fit.validation_pairs)),
        !!fit.validation_pairs && row('Replay wins', fit.wins + ' model · ' + fit.baseline + ' baseline'),
        el('p', {}, 'These test the probability blend only. Historical replays never count as live results.')))];
  }
  const pc = (x, digits = 1) => (100 * x).toFixed(digits) + '%';
  /* What the agents found out about one match. Facts to read; it never changes a chance. */
  // Read in the press because the data provider has no injury list. Never part of the scores.
  function teamNews(m) {
    if (!m.news) return null;
    const side = (name, n) => [el('p', {}, el('b', {}, name)),
      ...n.out.map(x => el('p', {}, `${x.name}: ${x.why}. `, el('small', {}, 'Source: ', ...x.sources.flatMap(([title, url], i) =>
        [i ? ', ' : null, el('a', { href: url, target: '_blank', rel: 'noopener noreferrer', style: 'color:inherit;text-decoration:underline' }, title)]).filter(Boolean)))),
      n.unknown && el('p', {}, n.unknown)];
    return el('details', { cls: 'review', open: true }, el('summary', {}, 'Team news from the press'),
      el('p', {}, el('small', {}, 'For reading only. It does not change the scores. Checked ' + ago(m.news.checked) + '.')),
      ...side(m.home, m.news.home), ...side(m.away, m.news.away));
  }
  // Counted from the provider's match records. Never part of the scores.
  function playerFacts(m) {
    const rows = ['home', 'away'].map(k => [m[k], (m.player_facts || {})[k]]).filter(([, p]) => p);
    if (!rows.length) return null;
    return el('details', { cls: 'review' }, el('summary', {}, 'Players this season'),
      el('p', {}, el('small', {}, 'Counted from match records. For reading only, it does not change the scores.')),
      ...rows.flatMap(([name, p]) => [el('p', {}, el('b', {}, name), el('small', {}, ` · ${p.matches} of ${p.of} matches, ${p.goals_named} of ${p.goals} goals named`)),
        p.scorers.length > 0 && el('p', {}, 'Scorers: ' + p.scorers.map(([who, g, a]) => `${who} ${g}` + (a ? ` (${plural(a, 'assist')})` : '')).join(', ')),
        p.regulars != null && el('p', {}, `${plural(p.regulars, 'player')} started at least two in three matches; ${p.players_started} have started`),
        el('p', {}, p.sent_off_last.length ? 'Sent off in the last match: ' + p.sent_off_last.join(', ') : p.last_known ? 'Nobody was sent off in the last match.' : 'The last match has no record yet.')].filter(Boolean)));
  }
  // Found by AI services that searched the web. Each name carries the page it came from. Never part of the scores.
  function aiNews(m) {
    const n = m.ai_news;
    if (!n) return null;
    const when = Object.entries(n.searched).map(([name, at]) => `${name} ${ago(at)}`).join(', ');
    const links = sources => sources.flatMap(([title, url], i) =>
      [i ? ', ' : null, el('a', { href: url, target: '_blank', rel: 'noopener noreferrer', style: 'color:inherit;text-decoration:underline' }, title)]).filter(Boolean);
    const extra = k => (n.notes || {})[k] || [];
    const side = (name, rows, k) => rows.length + extra(k).length > 0 && [el('p', {}, el('b', {}, name)),
      ...extra(k).map(x => el('p', {}, `${x.text} (${x.said}). `, el('small', {}, 'Source: ', ...links(x.sources)))),
      ...rows.map(x => el('p', {}, `${x.player}: ${x.why} (reported ${x.said}). `, el('small', {}, `Found by ${x.services.length > 1 ? 'both services' : 'one service'}. Source: `, ...links(x.sources))))];
    return el('details', { cls: 'review' }, el('summary', {}, 'Team news found by AI search'),
      el('p', {}, el('small', {}, 'Not checked by a person, and it does not change the scores.' + (when ? ` Last search: ${when}.` : ''))),
      ...(side(m.home, n.home, 'home') || []), ...(side(m.away, n.away, 'away') || []),
      !n.home.length && !n.away.length && el('p', {}, 'No reported absences found.'));
  }
  function squadRows(m) {
    return ['home', 'away'].map(k => [m[k], (m.squads || {})[k]]).filter(([, s]) => s).map(([name, s]) =>
      el('div', { cls: 'reviewrow' }, el('span', {}, `${name}, player data`), el('b', {}, `${s.players} players`,
        el('small', { cls: 'block' }, `up to ${s.matches} ${s.matches === 1 ? 'match' : 'matches'}` +
          (s.best.length ? ' · ' + s.best.map(([p, g, a]) => `${p} ${plural(g, 'goal')}, ${plural(a, 'assist')}`).join(' · ') : '')))));
  }
  function researchCard(m, open) {
    const row = (name, value, note) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value, note && el('small', { cls: 'block' }, note)));
    const wdl = r => r.matches ? `${r.won}-${r.drawn}-${r.lost}` : 'No matches';
    const per = r => r.matches ? `${r.matches} matches · ${r.scored.toFixed(1)} scored, ${r.conceded.toFixed(1)} conceded a match` : null;
    const team = (name, v, where, gone) => [
      row(`${name}, all stored matches`, wdl(v.all), per(v.all)), row(`${name}, last ${v.venue_last_10.matches} ${where}`, wdl(v.venue_last_10), per(v.venue_last_10)),
      v.usual.length > 0 && row(`Most common scores ${where}`, v.usual.map(([s, n]) => `${dash(s)} (${n})`).join(', ')),
      gone.out.length > 0 && row(`${name}, listed as out`, gone.out.slice(0, 6).join(', '))];
    return el('details', { cls: 'review', open },
      el('summary', {}, `${m.home} v ${m.away} · ${shortDay(m.day)} ${time(m.kickoff)}`),
      el('ul', { style: 'margin:6px 0 10px;padding-left:18px' }, ...m.notes.map(n => el('li', {}, n))),
      el('p', {}, el('small', {}, 'Won, drawn and lost:')),
      ...team(m.home, m.home_view, 'at home', m.absences.home), ...team(m.away, m.away_view, 'away', m.absences.away),
      m.rest && row('Days since the last match', `${m.rest.home_rest_days} and ${m.rest.away_rest_days}`),
      row('Line-ups', m.lineups ? 'Confirmed' : 'Not out yet'),
      ...squadRows(m), playerFacts(m), teamNews(m), aiNews(m),
      (m.missing || []).length > 0 && el('details', { cls: 'review' }, el('summary', {}, 'What is missing'), ...m.missing.map(t => el('p', {}, t))),
      m.sources.length > 0 && el('details', { cls: 'review' }, el('summary', {}, 'What each source expects'),
        ...m.sources.map(([name, hda, goals]) => row(name[0].toUpperCase() + name.slice(1), hda.map(x => Math.round(100 * x) + '%').join(' / '), `${goals[0].toFixed(1)} and ${goals[1].toFixed(1)} goals`))),
      el('small', {}, 'Updated ' + ago(m.made_at)));
  }
  function matchResearch(rows, title) {
    if (!rows || !rows.length) return null;
    return el('section', { cls: 'card panel', style: 'overflow-wrap:anywhere' }, el('h2', {}, title),
      el('p', {}, 'Background facts only. The chances come from prices and the score model, not from this list.'),
      ...rows.map((m, i) => researchCard(m, i === 0)));
  }
  /* Every settled daily double, from raw finals and the grids frozen with it. */
  /* Sets the owner asked for after a deadline. Shown apart, never in an official count. */
  function latePanel(u) {
    if (!u || !u.sets) return [];
    return [el('section', { cls: 'card panel' }, el('h2', {}, 'Unofficial late sets'),
      el('p', {}, `${u.hits} won of ${u.settled} settled` + (u.pending ? `, ${u.pending} waiting` : '') + (u.void ? `, ${u.void} void` : '') +
        (u.invalid ? `, ${u.invalid} withheld for review` : '') + '. Saved after the deadline, so they never count as official picks.'),
      ...u.rows.map(r => el('details', {}, el('summary', {}, shortDay(r.day) + ' · ' + (r.status !== 'verified' ? r.status : r.hit ? 'won' : 'lost') + ' · unofficial'),
        ...(r.teams || []).map((t, i) => el('div', { cls: 'reviewrow' }, el('span', {}, t), el('b', {}, ((r.scores || [])[i] || 'waiting') +
          (r.ranks ? ` · number ${r.ranks[i]} on its list, ${(100 * r.chances[i]).toFixed(1)}%` : '')))),
        r.joint_rank && el('div', { cls: 'reviewrow' }, el('span', {}, 'The real pair of scores'), el('b', {}, `number ${r.joint_rank}`)),
        r.estimated_coverage && el('div', { cls: 'reviewrow' }, el('span', {}, 'Estimated chance of the five lines'), el('b', {}, (100 * r.estimated_coverage).toFixed(1) + '%')),
        r.why_missed && el('p', {}, r.why_missed),
        ...(r.missing_evidence || []).map(m => el('small', { cls: 'block' }, m)))))];
  }
  function missPanel(m) {
    if (!m || !m.settled) return [];
    const row = (name, value, note) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value, note && el('small', { cls: 'block' }, note)));
    return [el('section', { cls: 'card panel', style: 'overflow-wrap:anywhere' }, el('h2', {}, 'Every daily five, checked again'),
      row('Won', `${m.wins} of ${m.settled}`, `${m.expected.toFixed(1)} expected from their own estimates. The true rate is likely between ${pc(m.range[0])} and ${pc(m.range[1])}.`),
      ...Object.entries(m.reasons).map(([why, n]) => row(why, String(n))),
      m.scores_ranked > 0 && row('Real scores outside a match’s five likeliest', `${m.scores_outside_top_five} of ${m.scores_ranked}`),
      ...m.rows.slice().reverse().map(r => el('details', { cls: 'review' },
        el('summary', {}, shortDay(r.day) + ' · ' + (r.hit ? 'Won' : 'Lost') + ' · ' + r.scores.map(dash).join(' and ')),
        el('p', {}, r.teams.join(' + ')),
        ...r.lines.map((x, i) => row('Line ' + (i + 1), x.map(dash).join(' + '))),
        row('Estimated chance', pc(r.estimate)),
        r.reason && row('Why it lost', r.words),
        r.ranks && row('Place of the real scores', r.ranks.join(' and '), `Chances ${r.chances.map(x => pc(x)).join(' and ')}. Together number ${r.joint_rank} of all score pairs.`))))];
  }
  /* Forward tests of the improvement ideas: replays, never counted as live wins. */
  function testsPanel(t) {
    if (!t) return [];
    const row = (name, value, note) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value, note && el('small', { cls: 'block' }, note)));
    return [el('section', { cls: 'card panel', style: 'overflow-wrap:anywhere' }, el('h2', {}, 'Improvement tests'),
      el('p', {}, `${t.games.toLocaleString('en-AU')} settled matches over ${plural(t.days, 'day')}. Each day is tested with settings learned from earlier days only. These are replays, not live wins.`),
      el('details', { cls: 'review' }, el('summary', {}, 'Score ideas'),
        ...t.ideas.filter(r => r.games).map(r => row(r.name, r.strict_low > 0 ? 'Better' : r.high < 0 ? 'Worse' : 'Not proven', `${r.games.toLocaleString('en-AU')} matches`))),
      el('details', { cls: 'review' }, el('summary', {}, 'Ways of choosing the pair'),
        ...t.policies.map(p => row(p.name, `${p.hits} of ${p.count}`, p.count ? `${p.expected.toFixed(1)} expected · likely range ${pc(p.range[0])} to ${pc(p.range[1])}` : 'No double'))))];
  }
  function agentsPage() {
    const c = data.agents || { agents: [] }, api = c.api, res = c.research, dep = c.deployment;
    const fit = c.fit, study = c.pair_study, trials = c.trials;
    const miss = { both_scores_missing: 'Neither final score appeared', first_leg_score_missing: 'First score missing',
      second_leg_score_missing: 'Second score missing', both_scores_present_not_on_one_line: 'Scores on different lines' };
    const title = [el('h1', { cls: 'long' }, 'Agents'), el('div', { cls: 'sub' }, c.available ? `Last pass ${ago(c.last_tick)}. Sydney time.` : 'The agents have not run yet.')];
    const panel = (name, ...kids) => el('section', { cls: 'card panel' }, el('h2', {}, name), ...kids);
    const row = (name, value, note) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value, note && el('small', { cls: 'block' }, note)));
    if (!c.available) return [...title, ...c.agents.map(a => el('section', { cls: 'card panel agent' }, el('div', { cls: 'agenthead' }, el('h2', {}, a.name), el('span', { cls: 'state offline' }, STATUS.offline))))];
    return [...title,
      c.independent && el('p', {}, 'Independent workers · Times show the latest saved checks.'),
      c.comparison && panel('Official and shadow comparison',
        el('p', {}, 'Only the primary model makes official picks. Both models use the same matches and cutoff.'),
        ...c.comparison.map(s => row(s.track === 'official' ? 'Official pair' : 'Additional pair',
          s.verified ? `${s.primary} primary wins · ${s.shadow} shadow wins` : 'Awaiting verified pairs',
          `${s.verified} verified · ${s.pending} pending · ${s.invalid} invalid`)),
        el('small', {}, 'Previews are excluded. Both regulation scores must be verified. Promotion requires your review.')),
      ...fiveStudy(),
      el('div', { cls: 'side-grid' }, c.agents.map(agentCard)),
      matchResearch(c.matches, 'Match research'),
      ...missPanel(c.misses),
      ...latePanel(c.unofficial),
      ...testsPanel(c.tests),
      study && !c.misses && panel('Why the daily five won or missed',
        row('Official series', `${study.official.wins} wins from ${study.official.verified} settled`),
        ...study.recent.slice().reverse().map(r => row(shortDay(r.day), r.scores.join(' & '), r.hit ? 'Won' : miss[r.reason]))),
      fit && panel('Score research',
        row('Eligible games', String(fit.games)),
        row('Tested on later dates', `${fit.validation_games} games over ${plural(fit.validation_days, 'day')}`),
        fit.gain != null && row('Log loss improvement', Number(fit.gain).toFixed(5), 'Positive values favour the new method.'),
        el('p', {}, fit.status === 'keep_baseline' ? 'Tests did not justify a new trial.' :
          fit.status === 'collecting' ? 'Collecting verified results.' : 'Ready for independent review.'),
        c.trial_status && row('Five-line trial', c.trial_status),
        trials && row('Trial wins', `${trials.wins} of ${trials.verified}`, `${trials.official_wins} official wins on the same days`),
        el('small', {}, 'Earlier results are used for testing. Only new picks locked before kick-off count as trials.')),

      panel('Open problems', ...(c.issues.length ? c.issues.map(i => el('p', { cls: i.level === 'fail' ? 'agentbad' : '' }, i.text, el('small', { cls: 'block' }, `With ${agentName(i.owner)} since ${clock(i.first_seen)}`))) : [el('p', {}, 'None found.')])),
      c.messages.length > 0 && panel('Asked between agents', ...c.messages.map(m => el('p', {}, el('b', {}, `${agentName(m.from)} asked ${agentName(m.to)}`), ` about ${m.about}. `, m.outcome === 'done' ? m.answer : `Not done: ${m.answer}`, el('small', { cls: 'block' }, clock(m.at))))),
      res && panel('Model check on unseen games', el('p', {}, `The live model is ${res.verdict} bookmaker prices on ${res.games} games over ${plural(res.days, 'day')}. The penalty measures how far off the stated chances were; lower is better.`),
        ...res.rows.map(r => row(r.name, `${r.top} exact, ${r.wdl} results`, `penalty ${r.log_loss.toFixed(3)}`))),
      panel('Verified improvements', ...(c.improvements.length ? c.improvements.map(r => el('p', {}, r.why)) : [el('p', {}, 'None proven yet. A change counts only after a separate check on at least 1,000 unseen games and 28 days.')])),
      panel('Service', api && row('API-Football today', `${api.used} of ${api.limit}`, `requests used at ${clock(api.as_of)}`),
        row('Website code', c.newest_code == null ? 'Not checked' : c.newest_code ? 'Newest version' : 'Older version running'),
        dep && row('Website host', dep.host === 'down' ? 'Down' : 'Answering'))];
  }
  function agentsButton() {
    const list = (data.agents || {}).agents || [], bad = list.filter(a => ['offline', 'failed', 'unavailable'].includes(a.status)).length;
    return link('Agents', !(data.agents || {}).available ? 'Not started yet' : bad ? `${bad} of ${list.length} need attention` : `${list.length} active · ${plural((data.agents.issues || []).length, 'open issue')}`, () => go('agents'));
  }

  function freshness() {
    if (!data || data.error) return null;
    const format = value => value ? new Date(value).toLocaleString('en-AU', {
      timeZone: ZONE, day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit'
    }) : 'Not yet available';
    const clock = value => new Date(value).toLocaleTimeString('en-AU', { timeZone: ZONE, hour: 'numeric', minute: '2-digit', second: '2-digit' });
    const trouble = { no_key: 'Live scores are off: this website has no API-Football key', allowance: 'Live scores paused: today\'s API-Football allowance is nearly used',
      provider: 'Live scores delayed: API-Football is not answering' }[(data.live || {}).problem];
    const status = data.source_stale ? 'Update delayed · showing last saved scores'
      : data.source_checked_at ? 'Checked for updates: ' + clock(data.source_checked_at)
      : 'Showing bundled results · checking for updates';
    const playing = data.games.filter(g => g.live && !g.live.finished && g.state !== 'done').length;
    return el('div', { cls: 'top' }, el('div', {}, state.page === 'home' && el('div', { cls: 'brand-inline' }, el('span', { cls: 'mark' }, 'Z'), 'ZicZac Predict AI'),
      el('p', { cls: 'meta', role: 'status' }, status, ' · Latest verified result: ', el('b', {}, format(data.latest_verified_at)), ' · Sydney time'),
      trouble && el('p', { cls: 'meta warnline', role: 'status' }, trouble)),
      data.source_stale ? el('span', { cls: 'live late' }, 'Delayed') : playing ? el('span', { cls: 'live' }, el('i'), playing + ' live') : null);
  }

  /* The check time and the live badge, without redrawing what is being read. */
  function head() {
    const old = $('main').querySelector('.page > .top'), fresh = freshness();
    if (old && fresh) old.replaceWith(fresh);
  }
  const playing = g => g.state === 'live' && Date.now() - Date.parse(g.ko) < 125 * 60000;   // kicked off, no live score received
  /* Every game being played now, the official double first. */
  function liveNow() {
    const mine = new Set(data.doubles.filter(d => d.locked).flatMap(d => d.games.map(g => g.id)));
    const rows = new Map();
    for (const g of [...data.games, ...(data.highlight_games || [])]) if (g.live && g.state === 'live' && g.top) rows.set(g.id, g);
    for (const d of data.doubles) d.games.forEach((g, i) => { if (g.live && !d.finals[i] && !rows.has(g.id)) rows.set(g.id, { ...g, state: 'live', only: true }); });
    const list = [...rows.values()].sort((a, b) => mine.has(b.id) - mine.has(a.id) || a.live.finished - b.live.finished || (b.big || 0) - (a.big || 0) || Date.parse(a.ko) - Date.parse(b.ko));
    if (!list.length) return null;
    return el('section', { cls: 'livenow' }, el('h2', {}, el('i', { cls: 'dot' }), 'Live now'),
      el('div', { cls: 'liverail' }, list.slice(0, 6).map(g => g.only ? el('div', { cls: 'card match' }, teams(g.home, g.away), el('small', { cls: 'league' }, 'Exact 5 doubles'), liveEnd(g)) : matchRow(g))),
      list.length > 6 && link(`All ${list.length} live and just finished games`, null, () => go('matches')));
  }

  /* ---------- pages */
  const pages = {
    home() {
      const pick = data.pick, dbl = doubleOf(), next = pick && gameOf(pick);
      const count = gamesOn(data.focus).length;
      const tile = (page, name, note, pic) => el('button', { cls: 'tile', on: () => page === 'score' && pick ? openScore(pick, 'single') : go(page) },
        el('span', { cls: 'pic' }, pic), el('span', { cls: 'text' }, el('span', { cls: 'num name' }, name), el('small', {}, note)));
      const pair = dbl && dbl.lines.length ? [chip(dash(dbl.lines[0][0])), '+', chip(dash(dbl.lines[0][2]))] : [chip('–'), '+', chip('–')];
      return [
        ticker(), liveNow(),
        el('div', { cls: 'hero' }, motion.stadium(), el('div', { cls: 'lead' }, el('h1', {}, 'Pick your prediction'), el('div', { cls: 'sub' }, `${longDay(data.focus)} · ${plural(count, 'game')}`)), motion.ballBox()),
        el('div', { cls: 'tiles' },
          tile('score', '1 game', 'Correct score', pick ? [chip(dash(pick.top[0][0])), num(pct(pick.top[0][1]), 'name')] : [chip('–')]),
          tile('five', '5 doubles', dbl ? (dbl.lines.length ? doubleLabel(dbl) : dbl.note) : 'Coming soon', pair),
          tile('wdl', 'Win / Draw / Loss', 'Match result', [chip('W', 'on'), chip('D', 'soft'), chip('L', 'soft')])),
        el('div', { cls: 'desk' }, realResults(),
          el('div', { cls: 'stack' }, archiveButton(), nextKickoff(),
            link('All prediction highlights', plural(bars().length, 'finished match') + ' · Win / Draw / Loss', () => go('highlights', { hpage: 0 })),
            next && el('button', { cls: 'card row', on: () => openScore(next, 'single') }, el('span', { cls: 'grow' }, teams(next.home, next.away), next.live && next.state !== 'done'
              ? el('small', { cls: 'livetag' }, el('i', { cls: 'dot' }), liveText(next.live))
              : el('small', {}, `1 game pick · ${onDay(next.day, { weekday: 'short' })}`)), num(time(next.ko), 'time')))),
        el('div', { cls: 'links' },
        link('V70 Testing Engine', 'Scores from Bet365 prices, one test card a day', () => window.open('https://ziczacscorepredict-ai.streamlit.app/?view=v70', '_blank', 'noopener')),
        link('V69 Testing Engine', 'Football results only, one test card a day', () => window.open('https://ziczacscorepredict-ai.streamlit.app/?view=v69', '_blank', 'noopener')),
        link('V68 Testing Engine', 'V65, V66 and V67 compared and combined, one test pick a day', () => window.open('https://ziczacscorepredict-ai.streamlit.app/?view=v68', '_blank', 'noopener')),
        link('V67 Testing Engine', 'Football and bookmakers, one test pick a day', () => window.open('https://ziczacscorepredict-ai.streamlit.app/?view=v67', '_blank', 'noopener')),
        link('V66 + Bookmakers', 'Price-assisted scores and evidence', () => window.open('https://ziczacscorepredict-ai.streamlit.app/?view=v66&section=books', '_blank', 'noopener')),
        link('Compare the models', 'V65, V66 and V66 + Bookmakers on real results', () => window.open('https://ziczacscorepredict-ai.streamlit.app/?view=v66&section=accuracy', '_blank', 'noopener')),
        link('V66 workers', 'Latest checks and schedules', () => window.open('https://ziczacscorepredict-ai.streamlit.app/?view=v66&section=agents', '_blank', 'noopener')),
        link('V66 Independent', 'Shadow scores, results and comparison', () => window.open('https://ziczacscorepredict-ai.streamlit.app/?view=v66', '_blank', 'noopener')),
        agentsButton(),
        link('How it works', 'What goes into each score, and how every pick is checked', () => go('how'))),
      ];
    },

    agents: () => agentsPage(),

    /* How the scores are made (owner, 21 Dec 2026). Only what the code really does. */
    how() {
      const card = (title, text) => el('section', { cls: 'card panel' }, el('h2', {}, title), el('p', {}, text));
      return [
        el('h1', {}, 'How it works'),
        el('div', { cls: 'sub' }, 'Many data signals. One chance for every score. Every pick tracked.'),
        el('div', { cls: 'side-grid' }, card('Team strength', 'Every team has a strength rating built from its past results, updated after each game. Beating a stronger side counts for more. Teams are also compared through the opponents they have both played and opponents of a similar strength.'),
        card('Form at home and away', 'Recent results carry more weight than old ones, and home and away games are counted separately, because many teams play very differently on the road.'),
        card('Head-to-head and goals', 'Past meetings between the two teams, each side\u2019s goals for and against, and measured expected goals where the data provider has them.'),
        card('Line-ups and injuries', 'Injury and suspension lists and the confirmed starting line-ups. The daily double uses confirmed line-ups when available and discounts uncertain team news.'),
        card('Bookmaker prices', 'Correct-score prices from several bookmakers. A price list counts only if it is recent, and at least three are needed before a pair can be picked.'),
        card('Chance, not confidence', 'Every line shows its estimated chance of coming in. The five-line total is the chance that one of the five comes in. Most exact-score bets lose.'),
        card('Full transparency', 'Every pick is locked before kick-off with a fingerprint, and graded against the verified 90-minute score. Wins and losses stay on the records page, and a pick is never changed after the result.'),
        card('Always current', 'Prices, line-ups and team news are checked again every few minutes, and the models are tested only on days they have not seen.')),
        link('Every locked result', null, () => go('archive')),
      ];
    },

    highlights() {
      const entries = bars(), size = 20, at = Math.min(state.hpage || 0, Math.max(0, Math.ceil(entries.length / size) - 1));
      return [
        el('h1', { cls: 'long' }, 'Prediction highlights'),
        el('div', { cls: 'sub' }, plural(entries.length, 'finished match') + ' · Sydney time'),
        ratePanel(),
        !entries.length && none('No verified finished matches yet.'),
        entries.length > 0 && el('div', { cls: 'match-grid' }, entries.slice(at * size, (at + 1) * size).map(item =>
          el('div', { cls: 'card outcome-history' },
            el('div', { cls: 'ohead' },
              el('small', {}, shortDay(item.day) + ' · ' + time(item.ko)),
              el('b', { cls: outcomeColor(item.outcome) }, outcomeLabel(item.outcome))),
            el('b', {}, item.home + ' v ' + item.away),
            el('div', {}, 'Predicted: ' + outcomeLabel(item.outcome_pick) + ' · Final: ' + dash(item.final)),
            el('div', {}, 'Win / Draw / Loss: ', resultTag(item.correct)),
            el('div', {}, 'Exact score: ', resultTag(item.won), ' · Predicted ', dash(item.top[0][0]))))),
        entries.length > size && el('div', { cls: 'pager' },
          el('button', { cls: 'round', disabled: at === 0 && 'disabled', 'aria-label': 'Previous highlights', on: () => go('highlights', { hpage: at - 1 }) }, icon('left',22)),
          el('span', {}, `${at * size + 1} to ${Math.min(entries.length,(at + 1) * size)} of ${entries.length}`),
          el('button', { cls: 'round', disabled: (at + 1) * size >= entries.length && 'disabled', 'aria-label': 'Next highlights', on: () => go('highlights', { hpage: at + 1 }) }, icon('right',22))),
      ];
    },

    matches() {
      const list = filtered(), size = 24, at = Math.min(state.list, Math.max(0, Math.ceil(list.length / size) - 1));
      return [
        el('h1', {}, 'Matches'), dayStrip(), chips(),
        list.length ? el('div', { cls: 'match-grid' }, list.slice(at * size, (at + 1) * size).map(matchRow)) : noGames(),
        pager(list.length, size),
      ];
    },

    finished: () => finishedPage(),

    score() {
      const today = data.today || data.focus;
      const exact = verifiedScores(false), daily = verifiedScores(true);
      const days = [...new Set([today, ...data.days.filter(d => d >= today), ...exact.map(g => g.day),
        ...daily.map(g => g.day), ...data.games.filter(g => g.state !== 'void').map(g => g.day),
        ...(data.pick ? [data.pick.day] : [])])].sort();
      const day = days.includes(state.scoreDay) ? state.scoreDay : today;
      // A live match from yesterday can still be opened directly from Matches.
      const ongoing = state.scope === 'fixture' && gamesOn(day).find(g => g.id === state.game && g.state === 'live');
      const past = day < today && !ongoing;
      const header = [modes('score'), predictionHeading('score', 'Correct score', past ? day : ''),
        predictionCalendar(days, day, today, '1 game dates', d => set(scoreDate(d)))];
      const pick = past ? daily.find(g => g.day === day) : data.pick?.day === day ? data.pick
        : (data.picks || []).find(p => p.day === day && p.status !== 'void');
      const games = past ? exact.filter(g => g.day === day) : gamesOn(day).filter(g => g.state !== 'void');
      const single = pick && { ...gameOf(pick), pick: true };
      let all;
      if (past) {
        const names = leagues(games);
        const league = names.length > 2 && names.includes(state.scoreLeague) ? state.scoreLeague : 'All';
        const list = league === 'All' ? games : games.filter(g => g.league === league);
        all = state.scope === 'single' ? (single ? [single] : []) : list;
        if (!all.some(g => g.id === state.game)) return [
          ...header, ...scoreHistory(day, single, names, league, list),
        ];
        header.push(el('button', { cls: 'history-link back-results', on: () => set({ game: null }) },
          icon('left', 18), 'All results for ' + shortDay(day)));
      } else {
        // Lead with the daily pick, followed by the other games on this date.
        all = single ? [single, ...games.filter(g => g.id !== single.id)] : games;
      }
      if (!all.length) return [...header, none('The next scores come out about a day before kick-off.')];
      const at = Math.max(0, all.findIndex(g => g.id === state.game)), g = all[at];
      const step = (by, name, label) => el('button', { cls: 'round', 'aria-label': label, on: () => set({ game: all[(at + by + all.length) % all.length].id, scope: past ? 'exact' : null }) }, icon(name, 22, 2.600));
      const top = g.top.slice(0, 7), rest = 100 - top.reduce((sum, x) => sum + x[1], 0);
      const label = g.state === 'void' ? 'Void' : g.state === 'done' ? 'Finished' : g.live ? (g.live.finished ? 'Full time · awaiting verified result' : `Live · ${g.live.label}`) : g.state === 'live' ? (playing(g) ? 'Being played · no live score received' : 'Awaiting verified result') : g.locked ? 'Locked' : g.pick ? '1 game preview' : 'Upcoming preview';
      const locked = g.state === 'done' || g.state === 'void' || g.locked || g.state === 'live';
      const board = el('section', { cls: 'card panel' },
        el('div', { cls: 'row headline' }, el('span', { cls: 'grow' }, el('b', { cls: 'h' }, `${g.home} v ${g.away}`), el('small', {}, `AI top pick ${dash(top[0][0])} · ${pct(top[0][1])} chance`, g.league && ` · ${g.league}`)),
          el('span', { cls: 'tag' }, `${onDay(g.day, { weekday: 'short' })} ${time(g.ko)}`)),
        picker(g, top),
        el('div', { cls: 'status' + (locked ? ' on' : '') }, locked && g.state !== 'void' && icon('tick', 20, 3), locked ? label : label + ' · not locked yet'));
      if (g.state === 'done' && g.won) motion.cheer(board, 'game-' + g.id);
      return [
        ...header,
        g.live && g.state !== 'done' && livePanel(g, top),
        g.corrected_from && g.state === 'done' && el('div', { cls: 'sub' },
          `Result corrected by the provider: now ${dash(g.final)} (first shown as ${dash(g.corrected_from)}). Graded on ${dash(g.final)}.`),
        g.state === 'done' && el('div', { cls: 'card panel fulltime' }, flaps(g.final),
          el('div', { cls: 'grow' }, el('h2', {}, 'Full time'),
            el('div', {}, g.pick ? 'Daily pick · 7 scores · ' : 'Predicted ' + dash(top[0][0]) + ' · Exact score · ',
              g.won != null && el('b', { cls: g.won ? 'good' : 'bad' }, g.won ? 'HIT' : 'MISS')),
            correctOutcome(g) !== null && el('div', {}, 'Win / Draw / Loss: ', resultTag(correctOutcome(g))))),
        el('div', { cls: 'side-grid' }, board,
          el('div', { cls: 'card panel' }, el('h2', {}, 'Most likely scores', g.pick && el('small', {}, `${top.reduce((sum, x) => sum + x[1], 0).toFixed(0)}% one of these ${top.length}`)),
            el('div', { cls: 'grid8' }, top.map(([s, p], i) => el('button', { cls: 'opt' + (i ? '' : ' y'), 'data-score': s, 'aria-label': `Show ${dash(s)}, ${pct(p)}`, on: () => showScore(s) }, num(dash(s)), pct(p))), el('div', { cls: 'opt word' }, num('Other'), pct(Math.max(0, rest)))),
            g.hda && el('h2', {}, 'Who wins'), g.hda && split(g))),
        all.length > 1 && el('div', { cls: 'pager' }, step(-1, 'left', 'Previous game'), el('span', {}, `Game ${at + 1} of ${all.length}`), step(1, 'right', 'Next game')),
      ];
    },

    archive: () => archivePage(),
    efive: () => efivePage(),
    methods: () => methodsPage(),
    five: () => [...doublesPage(5), ...fiveStudy()],
    ten: () => doublesPage(10),

    wdl() {
      const today = data.today || data.focus;
      const days = [...new Set([today, ...data.days.filter(d => d >= today), ...bars().map(g => g.day)])].sort();
      const day = days.includes(state.wdlDay) ? state.wdlDay : today;
      const past = day < today;
      const games = past ? bars().filter(g => g.day === day) : gamesOn(day).filter(g => g.hda);
      const names = leagues(games);
      const league = names.length > 2 && names.includes(state.wdlLeague) ? state.wdlLeague : 'All';
      const list = league === 'All' ? games : games.filter(g => g.league === league);
      const size = 24, at = Math.min(state.wdlList || 0, Math.max(0, Math.ceil(list.length / size) - 1));
      const hits = list.filter(g => g.correct).length;
      const summary = past ? `${plural(list.length, 'finished match')} · ${plural(hits, 'hit')} · ${plural(list.length - hits, 'miss')}`
        : 'Yellow is the pick';
      return [
        modes('wdl'), predictionHeading('wdl', 'Win, draw or lose', past ? day : ''),
        el('div', { cls: 'sub', role: 'status' }, `${shortDay(day)} · ${summary}`),
        predictionCalendar(days, day, today, 'Win/draw dates', wdlDay => set({ wdlDay, wdlLeague: 'All', wdlList: 0 })),
        chips(names, league, wdlLeague => set({ wdlLeague, wdlList: 0 })),
        list.length ? el('div', { cls: 'match-grid' }, list.slice(at * size, (at + 1) * size).map(winRow))
          : past ? none('No verified results for this date.') : none('Scores come out about a day before kick-off.'),
        pager(list.length, size, 'wdlList'),
      ];
    },
  };

  function predictionHeading(mode, title, resultDay = '') {
    return el('div', { cls: 'prediction-heading' }, el('h1', {}, title),
      el('button', { cls: 'history-link', on: () => go('finished', {
        resultMode: mode, resultDay, resultLeague: '', resultPage: 0,
      }) }, icon('matches', 18), 'Finished matches'));
  }

  const outcomeTeam = (g, key) => ({ win: g.home, draw: 'Draw', loss: g.away })[key];
  function finishedCard(g, hit, wdl, daily, open) {
    return el(open ? 'button' : 'article', { cls: 'card result-card', on: open },
      el('div', { cls: 'row' }, el('small', { cls: 'grow' }, [shortDay(g.day), time(g.ko), g.league].filter(Boolean).join(' · ')),
        el('b', { cls: hit ? 'good' : 'bad' }, hit ? 'HIT' : 'MISS')),
      el('div', { cls: 'row' }, el('h2', { cls: 'grow' }, teams(g.home, g.away)),
        el('span', { cls: 'end' }, chip(dash(g.final)), 'FT')),
      daily ? el('div', { cls: 'picked-lines' }, g.top.map(([score]) =>
        el('span', { cls: score === g.final ? 'tag gold' : 'tag' }, dash(score))))
        : el('div', { cls: 'result-pick' }, 'Predicted ', el('b', {}, wdl ? outcomeTeam(g, g.outcome_pick) : dash(g.top[0][0])),
          wdl && [' · Result ', el('b', {}, outcomeTeam(g, g.outcome))]),
      g.corrected_from && el('small', {}, 'Corrected from ', dash(g.corrected_from)),
      open && el('small', { cls: 'score-detail' }, 'View probabilities', icon('right', 16)));
  }

  function verifiedScores(daily) {
    const rows = daily ? (data.results || []).filter(p => p.status === 'verified') : data.highlight_games || data.games;
    return rows.filter(g => g.locked && typeof g.won === 'boolean' &&
      (daily ? /^\d+-\d+$/.test(g.final || '') : actualOutcome(g)));
  }

  function scoreHistory(day, single, names, league, list) {
    const size = 20, at = Math.min(state.scoreList || 0, Math.max(0, Math.ceil(list.length / size) - 1));
    const hits = list.filter(g => g.won).length;
    const card = (g, daily) => finishedCard(g, g.won, false, daily,
      () => set({ game: g.id, scope: daily ? 'single' : 'exact' }));
    return [
      single && el('h2', {}, 'Daily pick · 7 scores'), single && card(single, true),
      el('h2', {}, 'Top exact score'),
      el('div', { cls: 'sub', role: 'status' }, `${shortDay(day)} · ${plural(list.length, 'finished match')} · ${plural(hits, 'hit')} · ${plural(list.length - hits, 'miss')}`),
      chips(names, league, scoreLeague => set({ scoreLeague, scoreList: 0 })),
      list.length ? el('div', { cls: 'match-grid' }, list.slice(at * size, (at + 1) * size).map(g => card(g, false)))
        : none('No verified exact scores for this date.'),
      pager(list.length, size, 'scoreList'),
    ];
  }

  /* Keep the daily seven-score grade separate from the top score for the same fixture. */
  function finishedPage() {
    const wdl = state.resultMode === 'wdl', daily = state.resultMode === 'single';
    const mode = wdl ? 'wdl' : 'score';
    // These archives are already newest first, including dates outside the match calendar.
    const hit = g => wdl ? g.correct : g.won;
    const rows = wdl ? bars().filter(g => g.locked && actualOutcome(g) && typeof g.correct === 'boolean')
      : daily ? verifiedScores(true).map(gameOf) : verifiedScores(false);
    const days = [...new Set(rows.map(g => g.day))];
    const day = days.includes(state.resultDay) ? state.resultDay : '';
    const dated = day ? rows.filter(g => g.day === day) : rows;
    const leagues = [...new Set(dated.map(g => g.league).filter(Boolean))].sort();
    const league = leagues.includes(state.resultLeague) ? state.resultLeague : '';
    const list = league ? dated.filter(g => g.league === league) : dated;
    const size = 20, at = Math.min(state.resultPage || 0, Math.max(0, Math.ceil(list.length / size) - 1));
    const wins = list.filter(hit).length;
    const select = (label, values, current, format, change) => {
      const box = el('select', { 'aria-label': label }, el('option', { value: '' }, label),
        values.map(value => el('option', { value, selected: value === current }, format(value))));
      box.addEventListener('change', () => set({ ...change(box.value), resultPage: 0 }));
      return box;
    };
    return [
      modes(mode),
      el('div', { cls: 'prediction-heading' }, el('h1', { cls: 'long' }, 'Finished matches'),
        el('button', { cls: 'history-link', on: () => go(mode) }, icon('left', 18), 'Predictions')),
      !wdl && el('div', { cls: 'result-tabs', role: 'group', 'aria-label': 'Score prediction' },
        [['score', 'Top exact score'], ['single', 'Daily pick · 7 scores']].map(([value, label]) =>
          el('button', { 'aria-pressed': String(state.resultMode === value),
            on: () => set({ resultMode: value, resultDay: '', resultLeague: '', resultPage: 0 }) }, label))),
      rows.length > 0 && el('div', { cls: 'result-filters' },
        select('All dates', days, day, d => onDay(d, { day: 'numeric', month: 'short', year: 'numeric' }),
          resultDay => ({ resultDay, resultLeague: '' })),
        leagues.length > 0 && select('All leagues', leagues, league, name => name, resultLeague => ({ resultLeague }))),
      list.length ? el('div', { cls: 'sub', role: 'status' },
        `${plural(list.length, 'match')} · ${plural(wins, 'hit')} · ${plural(list.length - wins, 'miss')} · Sydney time`)
        : none('No verified finished matches yet.'),
      list.length > 0 && el('div', { cls: 'match-grid' }, list.slice(at * size, (at + 1) * size).map(g => finishedCard(g, hit(g), wdl, daily))),
      pager(list.length, size, 'resultPage'),
    ];
  }

  /* The score board of one match. The steps only look up a chance; they never change or save a pick. */
  let showScore = () => {};
  function picker(g, top) {
    const now = top[0][0].split('-').map(Number), chance = new Map(top), tiles = [];
    const read = el('div', { cls: 'readout', 'aria-live': 'polite' });
    const say = () => {
      const s = now.join('-'), p = chance.get(s);
      read.replaceChildren(el('b', {}, dash(s)), p === undefined ? ` is outside the ${top.length} likeliest scores` : ` · ${pct(p)} chance${s === top[0][0] ? ' · AI pick' : ''}`);
      document.querySelectorAll('[data-score]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.score === s)));
    };
    const turnTo = (i, value) => {
      if (now[i] === value) return;
      now[i] = value; const t = tiles[i];
      if (motion.still) t.textContent = value;
      else { t.classList.remove('flip'); void t.offsetWidth; t.classList.add('flip'); setTimeout(() => { t.textContent = now[i]; }, 90); }
      say();
    };
    showScore = s => { s.split('-').forEach((n, i) => turnTo(i, +n)); read.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); };
    const side = (i, name) => {
      const by = (d, sign, word) => el('button', { 'aria-label': `${word} goal for ${name}`, on: () => turnTo(i, Math.max(0, Math.min(9, now[i] + d))) }, sign);
      tiles[i] = el('span', { cls: 'big num' }, String(now[i]));
      return el('div', { cls: 'stepper' }, kit(name, i === 1), el('div', { cls: 'set' }, by(1, '+', 'One more'), tiles[i], by(-1, '−', 'One less')));
    };
    const box = el('div', {}, el('div', { cls: 'picker' }, side(0, g.home), num(':', 'colon'), side(1, g.away)), read);
    say(); return box;
  }

  function matchRow(g) {
    const over = g.state === 'done', live = g.live && !over;
    const [pick, chance] = g.top[0];
    return el('button', { cls: 'card match', on: () => openScore(g) }, teams(g.home, g.away),
      el('span', { cls: 'pick' }, el('small', {}, 'AI pick '), num(dash(pick)), el('small', {}, sep(), pct(chance)), !over && bar(chance, 'thin')),
      state.league === 'All' && g.league && el('small', { cls: 'league' }, sep(), g.league),
      over ? el('span', { cls: 'end' }, chip(dash(g.final), g.won ? 'won' : 'lost'), el('b', { cls: g.won ? 'good' : 'bad' }, g.won ? 'HIT' : 'LOSS'))
        : live ? liveEnd(g)
        : g.state === 'void' ? el('span', { cls: 'end' }, el('span', { cls: 'tag' }, 'Void'))
        : el('span', { cls: 'end' }, num(time(g.ko), 'time'), g.state === 'live' && el('small', {}, playing(g) ? 'being played' : 'awaiting result')));
  }
  const liveEnd = g => el('span', { cls: 'end livetag' }, el('span', { cls: 'num chip hotlive', 'data-v': 'live-' + g.id }, dash(g.live.score)), el('b', {}, el('i', { cls: 'dot' }), g.live.finished ? 'FT' : g.live.label));
  function outcomeIndex(g) {
    // A locked pick can be unique even when the displayed percentages tie.
    const pick = ['win', 'draw', 'loss'].indexOf(g.outcome_pick);
    return pick >= 0 ? pick : g.hda.indexOf(Math.max(...g.hda));
  }
  function winRow(g) {
    if (!g.hda) return finishedCard(g, g.correct, true, false);
    const best = outcomeIndex(g);
    const hit = g.correct ?? correctOutcome(g);
    return el('div', { cls: 'card wrow' }, el('div', { cls: 'row' }, teams(g.home, g.away), g.live && g.state !== 'done' ? el('small', { cls: 'livetag' }, el('i', { cls: 'dot' }), `${dash(g.live.score)} · ${g.live.label}`) : num(g.state === 'done' ? dash(g.final) : time(g.ko), 'time')),
      el('div', { cls: 'three' }, [g.home, 'Draw', g.away].map((name, i) => el('div', { cls: i === best && 'y' }, el('em', {}, name), el('b', { cls: 'num' }, g.hda[i] + '%'), bar(g.hda[i], 'thin')))),
      g.state === 'done' && el('small', { cls: 'note' }, 'Full time ', dash(g.final),
        hit != null && [' · Predicted ', outcomeTeam(g, g.outcome_pick), ' · Result ', outcomeTeam(g, actualOutcome(g)), ' · ',
          el('b', { cls: hit ? 'good' : 'bad' }, hit ? 'HIT' : 'MISS')],
        g.corrected_from && ' · Corrected from ' + dash(g.corrected_from)));
  }
  /* Live, unofficial score of a game being played; the pick counts only when the result is verified. */
  function livePanel(g, top) {
    const L = g.live, picks = g.pick ? top.map(x => x[0]) : [top[0][0]];
    const possible = picks.filter(s => { const [ph, pa] = s.split('-').map(Number), [lh, la] = L.score.split('-').map(Number); return ph >= lh && pa >= la; });
    const verdict = g.pick ? (possible.length ? `${possible.length} of ${picks.length} picked scores still possible` : 'None of the picked scores can happen now')
      : (possible.length ? `Pick ${dash(top[0][0])} still possible` : `Pick ${dash(top[0][0])} can no longer happen`);
    return el('div', { cls: 'card panel livepanel' },
      el('h2', {}, el('i', { cls: 'dot' }), L.finished ? 'Full time (unofficial)' : `Live · ${L.label}`),
      el('div', {}, el('span', { cls: 'num livescore', 'data-v': 'live-' + g.id }, dash(L.score))),
      el('div', {}, verdict),
      el('small', {}, 'Live score from API-Football, updated every 15 to 20 seconds. The prediction is graded only on the verified final.'));
  }
  function split(g) {
    const best = outcomeIndex(g);
    return el('div', { cls: 'split' }, ['Home', 'Draw', 'Away'].map((name, i) => el('span', { cls: i === best && 'y', style: `flex:${g.hda[i]} 1 0` }, `${name} ${g.hda[i]}%`)));
  }
  const archiveButton = () => link('All prediction records', 'Official and research results', () => go('archive'));
  function archivePage() {
    const a = data.prediction_archive || {rows:[], summaries:[]};
    const kinds = ['All', ...new Set(a.rows.map(r => r.kind))];
    const models = ['All', ...new Set([...a.rows, ...(a.older_summaries || [])].map(r => r.model))].sort((x,y) => x === 'All' ? -1 : y === 'All' ? 1 : x.localeCompare(y));
    const kind = kinds.includes(state.akind) ? state.akind : 'All';
    const model = models.includes(state.amodel) ? state.amodel : 'All';
    const records = a.rows.filter(r => (kind === 'All' || r.kind === kind) && (model === 'All' || r.model === model));
    const summaries = [...a.summaries, ...(a.older_summaries || [])].filter(r => (kind === 'All' || r.kind === kind) && (model === 'All' || r.model === model));
    const size = 10, at = Math.min(state.apage || 0, Math.max(0, Math.ceil(records.length / size)-1));
    const filter = (label, options, selected, key) => {
      const select = el('select', {'aria-label':label},
        options.map(x=>el('option',{value:x,selected:x===selected?'selected':null},x)));
      select.addEventListener('change',()=>set({[key]:select.value,apage:0}));
      return el('label',{cls:'field'},label,select);
    };
    return [el('h1', { cls: 'long' },'All prediction records'),
      el('div',{cls:'sub'},'Saved results · Sydney dates · research is not the official daily pick'),
      link('Back to daily doubles', null, () => go('five')),
      ...(data.doubles || []).filter(d => d.review).slice(0,1).map(d => decisionBox(d, true)),
      el('div',{cls:'links'},
        el('button',{cls:'card nextup',on:()=>go('efive',{eview:'daily',epage:0})},el('b',{},'Exact Five history')),
        el('button',{cls:'card nextup',on:()=>go('methods',{msection:'All'})},el('b',{},'All methods'))),
      el('div',{cls:'card panel'},filter('Prediction type',kinds,kind,'akind'),filter('Model',models,model,'amodel'),
        el('small',{},'Only verified settled results count toward each separate hit rate.')),
      summaries.length>0&&el('div',{cls:'side-grid'},summaries.map(s=>el('div',{cls:'card panel'},
        el('b',{},s.model+' · '+s.kind),el('div',{},rateText(s.rate)+' · '+s.wins+' wins / '+s.losses+' losses'),
        el('small',{},(s.pending==null?'Pending count not reported':s.pending+' pending')+(s.void==null?'':' · '+s.void+' void')),
        s.recheck&&el('small',{},'Re-checked after the matches · not locked before kick-off · kept apart from real results'),
        s.summary_only&&el('small',{},'Published research summary'+(s.checked_at?' · report '+s.checked_at.slice(0,10):'')+' · separate cohort')))),
      !records.length && none(summaries.length?'Individual score rows are not available for this summary.':'No recorded results for this filter.'),
      records.length>0&&el('div',{cls:'side-grid'},records.slice(at*size,(at+1)*size).map(r=>{
        const status = r.recheck?(r.hit?'Would have won':'Would have lost'):r.hit===true?'Win':r.hit===false?'Loss':r.status==='void'?'Void':r.status==='locked'?'Locked before kickoff':'Awaiting verified result';
        const final = r.finals.join(' & ');
        const lines = el('details',{},el('summary',{},(r.recheck?'Re-check combinations (':'Original recorded combinations (')+r.line_count+')'),
          ...r.lines.map((line,i)=>el('div',{cls:'record'+(r.hit===true && line===final?' hit':'')},
            (i+1)+'. '+line+(r.hit===true&&line===final?' ✓':''))));
        return el('section',{cls:'card panel'},
          el('b',{},r.model+' · '+r.kind),el('small',{},' '+r.day+' · '+(r.recheck?'Re-checked after the match · not a locked prediction · not in any win rate':r.role_text||(r.official?'Daily-pair record':'Research record'))),
          r.note&&el('small',{},r.note),
          ...r.teams.map((t,i)=>el('div',{},t+(r.finals[i]?' — '+r.finals[i]:''))),
          el('b',{cls:r.hit===true?'good':r.hit===false?'bad':'quiet'},status),
          r.lines.length?lines:el('small',{},'Original combinations not available in this report.'));
      })),
      records.length>size&&el('div',{cls:'pager'},el('button',{cls:'round',disabled:at===0&&'disabled',on:()=>set({apage:at-1})},icon('left',22)),
        el('span',{},(at*size+1)+' to '+Math.min(records.length,(at+1)*size)+' of '+records.length),
        el('button',{cls:'round',disabled:(at+1)*size>=records.length&&'disabled',on:()=>set({apage:at+1})},icon('right',22)))];
  }
  /* ---------- Exact Five history and All methods (owner's records pages, read-only) */
  const yesNo = (hit, rank) => hit === true ? `Win, line ${rank}` : hit === false ? 'Loss' : null;
  function setResult(r) {
    if (r.status === 'quarantined') return ['Quarantined · not counted', 'warntext'];
    if (r.status === 'void') return ['Void · not counted', 'quiet'];
    if (r.status !== 'verified') {
      if (r.kickoffs?.length === 2 && r.kickoffs.every(ko => ko && new Date(ko) > new Date(data.now)))
        return ['Locked before kickoff', 'quiet'];
      if (r.reasons?.includes('missing_receipt')) return ['Rechecking the final with the provider', 'warntext'];
      if (r.reasons?.includes('no_regulation_final')) return ['Waiting for a regulation score', 'warntext'];
      return [(r.finals || []).filter(Boolean).length + ' of 2 finals verified', 'quiet'];
    }
    return r.five_hit ? [`Win, line ${r.five_rank}`, 'good'] : ['Loss', 'bad'];
  }
  /* Rows of the compact table, turned back into plain objects. */
  function tableRows(t) {
    if (!t || !t.rows) return [];
    return t.rows.map(x => {
      const o = {}; t.columns.forEach((c, i) => { o[c] = x[i]; });
      const [teams, finals] = t.pairs[o.pair];
      return { ...o, method: t.methods[o.method], teams, finals, lines: t.lines[o.lines], path: t.paths[o.path], day_label: o.day, compact: true };
    });
  }
  function historyRows(h) { return [...(h.rows || []), ...tableRows(h.table)].sort((a, b) => String(b.day || '').localeCompare(String(a.day || '')) || a.method.localeCompare(b.method)); }
  function source(h, r) {
    const href = r.source || (h.source_base + r.path);
    return el('a', { href, target: '_blank', rel: 'noopener' }, 'Source file');
  }
  function linesBox(r) {
    const final = (r.finals || []).join(' & ');
    return el('details', {}, el('summary', {}, `Frozen lines (${r.lines.length})`),
      ...r.lines.map((line, i) => el('div', { cls: 'record' + (r.status === 'verified' && line === final ? ' hit' : i === 5 ? ' sixth' : '') },
        `${i + 1}. ${line}${r.status === 'verified' && line === final ? ' ✓' : ''}`)));
  }
  function setCard(h, r) {
    const [text, color] = setResult(r);
    const why = r.miss_reason && (h.miss_labels || {})[r.miss_reason] || r.miss_reason;
    const prov = r.provenance;
    return el('section', { cls: 'card panel' },
      el('b', {}, r.method), el('small', {}, ` · ${r.day_label || r.day || ''} · ${(h.roles || {})[r.role] || (h.categories || {})[r.category] || ''}`),
      ...(r.teams || []).map((t, i) => el('div', {}, t + (r.finals && r.finals[i] ? ' — ' + r.finals[i] : ''))),
      el('b', { cls: color }, text),
      r.ten && r.status === 'verified' && el('small', { cls: 'block' }, 'Ten lines: ' + (yesNo(r.ten_hit, r.ten_rank) || '—')),
      why && r.status === 'verified' && !r.five_hit && el('small', { cls: 'block' }, why),
      r.coverage5 != null && el('small', { cls: 'block' }, `Model chance for the five lines: ${r.coverage5}%`),
      (r.warnings || []).length > 0 && el('small', { cls: 'block warntext' }, 'Notes: ' + r.warnings.join(', ')),
      (r.errors || []).length > 0 && el('small', { cls: 'block bad' }, 'Problems: ' + r.errors.join(', ')),
      linesBox(r),
      prov && el('details', {}, el('summary', {}, 'Evidence in the record'),
        el('small', { cls: 'block' }, `Model version ${prov.model_version || '—'} · selector ${prov.selector || '—'}`),
        prov.training_through && el('small', { cls: 'block' }, `Weights fitted through ${prov.training_through}`),
        prov.fitted_weights && el('small', { cls: 'block' }, 'Non-zero weights: ' + Object.entries(prov.fitted_weights).map(([k, v]) => `${k} ${v}`).join(', ')),
        ...(prov.legs || []).map((l, i) => el('small', { cls: 'block' },
          `Game ${i + 1}: ${l.fallback ? 'market prices only' : l.model || '—'} · ${l.bookmakers == null ? '—' : l.bookmakers} books · evidence ${l.evidence_age_minutes == null ? '—' : l.evidence_age_minutes + ' min'} before the lock`)),
        el('small', { cls: 'block' }, `Code hash: ${prov.code_hash}`)),
      source(h, r));
  }
  function csvText(h, rows) {
    const cols = ['day', 'category', 'method', 'teams', 'finals', 'lines', 'status', 'five_hit', 'five_rank', 'ten_hit', 'ten_rank', 'coverage5', 'source'];
    const cell = v => { const s = Array.isArray(v) ? v.join(' | ') : v == null ? '' : String(v); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
    return [cols.join(','), ...rows.filter(r => r.category !== 'private_manual')
      .map(r => cols.map(c => cell(c === 'source' ? (r.source || h.source_base + r.path) : r[c])).join(','))].join('\n');
  }
  function download(h, rows) {
    const blob = new Blob([csvText(h, rows)], { type: 'text/csv' });
    const a = el('a', { href: URL.createObjectURL(blob), download: 'exact-five-history.csv' });
    document.body.append(a); a.click(); a.remove();
  }
  function efivePage() {
    const h = (data.prediction_archive || {}).exact_five;
    if (!h) return [el('h1', { cls: 'long' }, 'Exact Five history'), none('The history is being rebuilt. Please look again in a minute.')];
    const w = h.website, all = historyRows(h);
    const views = [['daily', 'Website daily pick'], ['wins', 'Winning pairs'], ['frozen_research', 'Frozen research'],
      ['private_manual', 'Private manual picks'], ['revision', 'Revisions'], ['retrospective', 'Re-checks (not counted)'], ['quarantine', 'Quarantined']];
    const view = views.some(v => v[0] === state.eview) ? state.eview : 'daily';
    const pick = (label, options, selected, key) => {
      const select = el('select', { 'aria-label': label },
        options.map(([v, t]) => el('option', { value: v, selected: v === selected ? 'selected' : null }, t)));
      select.addEventListener('change', () => set(key === 'eview' ? { eview: select.value, epage: 0, emethod: 'All' } : { [key]: select.value, epage: 0 }));
      return el('label', { cls: 'field' }, label, select);
    };
    const tallyText = t => `${t.hits} won of ${t.settled} settled · ${t.pending} pending · ${t.void} void` + (t.expected_hits != null ? ` · model expected ${t.expected_hits} wins` : '');
    const head = [el('h1', { cls: 'long' }, 'Exact Five history'),
      el('div', { cls: 'sub' }, 'Locked before kick-off · Sydney dates · re-checks never counted'),
      el('button', { cls: 'card nextup', on: () => go('archive') }, el('b', {}, 'Back to all records')),
      el('section', { cls: 'card panel' }, el('h2', {}, 'Website daily pick'),
        el('div', {}, 'Five lines: ' + tallyText(w.five)), el('div', {}, 'Ten lines: ' + tallyText(w.ten)),
        el('small', {}, `Each day counts once. The site's daily series changed on ${h.switch_day}.`)),
      el('section', { cls: 'card panel' }, el('h2', {}, 'How to count the wins'),
        el('div', {}, `${h.counts.original_and_research.distinct_pairs} different winning pairs, ${h.counts.original_and_research.distinct_sets} different winning line sets, ${h.counts.original_and_research.method_appearances} method rows`),
        el('small', {}, `With the first pre-kick-off revision of each pair: ${h.counts.with_first_revision.distinct_pairs} pairs, ${h.counts.with_first_revision.distinct_sets} sets, ${h.counts.with_first_revision.method_appearances} rows. One pair can appear in many methods, so the rows are not separate wins.`)),
      el('div', { cls: 'card panel' }, pick('View', views, view, 'eview'))];
    if (view === 'daily') {
      return [...head, ...w.days.map(d => d.row ? setCard(h, d.row) :
        el('section', { cls: 'card panel' }, el('b', {}, d.series), el('small', {}, ' · ' + d.day), el('div', {}, 'No pick: ' + String(d.status).replace(/_/g, ' '))))];
    }
    if (view === 'wins') {
      return [...head, ...h.wins.map(x => el('section', { cls: 'card panel' },
        el('b', {}, (x.day_labels.length ? x.day_labels.join(', ') : x.days.join(', '))),
        ...x.legs.map((l, i) => el('div', {}, `${l.home_team || '?'} v ${l.away_team || '?'} — ${x.finals[i]}`)),
        el('small', { cls: 'block' }, `${x.distinct_sets} different line set${x.distinct_sets === 1 ? '' : 's'} · ${x.appearances.length} method row${x.appearances.length === 1 ? '' : 's'}`),
        el('details', {}, el('summary', {}, 'Which methods won'),
          ...x.appearances.map(a => el('div', { cls: 'record' }, `${a.method} · line ${a.line}` + (a.category === 'revision' ? ' · revision' : '')))))),
        el('section', { cls: 'card panel' }, el('b', {}, 'Unselected candidate pairs'),
          el('div', {}, tallyText(h.unselected)), el('small', {}, 'Every eligible pair the research trial did not choose. Kept apart from frozen picks.'))];
    }
    if (view === 'retrospective') {
      return [...head, ...h.retrospective.map(r => el('section', { cls: 'card panel' },
        el('b', {}, r.method), el('small', {}, ' · ' + r.day), ...(r.teams || []).map((t, i) => el('div', {}, t + (r.finals[i] ? ' — ' + r.finals[i] : ''))),
        el('b', {}, r.five_hit ? 'Would have won' : 'Would have lost'), el('small', { cls: 'block' }, 'Made after the match. Never a locked prediction and never in a win rate.')))];
    }
    const pool = view === 'quarantine' ? h.quarantine : all.filter(r => r.category === view);
    const methods = ['All', ...new Set(pool.map(r => r.method))].sort((a, b) => a === 'All' ? -1 : b === 'All' ? 1 : a.localeCompare(b));
    const method = methods.includes(state.emethod) ? state.emethod : 'All';
    const list = pool.filter(r => method === 'All' || r.method === method);
    const size = 10, at = Math.min(state.epage || 0, Math.max(0, Math.ceil(list.length / size) - 1));
    const stats = (h.methods || []).filter(m => m.category === view && (method === 'All' || m.method === method));
    return [...head,
      el('div', { cls: 'card panel' }, pick('Method', methods.map(m => [m, m]), method, 'emethod'),
        view !== 'private_manual' && el('button', { cls: 'card nextup', on: () => download(h, list) }, el('b', {}, 'Download these rows (CSV)'))),
      ...stats.slice(0, method === 'All' ? 0 : 1).map(m => el('div', { cls: 'card panel' }, el('b', {}, m.method),
        el('div', {}, tallyText(m)), m.interval_95 && el('small', {}, `95% range ${m.interval_95[0]}–${m.interval_95[1]}% · ${m.first_day} to ${m.last_day}` + (m.no_pick ? ` · ${m.no_pick} no-pick days` : '')))),
      !list.length && none('No records in this view.'),
      ...list.slice(at * size, (at + 1) * size).map(r => setCard(h, r)),
      list.length > size && el('div', { cls: 'pager' },
        el('button', { cls: 'round', disabled: at === 0 && 'disabled', 'aria-label': 'Previous records', on: () => set({ epage: at - 1 }) }, icon('left', 22)),
        el('span', {}, `${at * size + 1} to ${Math.min(list.length, (at + 1) * size)} of ${list.length}`),
        el('button', { cls: 'round', disabled: (at + 1) * size >= list.length && 'disabled', 'aria-label': 'Next records', on: () => set({ epage: at + 1 }) }, icon('right', 22)))];
  }
  function methodsPage() {
    const a = data.prediction_archive || {}, reg = a.registry, h = a.exact_five || {};
    if (!reg) return [el('h1', { cls: 'long' }, 'All methods'), none('The method list is being rebuilt.')];
    const sections = ['All', ...reg.sections];
    const section = sections.includes(state.msection) ? state.msection : 'All';
    const select = el('select', { 'aria-label': 'Group' },
      sections.map(x => el('option', { value: x, selected: x === section ? 'selected' : null }, x)));
    select.addEventListener('change', () => set({ msection: select.value }));
    const results = (series, prefixes) => (h.methods || []).filter(m => (m.series || []).some(s => series.includes(s) || (prefixes || []).some(p => s.startsWith(p))));
    const items = section === 'Branch-only experiments' ? [] : reg.methods.filter(m => section === 'All' || m.section === section);
    const ai = { none: 'No AI', commentary: 'AI text only, no numerical weight', numerical: 'AI can change numbers (bounded)', unverified: 'AI adapters configured; check each record' };
    return [el('h1', { cls: 'long' }, 'All methods'),
      el('div', { cls: 'sub' }, 'What each version does · code shows what it can do, frozen records show what it did'),
      el('button', { cls: 'card nextup', on: () => go('archive') }, el('b', {}, 'Back to all records')),
      el('div', { cls: 'card panel' }, el('label', { cls: 'field' }, 'Group', select)),
      ...items.map(m => {
        const res = results(m.series, m.series_prefixes);
        return el('section', { cls: 'card panel' },
          el('b', {}, m.id), el('small', {}, ' · ' + m.stages.join(', ')),
          el('div', {}, m.summary),
          el('small', { cls: 'block' }, ai[m.ai] || m.ai),
          m.notes && el('small', { cls: 'block' }, m.notes),
          (m.evidence_notes || []).length > 0 && el('small', { cls: 'block warntext' }, m.evidence_notes.join(' · ')),
          res.length > 0 && el('details', {}, el('summary', {}, 'Frozen five-line results'),
            ...res.map(r => el('div', { cls: 'record' }, `${r.method}: ${r.hits} won of ${r.settled}` + (r.pending ? `, ${r.pending} pending` : '') + (r.void ? `, ${r.void} void` : '')))),
          el('details', {}, el('summary', {}, 'Source files'),
            ...m.sources_present.map(p => el('div', {}, el('a', { href: 'https://github.com/ZicZac-hub/scorepredict-ai/blob/main/' + p, target: '_blank', rel: 'noopener' }, p))),
            ...m.sources_missing.map(p => el('div', { cls: 'warntext' }, p + ' (not in this checkout)'))));
      }),
      (section === 'All' || section === 'Branch-only experiments') && el('section', { cls: 'card panel' },
        el('b', {}, 'Branch-only experiments'),
        el('div', {}, `${reg.branches.length} branch names look like experiments` + (reg.branches_captured_at ? ` (list taken ${reg.branches_captured_at.slice(0, 10)})` : '') + '.'),
        el('small', { cls: 'block' }, 'Not reviewed. They have no frozen record on the main line and never count in a result.'),
        el('details', {}, el('summary', {}, 'Branch names'), ...reg.branches.map(b => el('div', { cls: 'record' }, b.branch))))];
  }
  function doubleOf() {
    const list = data.doubles;
    // Open on the locked pick that is still running, not on tomorrow's preview.
    const running = d => d.locked && ['locked', 'pending'].includes(d.status) && Date.now() - Date.parse(d.ko) < 24 * 3600000;
    return list.find(d => d.day === state.dday) || list.find(running) || list.find(d => d.day === data.focus) || list.find(d => !started(d.ko)) || list[list.length - 1] || null;
  }
  const REFUSED = { PROVIDER_EXPIRED: 'not updated by the bookmaker for 6 hours', RECEIPT_EXPIRED: 'downloaded over 90 minutes ago',
    WITHDRAWN: 'withdrawn by the bookmaker', SUSPENDED: 'suspended', INVALID: 'incomplete or faulty' };
  const ASKED = { new_prices: 'new prices', same_prices_again: 'same prices as before', no_usable_answer: 'no usable answer' };
  const minutesAgo = m => (m >= 60 ? Math.floor(m / 60) + ' h ' : '') + (m % 60) + ' min ago';
  /* The two matches V65 names a day ahead: how it chose, or that it is still comparing. */
  function aheadBox(d) {
    const a = d.ahead;
    if (!a) return null;
    const stamp = iso => new Date(iso).toLocaleString('en-AU', { timeZone: ZONE, weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
    const row = (name, value) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value));
    if (a.state === 'comparing') return el('section', { cls: 'card panel review aheadbox', role: 'status' }, el('h2', {}, 'V65 is choosing two matches'),
      el('p', {}, 'It compares every match of this day and names the two with the highest chance as soon as enough bookmakers have published. If no pair is good enough, the ordinary choice shortly before kick-off decides.'));
    if (a.state === 'withdrawn') return el('section', { cls: 'card panel review aheadbox' }, el('h2', {}, 'The named pair was taken back'),
      ...a.teams.map(t => el('div', { cls: 'reviewrow' }, el('b', {}, t))), el('p', {}, `Reason: ${a.reason}.`));
    return el('section', { cls: 'card panel review aheadbox' }, el('h2', {}, 'Named a day ahead by V65'),
      row('Named', stamp(a.at)), row('Compared', `${plural(a.listed, 'match')}, ${a.priced} with usable prices`),
      row('Estimated chance when named', a.estimate.toFixed(1) + '%'),
      a.next.length > 0 && row('Next best pairs then', a.next.map(x => x.toFixed(1) + '%').join(' · ')),
      el('small', {}, 'The highest estimate of the day, not a promise: on most days no line comes in. The two matches stay. The five scores lock later, with fresh prices.'));
  }
  /* The coming days: named pairs are official, favourites are not. */
  function weekBox() {
    const rows = data.week || [];
    if (!rows.length) return null;
    const stamp = iso => new Date(iso).toLocaleString('en-AU', { timeZone: ZONE, weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
    const words = { named: 'Official pair', favourite: 'Favourite for now', open: 'No favourite yet' };
    return el('section', { cls: 'card panel review weekbox' }, el('h2', {}, 'The week ahead'),
      el('p', {}, 'V65 compares every match up to a week ahead and the agents research its favourites. A favourite is not a pick and can change until its pair is fixed.'),
      ...rows.map(r => el('details', { open: r.state === 'named' },
        el('summary', {}, `${shortDay(r.day)} · ${words[r.state]}` + (r.estimate == null ? '' : ` · ${r.estimate.toFixed(1)}%`)),
        ...r.teams.map((t, i) => el('div', { cls: 'reviewrow wide' }, el('b', { cls: 'block' }, t),
          el('small', { cls: 'block' }, [r.leagues[i], stamp(r.kickoffs[i])].filter(Boolean).join(' · ')))),
        el('small', { cls: 'block' }, r.state === 'named' ? `Fixed ${stamp(r.at)}. The scores lock at midnight before the matches.`
          : `Gets fixed ${stamp(r.fixed_from)}, normally by ${time(r.fixed_by)}.` + (r.priced ? ` ${plural(r.priced, 'match')} with prices so far.` : '') +
            (r.basis === 'prices' ? ' For at least one match the estimate rests on bookmaker prices alone for now.' : '')))));
  }
  /* Two matches named ahead of time: saved is not locked, and the page must say which it is. */
  function namedBox(d) {
    const n = d.named;
    if (d.locked || !n || !n.opens && n.state !== 'closed') return null;
    const stamp = iso => new Date(iso).toLocaleString('en-AU', { timeZone: ZONE, weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
    const row = (name, value) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value));
    const title = n.state === 'closed' ? 'Not locked · no official pick' : (n.by === 'V65' ? 'Matches named, scores not locked yet' : 'Saved, not locked yet');
    return el('section', { cls: 'card panel review namedpair', role: 'status' }, el('h2', {}, title),
      ...n.teams.map(t => el('div', { cls: 'reviewrow' }, el('b', {}, t))),
      n.state === 'saved' && row('Locks', stamp(n.opens)),
      n.state === 'trying' && row('Lock was due', stamp(n.opens)),
      n.closes && row(n.state === 'closed' ? 'Deadline passed' : 'Last chance to lock', stamp(n.closes)),
      n.state !== 'closed' && n.prices_good_until && row('Prices usable until', stamp(n.prices_good_until)),
      n.state !== 'closed' && (n.prices || []).map(p => el('details', {}, el('summary', {}, `${p.match}: ${p.accepted} of ${p.stored} price lists accepted`),
        ...Object.entries(p.refused).map(([why, count]) => row('Refused', `${count} · ${REFUSED[why] || why}`)),
        p.provider_minutes != null && row('Bookmakers updated', minutesAgo(p.provider_minutes)),
        p.receipt_minutes != null && row('Downloaded', minutesAgo(p.receipt_minutes)),
        p.last_attempt && row('Last request', stamp(p.last_attempt) + (ASKED[p.last_outcome] ? ' · ' + ASKED[p.last_outcome] : '')),
        row('Next request', p.next_retry ? 'from ' + stamp(p.next_retry) : p.no_retry))),
      n.state !== 'closed' && n.problems.map(p => el('p', { cls: 'warn' }, p)));
  }
  /* Prices and line-ups of the provisional pair, from the lock's own price check. */
  // The pairs the owner names, one or two a day. Never the official pick and never counted in the record.
  function unofficialBoxes(day) {
    const rows = (data.unofficial || []).filter(x => x.day === day);
    if (!rows.length || (data.v64 && data.v64.mode === 'live' && v64Day(day) && rows.length < 2)) return [];
    return rows.map((u, i) => unofficialBox(u, rows.length > 1 ? `Unofficial pick ${i + 1}` : 'Unofficial pick'));
  }
  function unofficialBox(u, title) {
    const stamp = iso => new Date(iso).toLocaleString('en-AU', { timeZone: ZONE, weekday: 'short', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
    const row = (name, value) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value));
    const state = u.state === 'locked' ? 'Locked ' + stamp(u.issued) : u.state === 'verified' ? (u.won ? 'Hit' : 'Missed') :
      u.state === 'void' ? 'Void' : u.state === 'closed' ? 'Not locked in time' : u.state === 'invalid' ? 'Record failed its checks' : 'Not locked yet';
    const key = u.track && u.track !== 'unofficial' ? `${u.day} ${u.track}` : u.day, service = data.service || {};
    return el('section', { cls: 'card panel review unofficial' }, el('h2', {}, title),
      el('p', {}, 'Your own two matches. Not the official pick, which V65 chooses alone. It never counts in the official record.'),
      ...u.teams.map(t => el('div', { cls: 'reviewrow' }, el('b', {}, t))),
      row('Status', state),
      u.state === 'waiting' && u.opens && row('Locks', stamp(u.opens) + ' – ' + time(u.closes)),
      u.provisional && row('Provisional scores', stamp(u.as_of)),
      ...u.lines.map(([a, b, p], i) => row(`${i + 1}. ${dash(a)} + ${dash(b)}`, p.toFixed(2) + '%')),
      u.coverage != null && row('Estimate, not a guarantee', u.coverage.toFixed(1) + '%'),
      u.provisional && el('small', {}, 'These can change until the lock.'),
      ...((service.unofficial_waits || {})[key] || []).map(p => el('p', { cls: 'warn' }, p)),
      u.scores && row('Final', u.scores.map(dash).join(' and ')),
      ...madeRows((service.unofficial_made || {})[key]),
      ...[((service.data_check || {}).first || {})[`${u.day} ${u.track || 'unofficial'}`]].filter(Boolean).map(f => el('p', { cls: f.state === 'checked' ? '' : 'warn' }, el('b', {}, `${f.said}.`))),
      ...checkRows(u.day, u.track && u.track !== 'unofficial' ? 'V65 unofficial 2' : 'V65 unofficial'));
  }
  /* What had been received for each match and what Claude found for it (``v68_check``). Never part of a forecast. */
  function checkRows(day, who) {
    const all = (data.service || {}).data_check || {}, cards = ((all.days || {})[day] || []).filter(c => c.for.includes(who));
    if (!cards.length) return [];
    const stamp = iso => new Date(iso).toLocaleString('en-AU', { timeZone: ZONE, weekday: 'short', hour: 'numeric', minute: '2-digit' });
    const word = { present: 'Found', old: 'Old', missing: 'Not confirmed', conflict: 'Sources disagree' };
    const what = x => x.item === 'kickoff time' && (x.state === 'present' || x.state === 'old') ? stamp(x.words) : x.words;
    return [...cards.map(c => el('details', { cls: 'review' }, el('summary', {}, `${c.match}: ${c.found.length} of ${c.items.length} facts found`),
      ...c.items.map(x => el('div', { cls: 'reviewrow wide' }, el('b', { cls: 'block' }, `${x.item[0].toUpperCase() + x.item.slice(1)}: ${word[x.state]}`), el('span', {}, what(x)),
        el('small', { cls: 'block' }, x.source ? `${x.source}${x.at ? ' · ' + stamp(x.at) : ''}` : 'No source yet'))),
      ...c.conflicts.map(k => el('p', { cls: 'warn' }, `${k.about} "${k.one}" (${k.sites[0]}) against "${k.other}" (${k.sites[1]})`)),
      c.favourite && c.favourite_could_fail && el('p', {}, el('b', {}, `How ${c.favourite.team} could fail (Claude's opinion). `), c.favourite_could_fail),
      el('small', { cls: 'block' }, `Checked ${stamp(c.at)} · Claude's cost for this match $${c.cost.toFixed(2)}`))),
      all.today && el('small', { cls: 'block' }, `Claude today: $${all.today.total.toFixed(2)} of $${all.today.limit.toFixed(2)}. An empty injury list means "not known". Nothing here changes a chance, a pair or a line.`)].filter(Boolean);
  }
  function checkBox(day) {
    const rows = checkRows(day, 'V65 official');
    const first = (((data.service || {}).data_check || {}).first || {})[day];
    return rows.length || first ? el('section', { cls: 'card panel review datacheck' }, el('h2', {}, 'Data check'), el('p', {}, 'What is known about the two matches, and what Claude found on the web. Claude checks both before the scores lock. The lock waits for him for half an hour at most.'), first && el('p', { cls: first.state === 'checked' ? '' : 'warn' }, el('b', {}, `${first.said}.`)), ...rows) : null;
  }
  /* How five lines were made and, after both finals, what the review found. ``m``: v65_site.of_record or of_preview. */
  function madeRows(m) {
    if (!m) return [];
    const row = (name, value, note) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value, note && el('small', { cls: 'block' }, note)));
    const list = (name, items) => items.length > 0 && el('small', { cls: 'block' }, name + ': ' + items.join(', '));
    const r = m.review, goals = g => g.map(x => x.toFixed(1)).join(' – ');
    return [
      m.issued_by && row('Issued by', m.issued_by + ' engine'),
      m.state && row('Score models', m.state === 'combined' ? 'Both combined' : 'Reduced: one model missing', m.how),
      m.expires && row('This preview expires', time(m.expires) + ' Sydney'),
      m.shared_lines != null && row('Lines shared with the earlier engine', m.shared_lines + ' of 5'),
      ...(m.matches || []).map(x => el('div', { cls: 'reviewrow wide' }, el('b', { cls: 'block' }, x.match),
        list('Used', x.used), list('Known, without weight', x.without_weight), list('Not available', x.missing))),
      (m.points || []).length > 0 && el('div', { cls: 'against' }, el('b', {}, 'The case against these lines'), ...m.points.map(p => el('p', { cls: 'warn' }, p))),
      m.assumption && el('small', { cls: 'block' }, 'Assumption: ' + m.assumption + '.'),
      r && el('details', { cls: 'review' }, el('summary', {}, r.result === 'hit' ? 'Review of this win' : 'Review of this loss'),
        el('b', { cls: 'block' }, 'Known before kick-off'),
        ...r.before.map(b => row(b.match, 'expected goals ' + goals(b.goals), b.lineup ? 'line-ups confirmed' : 'no line-ups at the lock')),
        ...r.needs.map(p => el('p', {}, p)),
        el('b', { cls: 'block' }, 'Afterwards'),
        row('Place of the real scores', String(r.rank) + ' of 10,000', 'with a chance of ' + r.chance.toFixed(2) + '%'),
        ...r.after.map((a, i) => row(r.before[i].match, a.xg && a.xg.every(x => x != null) ? 'created ' + goals(a.xg.map(Number)) + ' expected goals' : 'expected goals not measured',
          a.red_cards ? plural(a.red_cards, 'red card') : a.missing.length ? 'no ' + a.missing.join(', no ') : null)),
        ...r.why.map(w => el('p', {}, el('b', {}, w.kind[0].toUpperCase() + w.kind.slice(1) + (w.sure ? '. ' : ' (a guess, not proven). ')), w.text)),
        el('p', {}, el('b', {}, 'Next test. '), r.next))].filter(Boolean);
  }
  /* The same two matches with lines that do not all lean on one team. For comparison: never the pick. ``b``: v65_beside.view or of_grids. */
  function balancedBox(b) {
    if (!b) return null;
    const row = (name, value, note) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value, note && el('small', { cls: 'block' }, note)));
    const why = { 'both teams': 'In neither match do all five need one result, and no team stands on 0 goals in all five.', 'result only': 'In neither match do all five need one result. A goal for every team would have cost too much.',
      'rule B': 'Covering both teams would have cost too much here, so these are the official lines.' }[b.step];
    return el('section', { cls: 'card panel review balanced' }, el('h2', {}, 'Balanced five'),
      el('p', {}, 'The same two matches, for comparison. Not the official pick, and it has its own record.'),
      ...b.lines.map(([x, y], i) => row(`${i + 1}. ${dash(x)} + ${dash(y)}`, '')),
      row('Estimate, not a guarantee', (100 * b.coverage).toFixed(1) + '%'), why && el('small', { cls: 'block' }, why),
      b.provisional && el('small', { cls: 'block' }, 'Provisional. These can change until the lock.'),
      b.result && row('Result', b.result === 'won' ? 'Hit' : 'Missed'),
      b.record ? row('Its own record', `${b.record.won} won, ${b.record.lost} lost`, `${b.record.expected.toFixed(1)} expected · the official five won ${b.record.official_won} on the same days`) : !b.provisional && row('Its own record', 'none finished yet'));
  }
  /* The engine that makes the picks now: since when, how it was tested, its own record. */
  function releaseBox(d) {
    const s = (data.service || {}).release;
    if (!s || d.day < s.from_day) return null;
    const row = (name, value, note) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value, note && el('small', { cls: 'block' }, note)));
    const stamp = iso => new Date(iso).toLocaleString('en-AU', { timeZone: ZONE, day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
    const p = s.pairs.official, t = s.tested;
    return el('details', { cls: 'card panel review' }, el('summary', {}, s.engine + ' engine · since ' + stamp(s.since)),
      row('How it combines', s.how),
      t && row('Earlier matches tested', `${t.matches} on ${plural(t.days, 'day')}`, 'a replay, not live results'),
      row('Better than the earlier engine?', s.proven_better ? 'Yes, shown on fresh matches' : 'Not proven', 'It decides because the owner chose it. Fresh results are being counted.'),
      row('Official picks finished', String((p.issued || {}).picks || 0), p.issued && p.issued.picks ? `${plural(p.issued.hits, 'hit')} · every pick that was issued, also without the second model` : 'none is finished yet'),
      row('Official picks compared', String(p.compared), p.compared ? `${plural(p.hits, 'hit')}, ${p.expected.toFixed(2)} expected · earlier engine on the same matches: ${p.before_hits}` : 'none is finished yet'),
      row('Matches compared', String(s.matches_compared), 'every match of the app, all engines at the same moment'),
      el('small', {}, `${p.pending} pending · ${p.void} void · ${p.skipped} days without a pick. None of these counts as a hit or a miss.`));
  }
  /* V64 Unofficial: only the pair the owner names. data.v64 is there only when the owner has switched it on. */
  const v64Day = day => ((data.v64 || {}).days || []).find(x => x.day === day);
  function v64Box(day) {
    const v = data.v64, u = v && v64Day(day);
    if (!v) return null;
    const row = (name, value, cls) => el('div', { cls: 'reviewrow' + (cls ? ' ' + cls : '') }, el('span', {}, name), el('b', {}, value));
    const r = v.record, verdict = won => won == null ? 'No forecast' : won ? 'Hit' : 'Missed';
    const states = { preview: 'Forecast, not locked yet', waiting: 'Waiting for prices', closed: 'No pick: too little evidence before the deadline', invalid: 'Record failed its checks', void: 'Void', locked: 'Locked' };
    const real = u && u.state === 'verified' ? u.scores.join(' ') : null;
    const lineRow = ([a, b, p, q, both], i) => {
      const hit = real === `${a} ${b}`;
      return el('div', { cls: 'reviewrow v64line' + (real ? hit ? ' hit' : ' lost' : '') }, el('span', {}, `${i + 1}. ${dash(a)} + ${dash(b)}`,
        el('small', {}, `${p.toFixed(1)}% × ${q.toFixed(1)}%`)), el('b', {}, both.toFixed(2) + '%', real && el('small', {}, hit ? 'Came in' : 'Lost')));
    };
    return el('section', { cls: 'card panel review v64' },
      el('div', { cls: 'agenthead' }, el('h2', {}, 'V64 Unofficial'),
        u && el('span', { cls: 'state ' + (u.won === true ? 'completed' : u.won === false ? 'failed' : u.state === 'locked' ? 'running' : '') },
          u.won === true ? 'Won' : u.won === false ? 'Lost' : u.state === 'locked' ? 'Locked' : u.state === 'preview' ? 'Forecast' : 'Waiting')),
      v.mode === 'private' && el('p', { cls: 'v64note' }, 'Private test. Only this copy of the website shows it.'),
      el('p', {}, 'A separate test engine for the two matches you name. It is not the official pick and never counts in the official record.'),
      !u && el('p', {}, 'No unofficial pair is named for this day.'),
      u && [
        ...(u.legs.length ? u.legs : u.teams.map(match => ({ match }))).map(x => el('div', { cls: 'v64match' }, el('b', {}, x.match),
          x.kickoff && el('p', {}, `Kick-off ${clock(x.kickoff)} · line-ups ${x.lineups ? 'confirmed' : 'not confirmed'} · evidence ${x.evidence}`),
          x.goals && el('p', {}, `Expected goals ${x.goals[0].toFixed(2)} – ${x.goals[1].toFixed(2)} · 4 or more goals ${x.high.toFixed(0)}%`))),
        !u.locked && row('Status', states[u.state] || u.state),
        (u.state === 'waiting' || u.state === 'preview') && u.locks_at && Date.parse(u.locks_at) > Date.now() &&
          row('Locks in', el('span', { cls: 'v64clock', 'data-until': u.locks_at }, until(u.locks_at))),
        u.locked && row('Locked', clock(u.locked)),
        ...u.lines.map(lineRow),
        u.any_line != null && row('Any line comes in', u.any_line.toFixed(1) + '%'),
        u.no_line != null && row('No line comes in', u.no_line.toFixed(1) + '%'),
        real && row('Final scores', u.scores.map(dash).join(' and ')),
        ...u.warnings.map(text => el('p', { cls: 'warn' }, text + '.')),
        u.v63 && u.v63.lines && el('details', {}, el('summary', {}, "V63's rule on the same two matches"),
          ...u.v63.lines.map(([a, b], i) => row(`${i + 1}. ${dash(a)} + ${dash(b)}`, u.lines.some(([c, d]) => a === c && b === d) ? 'Also in V64' : 'Only V63')),
          row('Any line comes in', u.v63.any_line.toFixed(1) + '%'), u.v63.won != null && row('Result', verdict(u.v63.won)))],
      el('details', { open: r.settled > 0 }, el('summary', {}, 'V64 record'),
        r.settled ? [row('Hit / missed', `${r.hits} / ${r.misses}`), row('Hit rate', `${r.rate.toFixed(1)}%`), row('Likely true rate', `${r.range[0]}% to ${r.range[1]}%`),
          row('Hits its own chances promised', r.expected.toFixed(2))] : el('p', {}, 'No settled V64 pick yet.'),
        r.compared > 0 && [el('p', {}, `The same ${plural(r.compared, 'pair')} with both rules`), row('V63 hits', String(r.v63_hits)), row('V64 hits', String(r.v64_hits)),
          row('Middle rank of the real scores, V63 / V64', `${r.v63_rank} / ${r.v64_rank}`)]));
  }
  const until = iso => {
    const m = Math.max(0, Math.ceil((Date.parse(iso) - Date.now()) / 60000));
    return m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`;
  };
  function readyBox(d) {
    if (d.locked || d.owner_pair || !d.preview_only || !(d.readiness || []).length) return null;
    const row = (name, value) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value));
    return el('section', { cls: 'card panel review readybox' }, el('h2', {}, 'Are the prices ready?'),
      ...d.readiness.map(p => {
        const usable = p.usable_until && Date.now() <= Date.parse(p.usable_until);
        return el('details', { open: !usable }, el('summary', {}, `${p.match || 'Match'}: ${p.books}${p.stored == null ? '' : ' of ' + p.stored} bookmakers accepted`),
          row('Status', usable ? 'Ready · usable until ' + time(p.usable_until) : p.books >= 3 ? 'Prices expired · new ones are needed' : 'Not ready · at least three are needed'),
          ...Object.entries(p.refused || {}).map(([why, count]) => row('Refused', `${count} · ${REFUSED[why] || why}`)),
          p.reason && !REFUSED[p.reason] && row('Waiting for', String(p.reason).replaceAll('_', ' ').toLowerCase()),
          row('Line-ups', p.lineup == null ? 'Not checked yet' : p.lineup ? 'Confirmed' : 'Not out yet'),
          p.next_refresh && row('Next price request', 'from ' + time(p.next_refresh)));
      }),
      el('small', {}, 'Checked ' + time(d.readiness_at) + ' Sydney. At least three bookmakers must still be accepted when the scores lock.'));
  }
  function doubleLabel(d) {
    const when = shortDay(d.day);
    if (d.named && d.named.opens && !d.locked) return when + ' · Saved, not locked yet';
    if (d.status === 'verified') return when + (d.won5 ? ' · Verified win' : ' · Verified loss');
    if (d.status === 'void') return when + ' · Void';
    if (d.status === 'pending') return when + ' · ' + d.finals.filter(Boolean).length + '/2 final';
    return when + (d.locked ? ' · Locked' : ' · Preview') + ' · ' + d.five + '%';
  }

  function decisionBox(d, archive = false) {
    const check = d.review;
    if (!check && !d.selection_note) return null;
    const wrap = (...children) => el('details', { cls: 'card panel review' }, ...children);
    if (d.locked) return wrap(el('summary', {}, 'How this pick was issued'),
      el('p', {}, d.selection_note), el('small', {}, 'This check does not change the recorded result.'));
    const note = check.delayed || data.source_stale ? 'Last saved check · update delayed' :
      check.eligible ? 'Initial checks passed · rechecked at lock' : 'Alternate method still testing';
    const labels = ['Eligible games', 'Sydney days', 'Fitting sample', 'Validation sample'];
    const [pool, prices, evidence] = check.excluded;
    const [earlier, later, invalid, repeated] = check.pending_breakdown || [];
    const [games, needed] = check.checks[0];
    const gap = needed - games - (earlier || 0);
    return wrap(el('summary', {}, (archive ? 'Next double · ' + shortDay(d.day) + ' · ' : '') + note),
      el('p', {}, d.lines.length ? 'The current method can still issue the daily pick. The alternate method is checked separately.' :
        'Selecting two matches and checking the alternate method are separate decisions.'),
      check.settlement && el('p', {}, 'Individual games · ' + check.settlement[0] + ' verified, ' +
        check.settlement[1] + ' pending, ' + check.settlement[2] + ' void. Only eligible games enter the test.'),
      check.pending_breakdown && check.settlement?.[1] > 0 && el('p', {},
        earlier + ' of the pending games could count for ' + shortDay(d.day) + '. ',
        later > 0 && (plural(later, 'game') + ' from that date or later cannot count. '),
        invalid + repeated > 0 && (plural(invalid + repeated, 'record') + ' excluded by eligibility checks. '),
        gap > 0 && ('Even if all eligible results arrive, the current sample will still be ' + gap + ' short.')),
      check.checks.map(([n, min], i) => el('div', { cls: 'reviewrow' }, labels[i],
        el('b', {}, n + ' / ' + min + (n < min ? ' · need ' + (min - n) : ' · met')))),
      check.accuracy_short && el('p', {}, 'The accuracy comparison also fell short. More games alone cannot qualify the alternate method.'),
      (pool + prices + evidence) > 0 && el('p', {}, 'Excluded games · ' + pool + ' outside the competition rules, ' +
        prices + ' with too few price sources and ' + evidence + ' missing team history or venue form.'),
      el('small', {}, 'Checked ' + new Date(check.checked).toLocaleString('en-AU', {
        timeZone: ZONE, day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' }) + ' Sydney time'));
  }

  /* The facts behind one double: which engine, which evidence, how old the prices were. */
  function standingBox(d) {
    const run = data.service || {};
    const s = d.standing || (d.preview_only && d.engine ?
      { engine: d.engine, matches: [], pool: d.named_by === 'V65' ? 'Two matches V65 named a day ahead' : d.owner_pair ? 'Two matches chosen by the owner' : 'Eligible matches' } : null);
    if (!s) return null;
    const age = m => m == null ? null : m < 90 ? Math.round(m) + ' min' : Math.floor(Math.round(m) / 60) + ' h' + (Math.round(m) % 60 ? ' ' + Math.round(m) % 60 + ' min' : '');
    const stamp = iso => new Date(iso).toLocaleString('en-AU', { timeZone: ZONE, day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
    const row = (name, value, note) => el('div', { cls: 'reviewrow' }, el('span', {}, name), el('b', {}, value, note && el('small', { cls: 'block' }, note)));
    // A match's facts need the whole width of a phone, so they stand under its name.
    const wide = (name, value, note) => el('div', { cls: 'reviewrow wide' }, el('b', { cls: 'block' }, name), el('span', {}, value), note && el('small', { cls: 'block' }, note));
    // Without the age of every list only the newest is known; say so instead of implying all are fresh.
    const span = (a, b) => age(a) === age(b) ? age(a) : `${age(a)} to ${age(b)}`;
    const prices = p => [p.books ? plural(p.books, 'bookmaker') : 'Bookmakers not recorded',
      p.updated_oldest != null ? `prices downloaded ${span(p.newest, p.oldest)} before, last changed by the bookmakers ${span(p.updated_newest, p.updated_oldest)} before` :
      p.oldest == null ? p.newest != null && `newest price ${age(p.newest)} old`
        : age(p.oldest) === age(p.newest) ? `prices ${age(p.newest)} old` : `prices ${age(p.newest)} to ${age(p.oldest)} old`,
      p.stale > 0 && `${p.stale} of them up to ${age(p.stale_age)} old`].filter(Boolean).join(' · ');
    return el('section', { cls: 'card panel review pickstatus' }, el('h2', {}, d.locked ? 'Official pick · locked' : 'Preview, not locked yet'),
      row('Prediction engine', s.engine, s.goal_lines > 0 && `All goal prices used for ${s.goal_lines === 2 ? 'both matches' : '1 of 2 matches'}`),
      s.pool && row('Chosen from', s.pool),
      d.locked ? d.issued && row('Locked', stamp(d.issued)) : d.locks_at && !(d.named && d.named.opens) && row(d.decides_by ? 'Decision window' : 'Locks', stamp(d.locks_at) + (d.decides_by ? ' – ' + time(d.decides_by) : '')),
      ...s.matches.map(m => wide(m.match, m.lineups ? 'Line-ups confirmed' : d.locked ? 'No line-ups at lock' : 'Line-ups not out yet', `${m.checks ? `${m.checks - m.missing} of ${m.checks} evidence checks · ` : ''}${m.measured_xg ? `measured xG in ${m.measured_xg.map(([n, of]) => `${n} of ${of}`).join(' and ')} recent matches · ` : ''}${m.injuries ? `${m.injuries} · ` : ''}${m.goals ? `${m.goals} · ` : ''}${prices(m.prices)}`)),
      ...madeRows(s.made),
      run.settled > 0 && row('Since ' + shortDay(run.since), `${run.wins} of ${run.settled} won`, `Its own estimates add up to ${run.expected.toFixed(1)} ${run.expected.toFixed(1) === '1.0' ? 'win' : 'wins'}`),
      run.locking_soon > 0 && row('All matches locking in the next hour', `${run.freshly_priced} of ${run.locking_soon}`, 'have prices from the last hour'),
      run.last_cycle && row('Last update', stamp(run.last_cycle), run.state === 'delayed' && 'Part of the last update failed and is being retried'),
      s.waiting_engine && s.blockers.length > 0 && el('details', {}, el('summary', {}, `Why ${s.waiting_engine} ${s.checked_at_lock ? 'was' : 'is'} not used`),
        ...s.blockers.map(b => el('p', {}, b[0].toUpperCase() + b.slice(1)))));
  }

  /* What the five lines need together. Three different numbers are kept apart: the chance that a line
     comes in, the chance that none does, and what really happened on earlier days. */
  function riskBox(d) {
    const r = d.risk;
    if (!r) return null;
    const row = (name, value, note) => el('div', { cls: 'reviewrow' }, el('span', {}, name, note && el('small', { cls: 'block' }, note)), el('b', {}, value));
    const run = data.service || {}, results = { home: 'home wins', draw: 'draws', away: 'away wins' };
    const goals = n => n === 0 ? 'no goal' : n === 1 ? 'exactly 1 goal' : `exactly ${n} goals`;
    return el('section', { cls: 'card panel review riskbox' }, el('h2', {}, 'What these five lines need'),
      row('At least one line comes in', r.any.toFixed(1) + '%', 'Estimated for this pair'),
      row('No line comes in', r.none.toFixed(1) + '%', 'Estimated for this pair'),
      run.settled > 0 && row('Really won so far', `${run.wins} of ${run.settled}`, 'Settled official picks since ' + shortDay(run.since)),
      ...r.matches.map(m => el('div', {}, el('div', { cls: 'reviewrow' }, el('b', { style: 'text-align:left' }, m.match)),
        row(`${plural(m.scores.length, 'score')} used: ${m.scores.map(dash).join(', ')}`, m.covered.toFixed(1) + '%', 'of all chances in this match'),
        row('Every other score', m.left_out.toFixed(1) + '%', Object.entries(m.by_result).map(([k, p]) => `${results[k]} ${p.toFixed(1)}%`).join(' · ') || 'not on any line'),
        ...m.repeated.map(x => el('p', { cls: 'warn' }, `${x.lines} of 5 lines need ${dash(x.score)}.`)),
        ...m.fixed.map(t => el('p', { cls: 'warn' }, `All 5 lines need ${t.team} to score ${goals(t.goals)}${t.chance == null ? '' : ` (${t.chance.toFixed(1)}%)`}.` +
          (t.goals && t.no_goal != null ? ` The chance of no goal is ${t.no_goal.toFixed(1)}%.` : ''))))));
  }

  function doublesPage(n) {
    const d = doubleOf(), page = n === 5 ? 'five' : 'ten';
    const title = el('h1', {}, `Exact ${n} doubles`);
    const days = () => data.doubles.length > 1 && dayPicker(data.doubles.map(x => x.day), d.day, day => set({ dday: day }));
    const mine = day => n === 5 && v64Box(day);
    if (!d) return [modes(page), title, none('The next doubles come out about a day before kick-off.'), n === 5 && weekBox(), mine(data.today), archiveButton()];
    if (!d.lines.length) return [modes(page), title, days(),
      none(`${shortDay(d.day)}. ${d.note}`), n === 5 && d.skip && el('section', { cls: 'card panel review' }, el('h2', {}, 'Why there was no pick'),
        el('p', {}, `${plural(d.skip.checks, 'check')} before the deadline. ${d.skip.last_reason ? 'Last reason: ' + d.skip.last_reason + '.' : ''}`),
        el('p', {}, 'Could the data have arrived in time? ' + d.skip.could_data_have_arrived_in_time + '.'), el('small', {}, d.skip.recovery + '. A day without a pick is not a loss.')),
      n === 5 && namedBox(d), n === 5 && aheadBox(d), ...(n === 5 ? unofficialBoxes(d.day) : []), n === 5 && weekBox(), mine(d.day), n === 5 && decisionBox(d), archiveButton()];
    // From 22 Dec 2026 (owner, 21 Dec) the daily pick has five lines only: say so instead of padding a ten.
    if (n === 10 && d.five_only) return [modes(page), title, days(),
      none(`${shortDay(d.day)}. This day's pick has five lines only, so there is no exact ten.`), archiveButton()];
    const won = n === 5 ? d.won5 : d.won10, done = d.finals.every(Boolean), ten = n === 10;
    const head = (g, letter) => el('div', {}, el('span', { cls: 'leg', 'data-new': 'true' }, 'Match ' + letter), teams(g.home, g.away),
      g.league && el('small', { cls: 'ev' }, g.league, el('br'), time(g.ko)),
      g.live && el('small', { cls: 'livetag block' }, el('i', { cls: 'dot' }), el('span', { 'data-v': 'live-' + g.id }, liveText(g.live))),
      g.corrected_from && el('small', { cls: 'block' }, `Result corrected (was ${dash(g.corrected_from)})`),
      g.progress && !g.live && el('small', { cls: 'leg-progress' }, g.progress),
      g.evidence && el('small', { cls: 'ev' }, `Evidence: ${g.evidence}`),
      (g.warnings || []).length > 0 && el('small', { cls: 'ev warntext' }, g.warnings.join(' · ')));
    const perf = (data.performance || {})[page] || {};
    const record = el('p', {}, perf.settled
      ? `Live record, exact ${n} doubles: ${perf.wins} won, ${perf.losses} lost${perf.rate !== null && perf.rate !== undefined ? ` (${perf.rate}%)` : ''}, ${perf.pending} pending`
      : `Live record, exact ${n} doubles: no settled pick yet${perf.pending ? `, ${perf.pending} pending` : ''}`);
    const why = won === false && (d.reasons || []).length ? el('div', { cls: 'card why' }, el('b', {}, 'Why it lost'),
      d.reasons.map(r => el('div', {}, r)), d.combination_rank ? el('small', {}, `The real pair ranked ${d.combination_rank} among all score pairs.`) : null) : null;
    // Results of earlier methods stay on the separate records page (owner: no method names here).
    const waiting = d.named_by === 'V65' ? 'Matches named, scores not locked yet' : 'Saved, not locked yet';
    const lock = d.status === 'void' ? 'Void' : d.status === 'verified' ? 'Both finals verified' :
      d.status === 'pending' ? 'Official pick · ' + d.finals.filter(Boolean).length + ' of 2 finals verified' :
      d.locked ? 'Official pick · locked' :
      d.named && d.named.opens ? waiting :
      d.preview_only ? 'Preview · decision window between ' + time(d.locks_at) + ' and ' + time(d.decides_by) + ' Sydney' :
      d.locks_at ? 'Preview · scheduled lock ' + time(d.locks_at) + ' Sydney' : 'Preview';
    const total = ten ? d.ten : d.five, final = d.finals.filter(Boolean).length, dead = won === null && (ten ? d.eliminated10 : d.eliminated5);
    const saved = d.named && d.named.opens && !d.locked;
    // One right score is not a win: it is outlined, and only a line with both is marked as a hit.
    const one = (i, score) => d.status !== 'void' && d.finals[i] && d.finals[i] === score ? 'leg' : '';
    const partly = d.lines.slice(0, n).some(([a, , b]) => one(0, a) || one(1, b));
    const slip = el('section', { cls: 'card panel dbl' + (ten ? ' ten' : '') },
      el('div', { cls: 'row' }, el('span', { cls: 'grow' }, el('b', { cls: 'h' }, `${n} doubles slip`), el('small', {}, `${shortDay(d.day)} · first kick-off ${time(d.ko)}`)),
        el('span', { cls: 'tag' + (d.status === 'void' || done ? '' : d.locked ? ' gold' : ' open') }, d.status === 'void' ? 'Void' : done ? 'Final' : d.locked ? 'Locked' : saved ? (d.named_by === 'V65' ? 'Named' : 'Saved') : 'Preview')),
      el('div', { cls: 'ring' }, svg('svg', { viewBox: '0 0 84 84', 'aria-hidden': 'true' }, svg('circle', { class: 'trk', cx: 42, cy: 42, r: 36 }), svg('circle', { class: 'val', cx: 42, cy: 42, r: 36, 'data-ring': total / 100 })),
        el('div', {}, el('span', { cls: 'num', 'data-v': 'total-' + d.day }, total.toFixed(1) + '%'), el('small', {}, d.locked ? `estimated chance at lock that one of these ${n} comes in` : `estimated chance that one of these ${n} comes in`), final > 0 && el('small', {}, `${final} of 2 finals verified`))),
      el('div', { cls: 'dhead' }, head(d.games[0], 'A'), head(d.games[1], 'B')),
      el('div', { cls: 'dlines' }, d.lines.slice(0, n).map(([a, pa, b, pb, p], i) => el('div', { cls: 'dline' + (done && d.finals[0] === a && d.finals[1] === b ? ' hit' : i ? '' : ' y') },
        el('i', {}, String(i + 1)), el('span', { cls: 'cell' }, chip(dash(a), one(0, a)), pct(pa)), el('b', {}, '+'), el('span', { cls: 'cell' }, chip(dash(b), one(1, b)), pct(pb)), num(p.toFixed(1) + '%', 'ch')))),
      partly && el('p', { cls: 'legend', 'data-new': 'true' }, el('span', { cls: 'chip leg' }, 'Outlined'), ' is the right score of one match only. The double wins only when both are right on the same line.'),
      won === null || d.status === 'void'
        ? el('div', { cls: 'status' + (d.locked && !dead && d.status !== 'void' ? ' on' : '') }, d.locked && !dead && d.status !== 'void' && icon('tick', 20, 3),
          d.status === 'void' ? 'Void · excluded from win rate' : dead ? 'No line left · waiting for the other final before grading' : d.locked ? 'Locked before kick-off' : saved ? waiting : 'Preview, not locked yet')
        : el('div', { cls: 'status ' + (won ? 'won' : 'lost') }, `Final ${d.finals.map(f => f ? dash(f) : '?').join(' and ')} · ${won ? (d.winning_line ? `Win, line ${d.winning_line}` : 'Win') : 'Lose'}`));
    if (won) motion.cheer(slip, page + d.day);
    const facts = [
      el('p', {}, `${shortDay(d.day)}, ${time(d.ko)}. ${lock}`),
      d.locked && d.issued && el('p', {}, 'Issued ' +
        new Date(d.issued).toLocaleString('en-AU', { timeZone: ZONE, day: 'numeric', month: 'short',
          hour: 'numeric', minute: '2-digit' }) + ' Sydney time'),
      d.eligible_pairs > 0 && el('p', {},
        plural(d.eligible_pairs, 'eligible pair') + (d.locked ? ' at lock' : ' · scores can change until lock')),
      // The pair can change until the decision is locked.
      d.preview_only && d.owner_pair && el('p', {}, (d.named_by === 'V65' ? 'V65 named these two matches a day ahead.' : 'These two matches are chosen by the owner.') + ' The five scores are an estimate until the lock: ' +
        'fresh prices ' + (d.named && d.named.opens ? '' : 'and line-ups ') + 'can change them. Not locked yet.'),
      d.preview_only && !d.owner_pair && el('p', {}, 'Early eligibility · ' +
        plural(d.preview_pairs, 'provisional pair') + '. This pair passes the preliminary timing, history and 5% coverage checks. ' +
        'Final checks start at ' + time(new Date(Date.parse(d.ko) - 3600000).toISOString()) +
        ' Sydney. Fresh prices, line-ups and updated scores can change the selection. Not a pick yet.'),
      !ten && d.preview_only && d.blend === 'waiting' && el('p', {}, 'The blend of match model and bookmaker prices is waiting for ' +
        'current prices. These lines come from the match model alone.'),
      record];
    return [
      modes(page), title,
      d.live_lines_possible && won === null && el('div', { cls: 'sub livetag' }, el('i', { cls: 'dot' }),
        `Live: ${d.live_lines_possible[ten ? 'ten' : 'five']} of ${n} lines still possible (unofficial)`),
      days(),
      el('div', { cls: 'slip-grid' }, slip, el('div', { cls: 'stack' },
        el('section', { cls: 'glass facts' }, ...facts.filter(Boolean)),
        !ten && namedBox(d),
        !ten && aheadBox(d),
        why)),
      !ten && el('div', { cls: 'panels' }, ...(ten ? [] : unofficialBoxes(d.day)), mine(d.day), !ten && balancedBox(((d.standing || {}).made || {}).balanced), !ten && checkBox(d.day), !ten && riskBox(d), !ten && standingBox(d), !ten && releaseBox(d), !ten && readyBox(d),
      !ten && weekBox(),
      !ten && !done && matchResearch(((data.agents || {}).matches || []).filter(m => d.games.some(g => g.id === m.fixture_id)), 'Match research'),
      !ten && decisionBox(d)),
      link(n === 5 ? 'Every locked result, and how earlier methods did' : 'All prediction records', null, () => go('archive')),
    ];
  }

  /* Responsible gambling note, at the foot of every page. */
  function care() {
    const call = el('a', { href: 'tel:1800858858' }, '1800 858 858');
    const site = (href, name) => el('a', { href, target: '_blank', rel: 'noopener' }, name);
    return el('footer', { cls: 'care' }, calmButton(true), el('b', {}, '18+ only. Gamble responsibly. '),
      state.page === 'home'
        ? ['These scores are estimates and most exact-score bets lose. Only bet what you can afford to lose. Free help, 24 hours a day: ', call, ' or ', site('https://www.gamblinghelponline.org.au', 'gamblinghelponline.org.au'), '. To block yourself from betting sites: ', site('https://www.betstop.gov.au', 'betstop.gov.au'), '.']
        : ['Most exact-score bets lose. Free help, 24 hours a day: ', call, '.']);
  }

  /* ---------- result bar */
  let turn = 0, timer = null;
  function bars() {
    return data.outcome_results || [];
  }
  const lead = g => {
    if (!g.issued) return '';
    const m = Math.floor((new Date(g.ko) - new Date(g.issued)) / 60000);
    return m <= 0 ? '' : ` · Locked ${m < 120 ? m + ' min' : Math.floor(m / 60) + ' h'} before kick-off`;
  };
  function strike(item) {
    const cls = item.correct ? 'win' : 'lose';
    return el('button', { cls: 'res ' + cls, on: () => go('highlights', { hpage: Math.floor(bars().findIndex(g => g.id === item.id) / 20) }),
      'aria-label': item.home + ' v ' + item.away + ', ' + outcomeLabel(item.outcome) + ', final ' + item.final },
      flaps(item.final),
      el('span', { cls: 'txt' }, el('b', {}, item.home + ' v ' + item.away), el('small', {}, 'Predicted ' + outcomeLabel(item.outcome_pick).toLowerCase() + lead(item))),
      el('span', { cls: 'badge num' }, item.correct ? 'HIT' : 'LOSS'));
  }
  function strip() {
    const box = $('strip'), list = data && !data.error ? bars() : [];
    clearInterval(timer);
    box.hidden = !list.length;
    if (!list.length) return;
    const show = () => {
      const old = box.querySelector('.res:not(.out)');
      const next = () => box.replaceChildren(strike(list[turn % list.length]));
      if (!old) return next();
      old.classList.add('out'); setTimeout(next, motion.still ? 0 : 180);
    };
    turn = 0;
    box.replaceChildren(); show();
    if (list.length > 1) timer = setInterval(() => { if (!document.hidden && !motion.paused()) { turn += 1; show(); } }, 4200);
  }

  /* ---------- draw */
  const TABS = [['home', 'Home'], ['matches', 'Matches'], ['score', 'Score'], ['five', 'Doubles']];
  let tab = null;
  function nav() {
    const active = { home: 'home', agents: 'home', how: 'home', highlights: 'home', archive: 'five', efive: 'five', methods: 'five', matches: 'matches', score: 'score', five: 'five', ten: 'five', wdl: 'score', finished: 'score' }[state.page];
    const box = $('nav');
    if (!box.children.length) {
      box.append(...TABS.map(([page, name], i) => {
        const b = el('button', { 'data-tab': page, style: `--n:${i}`, on: () => go(page, page === 'score' ? { game: null } : null) }, icon(page, 22), el('span', {}, name), el('span', { cls: 'count', hidden: 'hidden' }));
        return b;
      }), el('span', { cls: 'pill', id: 'pill', 'aria-hidden': 'true' }));
      new ResizeObserver(() => place(false)).observe(box);
    }
    const known = data && !data.error, counts = known ? { matches: gamesOn(data.focus).length, five: data.doubles.filter(d => d.lines.length && !['verified', 'void'].includes(d.status)).length } : {};
    for (const b of box.querySelectorAll('[data-tab]')) {
      const on = b.dataset.tab === active, n = counts[b.dataset.tab], badge = b.querySelector('.count');
      if (on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
      badge.hidden = !n; badge.textContent = n || '';
    }
    const moved = tab !== null && tab !== active, side = moved ? Math.sign(order(active) - order(tab)) : 0;
    tab = active; place(moved);
    const wdl = known && data.outcome_summary || {}, foot = $('railfoot');
    foot.hidden = !wdl.total;
    if (wdl.total) foot.replaceChildren('Win / draw / lose accuracy', num(rateText(wdl.accuracy)), `across ${wdl.total.toLocaleString('en-AU')} verified matches`);
    return side;
  }
  const order = page => TABS.findIndex(t => t[0] === page);
  const place = move => { const on = $('nav').querySelector('[aria-current]'); if (on) motion.pill($('nav'), $('pill'), on, move); };
  let mode = null;
  /* What the reader was doing on the page before an update: open panels, keyboard focus and rows moved sideways. */
  const ROWS = '.chips,.days,.liverail,.ticker', FOCUS = 'button,a,select,summary,input';
  function keep(main) {
    const nameOf = x => x.tagName + '|' + (x.getAttribute('aria-label') || (x.tagName === 'SELECT' ? '' : x.textContent)), at = document.activeElement;
    const inside = at && at !== main && main.contains(at), twins = root => [...root.querySelectorAll(FOCUS)].filter(x => nameOf(x) === name);
    const name = inside ? nameOf(at) : '', index = inside ? twins(main).indexOf(at) : -1, order = inside ? [...main.querySelectorAll(FOCUS)].indexOf(at) : -1;
    const rows = [...main.querySelectorAll(ROWS)].map(x => x.scrollLeft), values = motion.values(main), down = main.scrollTop;
    const panels = new Map([...main.querySelectorAll('details')].filter(x => x.firstChild).map(x => [x.firstChild.textContent.split(':')[0], { open: x.open, closed: !x.open && x.dataset.first === '1' }]));
    return { panels, back(page) {
      main.scrollTop = down;
      const now = [...page.querySelectorAll(ROWS)];
      if (now.length === rows.length) now.forEach((x, i) => { x.scrollLeft = rows[i]; });
      // A button whose own words changed (a live score, say) is found again by its place.
      const again = inside && (twins(page)[index] || twins(page)[0] || [...page.querySelectorAll(FOCUS)][order]);
      if (again) again.focus({ preventScroll: true });
      motion.changed(page, values);
    } };
  }
  function draw(top) {
    if (!pages[state.page]) state.page = 'home';
    const side = nav();
    const body = !data ? [none("Loading today's scores")] : data.error ? [none('The scores are being refreshed. Please look again in a few minutes.')] : pages[state.page]();
    const page = el('div', { cls: 'page' }, freshness(), body, care());
    const kept = top ? null : keep($('main'));
    for (const x of page.querySelectorAll('details')) x.dataset.first = x.open ? '1' : '';
    if (kept) for (const x of page.querySelectorAll('details > summary')) {      // an update must not close what the reader opened, or open what was closed
      const was = kept.panels.get(x.textContent.split(':')[0]);
      if (was) x.parentNode.open = was.open || (x.parentNode.open && !was.closed);
    }
    $('main').replaceChildren(page);
    const box = page.querySelector('.modes');
    const chosen = page.querySelector('.modes [aria-current]');
    if (chosen) motion.pill(box, box.querySelector('.ind'), chosen, top && mode !== null && mode !== chosen.textContent, 'modes');
    mode = chosen && chosen.textContent;
    if (kept) kept.back(page);
    tick();
    for (const row of document.querySelectorAll('.chiprow')) row.classList.toggle('fits', row.lastChild.previousSibling.scrollWidth <= row.lastChild.previousSibling.clientWidth + 1);
    if (top) $('main').scrollTop = 0;
    if (top && data) motion.enter(page, side); else motion.settled(page);
  }
  /* The server sends a match once and names it by id where it repeats (matchday_site._compact). */
  function unpack(fresh) {
    if (!fresh || !Array.isArray(fresh.highlight_games)) return fresh;
    const rows = new Map(fresh.highlight_games.map(g => [g.id, g]));
    const whole = (list, build) => (list || []).map(x => typeof x === 'string' ? rows.get(x) : Array.isArray(x) ? build(x) : x).filter(Boolean);
    return { ...fresh, games: whole(fresh.games), outcome_results: whole(fresh.outcome_results, ([id, outcome, correct]) => rows.has(id) && { ...rows.get(id), outcome, correct }) };
  }
  /* Live scores travel apart from the page data, so a goal needs one small message.
     This lays them over the last page data; a verified final is never touched. */
  function withLive(base, live) {
    const now = live && live.games || {};
    if (!base || base.error || !Object.keys(now).length) return base;
    const over = g => g.final || g.status === 'void' || ['done', 'void'].includes(g.state);
    const mark = g => !g || over(g) || !now[g.id] ? g : { ...g, live: now[g.id], ...(g.state ? { state: 'live' } : {}) };
    return { ...base, games: base.games.map(mark), highlight_games: (base.highlight_games || []).map(mark),
      picks: (base.picks || []).map(mark), pick: mark(base.pick),
      doubles: base.doubles.map(d => d.games.some(g => now[g.id])
        ? { ...d, games: d.games.map((g, i) => d.finals[i] ? g : mark(g)), live_lines_possible: (live.doubles || {})[d.day] } : d) };
  }
  let base = null, version = null, signature = '', liveSignature = '';
  const showsLive = () => ['home', 'matches', 'score', 'five', 'ten', 'wdl'].includes(state.page);
  function receive(sent, view, date) {
    if (sent && sent.same) {                    // nothing new was saved: only live scores and the check time
      if (!base || sent.version !== version) { version = null; ask(); return; }
      Object.assign(base, { source_checked_at: sent.source_checked_at, source_stale: sent.source_stale, live: sent.live });
      const next = JSON.stringify(sent.live);
      data = withLive(base, sent.live);
      if (next !== liveSignature && showsLive()) draw(); else head();
      liveSignature = next;
      return;
    }
    const fresh = unpack(sent);
    const { now, refreshing, live, answers, source_checked_at, version: name, ...rest } = fresh || {}, next = JSON.stringify(rest);
    const nextLive = JSON.stringify(live), same = next === signature;
    const firstTime = !data;
    version = name || null; base = fresh; data = withLive(fresh, live);
    if (same && nextLive === liveSignature) { head(); return; }
    signature = next; liveSignature = nextLive;
    if (data && !data.error) {
      if (!data.days.includes(state.day) || !gamesOn(state.day).length) Object.assign(state, { day: data.focus, league: 'All', list: 0 });
      if (firstTime) {
        const wanted = { matches: 'matches', topscore: 'matches', predict: 'matches', doubles: 'five', archive: 'archive', agents: 'agents', history: 'efive', methods: 'methods', v47: 'five', single50: 'score', score: 'score', wdl: 'wdl', highlights: 'highlights', how: 'how' }[view];
        if (wanted) state.page = wanted;
        if (wanted === 'wdl' && date) Object.assign(state, { wdlDay: date, wdlLeague: 'All', wdlList: 0 });
        if (wanted === 'score' && date) Object.assign(state, scoreDate(date));
      }
    }
    draw(firstTime);
    if (!same) strip();
  }

  /* ---------- talk to the page that holds this one */
  const tell = (type, extra) => parent.postMessage({ isStreamlitMessage: true, type: 'streamlit:' + type, ...extra }, '*');
  let asked = 0, waiting = false;
  function ask() { asked = Date.now(); waiting = true; tell('setComponentValue', { value: { at: asked, have: version }, dataType: 'json' }); }
  /* Every 5 seconds while a game is being played or an update is loading, else every 10. A lost answer is asked for again. */
  const due = () => Date.now() - asked >= (waiting ? 30000 : !data || data.refreshing || Object.keys((data.live || {}).games || {}).length ? 5000 : 10000);
  addEventListener('message', event => {
    if (event.source !== parent || !event.data || event.data.type !== 'streamlit:render') return;
    const args = event.data.args || {};
    waiting = false;
    if (args.data && args.data.same && base) base.refreshing = args.data.refreshing;
    receive(args.data, args.view, args.date);
  });
  setInterval(() => { if (!document.hidden && due()) ask(); }, 1000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - asked > 2000) ask(); });
  addEventListener('wheel', event => {
    const row = event.target.closest && event.target.closest('.chips');
    if (!row || row.scrollWidth <= row.clientWidth + 1) return;
    const by = Math.abs(event.deltaX) > Math.abs(event.deltaY) ? event.deltaX : event.deltaY;
    if (!by) return;
    row.scrollLeft += by;
    event.preventDefault();
  }, { passive: false });
  setInterval(tick, 1000);
  let wide = innerHeight;
  addEventListener('resize', () => { if (Math.abs(innerHeight - wide) > 60) { wide = innerHeight; draw(); } });
  asked = Date.now();
  draw();
  tell('componentReady', { apiVersion: 1 });
  tell('setFrameHeight', { height: Math.max(600, screen.height || 844) });
})();
