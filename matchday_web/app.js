'use strict';
/* Draws the website from the data sent by matchday_site.py. Text from feeds is
   always added as text, never as HTML. */
(() => {
  const ZONE = 'Australia/Sydney';
  const $ = id => document.getElementById(id);
  let data = null;
  const state = { page: 'home', day: null, league: 'All', list: 0, game: null, dday: null };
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
    left: 'm15 5-7 7 7 7', right: 'm9 5 7 7-7 7', tick: 'm4.500 12.500 5 5L19.500 7', cross: 'M6 6l12 12M18 6 6 18',
  };
  function icon(name, size, width) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('width', size || 24); svg.setAttribute('height', size || 24);
    svg.setAttribute('aria-hidden', 'true'); if (width) svg.style.strokeWidth = width;
    path.setAttribute('d', ICONS[name]); svg.append(path); return svg;
  }
  function kit(team, size, cls) {
    const [body, sleeve, trim, pattern, other] = kitOf(team).split(',');
    let paint = body;
    if (pattern === 'stripes') paint = `repeating-linear-gradient(90deg,${other} 0 6.2%,${body} 6.2% 12.4%)`;
    if (pattern === 'hoops') paint = `repeating-linear-gradient(0deg,${other} 0 9%,${body} 9% 18%)`;
    if (pattern === 'halves') paint = `linear-gradient(90deg,${body} 50%,${other} 50%)`;
    if (pattern === 'centre') paint = `linear-gradient(90deg,${body} 38%,${other} 38% 62%,${body} 62%)`;
    if (pattern === 'diagonal') paint = `linear-gradient(135deg,${body} 50%,${other} 50%)`;
    const part = (name, fill) => el('u', { style: `--m:url(img/kit-${name}.webp);background:${fill}` });
    return el('span', { cls: 'kit ' + (cls || ''), style: `--s:${size}px`, 'aria-hidden': 'true' },
      part('body', paint), part('sleeve', sleeve), part('trim', trim), el('img', { src: 'img/kit-shade.webp', alt: '' }));
  }
  const num = (text, cls) => el('span', { cls: 'num ' + (cls || '') }, text);
  const dash = score => String(score).replace('-', '–');
  const pct = value => (value >= 10 ? Math.round(value) : value.toFixed(1)) + '%';
  const time = iso => new Intl.DateTimeFormat('en-AU', { timeZone: ZONE, hour: 'numeric', minute: '2-digit', hour12: true }).format(new Date(iso)).replace(/ /g, ' ').toLowerCase();
  const onDay = (day, options) => new Intl.DateTimeFormat('en-AU', { timeZone: 'UTC', ...options }).format(new Date(day + 'T12:00:00Z'));
  const longDay = day => `${onDay(day, { weekday: 'long' })} ${onDay(day, { day: 'numeric', month: 'short' })}`;
  const shortDay = day => `${onDay(day, { weekday: 'short' })} ${onDay(day, { day: 'numeric', month: 'short' })}`;
  const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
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
  /* The order the arrows follow on the one-game page: the 1 game pick first. */
  function tour() {
    const pick = data.pick;
    const day = pick ? pick.day : data.focus;
    const rest = gamesOn(day).filter(g => g.state === 'next' && !(pick && g.id === pick.id));
    return pick ? [{ ...gameOf(pick), pick: true }, ...rest] : rest;
  }

  /* ---------- shared pieces */
  function modes(active) {
    return el('div', { cls: 'modes' }, [['score', '1 game'], ['five', '5 doubles'], ['ten', '10 doubles'], ['wdl', 'Win/draw']]
      .map(([page, name]) => el('button', { 'aria-current': active === page && 'page', on: () => go(page) }, name)));
  }
  function dayStrip() {
    return el('div', { cls: 'days' }, data.days.map(day => el('button', { 'aria-pressed': String(day === state.day), on: () => set({ day, league: 'All', list: 0 }) },
      el('span', {}, onDay(day, { weekday: 'short' })), num(onDay(day, { day: 'numeric' })))));
  }
  function chips() {
    const names = leagues(gamesOn(state.day));
    if (names.length < 3) return null;
    return el('div', { cls: 'chips' }, names.map(name => el('button', { 'aria-pressed': String(name === state.league), on: () => set({ league: name, list: 0 }) }, name === 'All' ? 'All games' : name)));
  }
  function pager(total, size) {
    const pages = Math.ceil(total / size);
    if (pages < 2) return null;
    const at = Math.min(state.list, pages - 1);
    const turn = (step, name, label) => el('button', { cls: 'round tap', 'aria-label': label, disabled: (at + step < 0 || at + step >= pages) && 'disabled', on: () => set({ list: at + step }) }, icon(name, 22, 2.600));
    return el('div', { cls: 'pager' }, turn(-1, 'left', 'Previous games'), el('span', {}, `${at * size + 1} to ${Math.min(total, (at + 1) * size)} of ${total}`), turn(1, 'right', 'Next games'));
  }
  const none = text => el('p', { cls: 'empty' }, text);
  const noGames = () => none(state.day < data.today ? 'No games to show for this day.' : `Scores for ${onDay(state.day, { weekday: 'long' })} come out about a day before kick-off.`);
  const fits = (used, row, least) => Math.max(least, Math.floor((innerHeight - used) / row));

  function ratePanel() {
    const p = data.performance || {};
    const metrics = [['single', '1 game · 7 scores'], ['exact', 'Match · top score'], ['five', '5 doubles'], ['ten', '10 doubles']];
    return el('section', { cls: 'card panel', style: 'margin-top:12px' },
      el('h2', {}, 'Verified win rates'),
      el('div', { style: 'display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px' },
        metrics.map(([key, name]) => {
          const m = p[key] || {};
          return el('div', { style: 'padding:10px;border:1px solid #dce6dc;border-radius:12px;min-width:0' },
            el('b', {}, name), el('div', { cls: 'num', style: 'font-size:26px' }, m.rate == null ? '—' : m.rate.toFixed(1) + '%'),
            el('small', {}, `${m.wins || 0} wins · ${m.losses || 0} losses`),
            el('div', {}, el('small', {}, `${m.settled || 0} verified · ${m.pending || 0} pending · ${m.void || 0} void`)));
        })),
      el('p', { style: 'font-size:12px;margin:8px 0 0' }, 'Wins ÷ verified completed predictions. Pending, void and preview entries are excluded. Each category is measured separately.'));
  }

  /* ---------- pages */
  const pages = {
    home() {
      const pick = data.pick, dbl = doubleOf(), next = pick && gameOf(pick);
      const count = gamesOn(data.focus).length;
      const tile = (page, name, note, pic, hot) => el('button', { cls: 'tile tap' + (hot ? ' hot' : ''), on: () => go(page) }, el('span', { cls: 'pic' }, pic), el('span', {}, el('span', { cls: 'num name', style: 'display:block' }, name), el('small', {}, note)));
      const box = (text, cls) => num(text, 'sb ' + (cls || ''));
      const pair = dbl ? [box(dash(dbl.lines[0][0])), '+', box(dash(dbl.lines[0][2]))] : [box('–'), '+', box('–')];
      return [
        el('div', { cls: 'num brand' }, 'ZicZac Predict AI'),
        el('div', { cls: 'hero' },
          el('div', { cls: 'ballshadow' }), el('div', { cls: 'ballbox', 'aria-hidden': 'true' }, el('div', { cls: 'ball' })),
          el('h1', {}, 'Pick your', el('br'), 'prediction'), el('div', { cls: 'sub' }, `${longDay(data.focus)}, ${plural(count, 'game')}`)),
        el('div', { cls: 'tiles' },
          tile('score', '1 game', 'Correct score', pick ? [box(dash(pick.top[0][0])), num(pct(pick.top[0][1]), 'name')] : [box('–')], true),
          tile('five', '5 doubles', dbl ? `Total chance ${dbl.five}%` : 'Coming soon', pair),
          tile('ten', '10 doubles', dbl ? `Total chance ${dbl.ten}%` : 'Coming soon', [box('5'), '+', box('5')]),
          tile('wdl', 'Win or draw', 'Match result', [box('W', 'y'), box('D', 'l'), box('L', 'l')])),
        ratePanel(),
        el('button', { cls: 'card nextup tap', on: () => go('highlights', { hpage: 0 }) },
          el('span', { style: 'flex:1;text-align:left' }, el('b', {}, 'All prediction highlights'), el('small', {}, plural(bars().length, 'prediction') + ' · results and previews')), icon('right', 24, 2.400)),
        next && el('button', { cls: 'card nextup tap', on: () => go('score', { game: next.id }) }, kit(next.home, 44), kit(next.away, 44),
          el('span', { style: 'flex:1' }, el('b', {}, `${next.home} v ${next.away}`), el('small', {}, `1 game pick, ${onDay(next.day, { weekday: 'short' })} ${time(next.ko)}`)), icon('right', 24, 2.400)),
      ];
    },

    highlights() {
      const entries = bars(), size = 20, at = Math.min(state.hpage || 0, Math.max(0, Math.ceil(entries.length / size) - 1));
      return [
        el('h1', { style: 'font-size:32px' }, 'Prediction highlights'),
        el('div', { cls: 'sub' }, plural(entries.length, 'prediction') + ' · Sydney time'),
        ratePanel(),
        !entries.length && none('No saved or upcoming predictions to display.'),
        ...entries.slice(at * size, (at + 1) * size).map(entry => {
          const { item, kind, category, n } = entry;
          const teams = n ? item.games.map(g => g.home + ' v ' + g.away).join(' / ') : item.home + ' v ' + item.away;
          const scores = n ? item.lines.slice(0,n).map(x => dash(x[0]) + ' + ' + dash(x[2])).join(' · ') : item.top.map(x => dash(x[0])).join(' · ');
          const final = n ? item.finals.map(x => x ? dash(x) : '—').join(' / ') : item.final ? dash(item.final) : '—';
          return el('button', { cls: 'card panel tap', style: 'margin-top:8px;text-align:left;width:100%;color:#14291b', on: () => openHighlight(entry) },
            el('div', { style: 'display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap' }, el('b', {}, category), el('b', { style: 'color:' + (kind === 'win' ? '#087a3b' : kind === 'lose' ? '#b3141f' : '#526558') }, kindLabel(kind))),
            el('div', {}, shortDay(item.day) + ' · ' + time(item.ko)),
            el('b', {}, teams), el('div', {}, 'Predicted: ' + scores),
            el('small', {}, 'Final: ' + final));
        }),
        entries.length > size && el('div', { cls: 'pager' },
          el('button', { cls: 'round tap', disabled: at === 0 && 'disabled', 'aria-label': 'Previous highlights', on: () => go('highlights', { hpage: at - 1 }) }, icon('left',22)),
          el('span', {}, `${at * size + 1} to ${Math.min(entries.length,(at + 1) * size)} of ${entries.length}`),
          el('button', { cls: 'round tap', disabled: (at + 1) * size >= entries.length && 'disabled', 'aria-label': 'Next highlights', on: () => go('highlights', { hpage: at + 1 }) }, icon('right',22))),
      ];
    },

    matches() {
      const list = filtered(), size = fits(432, 98, 3), at = Math.min(state.list, Math.max(0, Math.ceil(list.length / size) - 1));
      return [
        el('h1', { style: 'font-size:34px' }, 'Matches'), dayStrip(), chips(),
        list.length ? el('div', { cls: 'card list' }, list.slice(at * size, (at + 1) * size).map(matchRow)) : noGames(),
        pager(list.length, size),
      ];
    },

    score() {
      const list = tour();
      const selectedPick = state.scope === 'single' && (data.picks || []).find(p => p.id === state.game);
      const selectedGame = state.scope === 'exact' && (data.highlight_games || data.games).find(g => g.id === state.game);
      const other = selectedPick ? { ...gameOf(selectedPick), pick: true } : selectedGame ||
        (state.game && !list.some(g => g.id === state.game) && (data.highlight_games || data.games).find(g => g.id === state.game));
      const all = other ? [other, ...list.filter(g => g.id !== other.id)] : list;
      if (!all.length) return [modes('score'), none('The next scores come out about a day before kick-off.')];
      const at = Math.max(0, all.findIndex(g => g.id === state.game)), g = all[at];
      const step = (by, name, label) => el('button', { cls: 'round tap', 'aria-label': label, on: () => set({ game: all[(at + by + all.length) % all.length].id }) }, icon(name, 22, 2.600));
      const top = g.top.slice(0, 7), rest = 100 - top.reduce((sum, x) => sum + x[1], 0);
      const label = g.state === 'void' ? 'Void' : g.state === 'done' ? `Final ${dash(g.final)} · ${g.won ? 'Win' : 'Loss'}` : g.state === 'live' ? 'Awaiting result' : g.locked ? 'Locked' : g.pick ? '1 game preview' : 'Upcoming preview';
      return [
        modes('score'),
        el('div', { cls: 'when' }, el('span', { cls: 'pill' + (g.pick ? ' y' : '') }, label), el('span', {}, `${shortDay(g.day)}, ${time(g.ko)}`)),
        el('div', { cls: 'duel' }, el('div', { cls: 'side' }, kit(g.home, 112, 'big'), g.home),
          el('div', { cls: 'mid' }, el('h1', { cls: 'num', 'aria-label': `Most likely score ${top[0][0]}` }, dash(top[0][0])), el('span', { cls: 'chance' }, `${pct(top[0][1])} chance`)),
          el('div', { cls: 'side' }, kit(g.away, 112, 'big b'), g.away)),
        all.length > 1 && el('div', { cls: 'pager', style: 'margin:0' }, step(-1, 'left', 'Previous game'), el('span', {}, `Game ${at + 1} of ${all.length}`), step(1, 'right', 'Next game')),
        el('div', { cls: 'grow' }),
        el('div', { cls: 'card panel' }, el('h2', {}, 'Most likely scores', g.pick && el('small', {}, `${top.reduce((sum, x) => sum + x[1], 0).toFixed(0)}% one of these 7`)),
          el('div', { cls: 'grid8' }, top.map(([s, p], i) => el('div', { cls: 'opt' + (i ? '' : ' y') }, num(dash(s)), pct(p))), el('div', { cls: 'opt word' }, num('Other'), pct(Math.max(0, rest)))),
          g.hda && el('h2', {}, 'Who wins'), g.hda && split(g)),
      ];
    },

    five: () => doublesPage(5),
    ten: () => doublesPage(10),

    wdl() {
      const list = filtered().filter(g => g.hda), size = fits(400, 116, 3), at = Math.min(state.list, Math.max(0, Math.ceil(list.length / size) - 1));
      return [
        modes('wdl'), el('h1', { style: 'margin-top:14px' }, 'Win, draw or lose'), el('div', { cls: 'sub' }, `${shortDay(state.day)}, yellow is the pick`),
        chips(),
        list.length ? el('div', { cls: 'card list' }, list.slice(at * size, (at + 1) * size).map(winRow)) : noGames(),
        pager(list.length, size),
      ];
    },
  };

  function matchRow(g) {
    const over = g.state === 'done', live = g.state === 'live';
    const clock = time(g.ko).split(' ');
    const line = team => el('span', {}, kit(team, 36), el('em', {}, team));
    return el('button', { cls: 'row', on: () => go('score', { game: g.id }) },
      el('span', { cls: 't' }, num(clock[0]), el('small', {}, live ? 'live' : clock[1])),
      el('span', { cls: 'teams' }, line(g.home), line(g.away)),
      over ? el('span', { cls: 'pickbox ' + (g.won ? 'won' : 'lost') }, num(dash(g.final)), el('b', {}, g.won ? 'Win' : `Pick ${dash(g.top[0][0])}`))
        : el('span', { cls: 'pickbox' + (live ? ' wait' : '') }, num(dash(g.top[0][0])), el('b', {}, pct(g.top[0][1]))));
  }
  function winRow(g) {
    const best = g.hda.indexOf(Math.max(...g.hda));
    return el('div', { cls: 'wrow' }, el('div', { cls: 'wtop' }, kit(g.home, 32), kit(g.away, 32), el('span', {}, `${g.home} v ${g.away}`), el('small', {}, g.state === 'done' ? dash(g.final) : time(g.ko))),
      el('div', { cls: 'three' }, [g.home, 'Draw', g.away].map((name, i) => el('div', { cls: i === best && 'y' }, el('em', {}, name), el('b', {}, g.hda[i] + '%')))));
  }
  function split(g) {
    const best = g.hda.indexOf(Math.max(...g.hda));
    return el('div', { cls: 'split' }, ['Home', 'Draw', 'Away'].map((name, i) => el('span', { cls: i === best && 'y', style: `flex:${g.hda[i]} 1 0` }, `${name} ${g.hda[i]}%`)));
  }
  function doubleOf() {
    const list = data.doubles;
    return list.find(d => d.day === state.dday) || list.find(d => d.day === data.focus) || list.find(d => !started(d.ko)) || list[list.length - 1] || null;
  }
  function doublesPage(n) {
    const d = doubleOf(), page = n === 5 ? 'five' : 'ten';
    if (!d) return [modes(page), el('h1', { style: 'margin-top:14px' }, `Exact ${n} doubles`), none('The next doubles come out about a day before kick-off.')];
    const won = n === 5 ? d.won5 : d.won10, done = d.finals.every(Boolean), ten = n === 10;
    const size = ten ? 28 : 46;
    const head = g => el('div', {}, el('div', { cls: 'kits' }, kit(g.home, size), kit(g.away, size)), g.home, el('br'), `v ${g.away}`);
    const lock = d.status === 'void' ? 'Void' : d.locked ? 'Locked' : 'Preview';
    return [
      modes(page),
      el('h1', { style: 'margin-top:12px' + (ten ? ';font-size:32px' : '') }, `Exact ${n} doubles`),
      el('div', { cls: 'dbar' }, data.doubles.length > 1 ? el('div', { cls: 'chips' }, data.doubles.map(x => el('button', { 'aria-pressed': String(x === d), on: () => set({ dday: x.day }) }, shortDay(x.day)))) : `${shortDay(d.day)},`,
        el('span', {}, `${time(d.ko)}. ${lock}`)),
      el('div', { cls: 'grow' }),
      el('div', { cls: 'card dbl' + (ten ? ' ten' : '') },
        el('div', { cls: 'dhead' }, head(d.games[0]), el('span', { cls: 'sp' }), head(d.games[1]), el('span', { cls: 'ch' }, 'Chance')),
        d.lines.slice(0, n).map(([a, pa, b, pb, p], i) => el('div', { cls: 'dline' + (done && d.finals[0] === a && d.finals[1] === b ? ' hit' : i ? '' : ' y') },
          el('i', {}, String(i + 1)), el('span', { cls: 'cell' }, num(dash(a)), pct(pa)), el('b', {}, '+'), el('span', { cls: 'cell' }, num(dash(b)), pct(pb)), num(p.toFixed(1) + '%', 'ch'))),
        d.status === 'void' ? el('div', { cls: 'total' }, 'Void · excluded from win rate') :
        won === null ? el('div', { cls: 'total' }, d.locked ? 'Awaiting verified result' : 'Preview estimate', num((ten ? d.ten : d.five).toFixed(1) + '%'))
          : el('div', { cls: 'total ' + (won ? 'won' : 'lost') }, d.finals.some(Boolean) ? `Final ${d.finals.map(f => f ? dash(f) : '?').join(' and ')}` : 'Final', num(won ? 'Win' : 'Lose'))),
    ];
  }

  /* Responsible gambling note, at the foot of every page. */
  function care() {
    const call = el('a', { href: 'tel:1800858858' }, '1800 858 858');
    const site = (href, name) => el('a', { href, target: '_blank', rel: 'noopener' }, name);
    return el('footer', { cls: 'care' }, el('b', {}, '18+ only. Gamble responsibly. '),
      state.page === 'home'
        ? ['These scores are estimates and most exact-score bets lose. Only bet what you can afford to lose. Free help, 24 hours a day: ', call, ' or ', site('https://www.gamblinghelponline.org.au', 'gamblinghelponline.org.au'), '. To block yourself from betting sites: ', site('https://www.betstop.gov.au', 'betstop.gov.au'), '.']
        : ['Most exact-score bets lose. Free help, 24 hours a day: ', call, '.']);
  }

  /* ---------- result bar */
  let turn = 0, timer = null;
  const kindLabel = kind => ({win:'Win', lose:'Loss', pending:'Pending', locked:'Locked', void:'Void', next:'Preview'}[kind]);
  function highlightKind(item, won) {
    if (item.status === 'void' || item.state === 'void') return 'void';
    if (won === true) return 'win';
    if (won === false) return 'lose';
    if (item.locked) return started(item.ko) ? 'pending' : 'locked';
    return 'next';
  }
  function bars() {
    const out = [];
    for (const item of data.picks || (data.results || []).concat(data.pick ? [data.pick] : []))
      out.push({ category: '1 game · 7 scores', scope: 'single', kind: highlightKind(item, item.won), item });
    for (const item of data.highlight_games || data.games || [])
      out.push({ category: 'Match · top score', scope: 'exact', kind: highlightKind(item, item.won), item });
    for (const item of data.doubles || [])
      for (const n of [5,10]) out.push({ category: n + ' doubles', n, kind: highlightKind(item, n === 5 ? item.won5 : item.won10), item });
    const priority = entry => ['next','locked','pending'].includes(entry.kind) ? 0 : 1;
    return out.sort((a,b) => priority(a)-priority(b) || (priority(a) ? b.item.ko.localeCompare(a.item.ko) : a.item.ko.localeCompare(b.item.ko)));
  }
  function openHighlight({ item, n, scope }) {
    if (n) go(n === 5 ? 'five' : 'ten', { dday: item.day });
    else go('score', { game: item.id, scope });
  }
  function bar(entry) {
    const { kind, item, n, category } = entry;
    const cls = kind === 'win' || kind === 'lose' ? kind : 'next';
    const first = n ? item.games[0] : item;
    const second = n ? item.games[1] : null;
    const label = n ? n + ' doubles' : category;
    const score = n ? dash(item.lines[0][0]) + ' + ' + dash(item.lines[0][2]) : dash(item.top[0][0]);
    const result = n ? item.finals.filter(Boolean).map(dash).join(' / ') : item.final ? dash(item.final) : '';
    const scoreText = result ? 'Pick ' + score + ' · Final ' + result : 'Pick ' + score;
    return el('button', { cls: 'res ' + cls, on: () => openHighlight(entry), 'aria-label': label + ': ' + kindLabel(kind) + ', ' + scoreText },
      el('span', { cls: 'kits' }, kit(first.home, 30), num('v'), kit(first.away, 30)),
      el('span', { cls: 'txt' }, el('b', {}, first.home + ' v ' + first.away),
        el('b', {}, (second ? second.home + ' v ' + second.away + ' · ' : '') + scoreText)),
      el('span', { cls: 'badge num' }, kindLabel(kind)));
  }
  function strip() {
    const box = $('strip'), list = data && !data.error ? bars() : [];
    clearInterval(timer);
    box.hidden = !list.length;
    if (!list.length) return;
    const show = () => {
      const old = box.querySelector('.res:not(.out)');
      const next = () => box.replaceChildren(bar(list[turn % list.length]));
      if (!old) return next();
      old.classList.add('out'); setTimeout(next, 320);
    };
    box.replaceChildren(); show();
    if (list.length > 1) timer = setInterval(() => { if (!document.hidden) { turn += 1; show(); } }, 4200);
  }

  /* ---------- draw */
  function nav() {
    const active = { home: 'home', highlights: 'home', matches: 'matches', score: 'score', five: 'five', ten: 'five', wdl: 'score' }[state.page];
    $('nav').replaceChildren(...[['home', 'Home'], ['matches', 'Matches'], ['score', 'Score'], ['five', 'Doubles']]
      .map(([page, name]) => el('button', { 'aria-current': active === page && 'page', on: () => go(page, page === 'score' ? { game: null } : null) }, icon(page, 25), name)));
  }
  function draw(top) {
    if (!pages[state.page]) state.page = 'home';
    nav();
    const body = !data ? [none("Loading today's scores")] : data.error ? [none('The scores are being refreshed. Please look again in a few minutes.')] : pages[state.page]();
    $('main').replaceChildren(el('div', { cls: 'page' }, body, care()));
    if (top) $('main').scrollTop = 0;
  }
  let signature = '';
  function receive(fresh, view) {
    const { now, refreshing, ...rest } = fresh || {}, next = JSON.stringify(rest);
    if (next === signature) return;
    const firstTime = !data;
    signature = next; data = fresh;
    if (!data.error) {
      if (!data.days.includes(state.day) || !gamesOn(state.day).length) Object.assign(state, { day: data.focus, league: 'All', list: 0 });
      if (firstTime) {
        const wanted = { matches: 'matches', topscore: 'matches', predict: 'matches', doubles: 'five', v47: 'five', single50: 'score' }[view];
        if (wanted) state.page = wanted;
      }
    }
    draw(firstTime); strip();
  }

  /* ---------- talk to the page that holds this one */
  const tell = (type, extra) => parent.postMessage({ isStreamlitMessage: true, type: 'streamlit:' + type, ...extra }, '*');
  let asked = 0;
  function ask() { asked = Date.now(); tell('setComponentValue', { value: { at: asked }, dataType: 'json' }); }
  addEventListener('message', event => {
    if (event.source !== parent || !event.data || event.data.type !== 'streamlit:render') return;
    const args = event.data.args || {};
    receive(args.data, args.view);
    if (args.data && args.data.refreshing) setTimeout(ask, 20000);
  });
  setInterval(() => { if (!document.hidden && Date.now() - asked > 290000) ask(); }, 30000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - asked > 290000) ask(); });
  let wide = innerHeight;
  addEventListener('resize', () => { if (Math.abs(innerHeight - wide) > 60) { wide = innerHeight; draw(); } });
  asked = Date.now();
  draw();
  tell('componentReady', { apiVersion: 1 });
  tell('setFrameHeight', { height: Math.max(600, screen.height || 844) });
})();
