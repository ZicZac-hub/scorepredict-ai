"""Run the same complete singles-and-doubles revision pass used by the server."""
import argparse
from datetime import datetime, timezone
import json
import os
import time
from pathlib import Path
from types import SimpleNamespace

from rescore_predictions import _read_archive
from revision_jobs import start_or_resume_revision_job, get_revision_status

# This pass asks for every saved match again (about 880 requests on 19 Dec 2026).
# Like V51's back-fill, it waits while the shared API-Football account has used
# this share of its day, so locks, line-ups and results keep their requests.
ACCOUNT_SHARE = 0.6
USAGE = Path('data/prematch/request_usage')


def note_requests(started, before, root=USAGE):
    """Leave this pass's own request count where the account reconciliation reads it
    (``v55_collection``). On 19 Dec 2026 three passes spent 2,357 requests no ledger showed."""
    import api_football
    sent = {k: v - before.get(k, 0) for k, v in api_football.network_requests().items()
            if k != '/status' and v > before.get(k, 0)}
    if not sent:
        return None
    path = Path(root) / (started.date().isoformat() + '.json')
    try:
        saved = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        saved = {}
    passes = saved.get('passes') if isinstance(saved.get('passes'), list) else []
    passes.append({'started_at_utc': started.isoformat(), 'finished_at_utc': datetime.now(timezone.utc).isoformat(),
                   'requests': sum(sent.values()), 'by_endpoint': sent})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'job': 'saved-forecast re-scoring', 'passes': passes}, indent=1, sort_keys=True) + '\n',
                    encoding='utf-8')
    return path


def account_has_room(api_key, request=None):
    """Whether the shared account is under ACCOUNT_SHARE, and its status (no quota cost)."""
    import v51_sources as sources
    if request is None:
        from api_football import _request as request
    account = sources.account_status(SimpleNamespace(key=api_key, request=request))
    return sources.headroom(account, ACCOUNT_SHARE), account


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--archive-db', default='predictions.sqlite3')
    args = parser.parse_args()
    room, account = account_has_room(os.environ.get('API_FOOTBALL_KEY', ''))
    if not room:
        print(json.dumps({'state': 'deferred', 'reason': 'account_daily_allowance_share_reached',
                          'account_share': ACCOUNT_SHARE, 'account': account}, indent=2))
        return
    import api_football
    started, before = datetime.now(timezone.utc), api_football.network_requests()
    primary_key = os.environ.get('FOOTBALL_DATA_API_KEY', '')
    primary_get = None
    if primary_key:
        from data import get_json
        primary_get = lambda path: get_json(path, primary_key)
    status = start_or_resume_revision_job(
        api_key=os.environ.get('API_FOOTBALL_KEY', ''), primary_get=primary_get,
        archive_rows=_read_archive(args.archive_db), db_path=args.archive_db, force=True)
    while status.get('state') == 'running':
        time.sleep(1)
        status = get_revision_status()
    note_requests(started, before)
    print(json.dumps(status, indent=2))
    summary=os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with Path(summary).open('a',encoding='utf-8') as handle:
            handle.write('## Saved forecast revision coverage\n\n')
            handle.write(f"State: {status.get('state')}. Singles revised: {status.get('revised',0)}; skipped: {status.get('skipped',0)}. Double sets revised: {status.get('revised_pairs',0)}; skipped: {status.get('skipped_pairs',0)}.\n")
            if status.get('state')=='incomplete':
                handle.write('\nCoverage is partial. Inspect revision reports for unavailable histories or identities; originals remain unchanged.\n')
    if status.get('state') == 'error':
        raise SystemExit('Revision run failed; original forecasts remain unchanged.')


if __name__ == '__main__':
    main()
