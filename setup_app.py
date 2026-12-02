"""Fetch the published browser app as ordinary files and verify the pinned release."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
DEST = ROOT / 'app'
ORIGIN = 'https://goldstandardservicehub.com'
LOCK = ROOT / 'app-files.json'
OMIT = {
    'welcome.js', 'welcome.css', 'heycatch.js', 'analytics.js',
    'analytics-config.js', 'vendor/posthog.js', 'vendor/PostHog-LICENSE.txt',
}


def app_map(mapping):
    return {name: path for name, path in mapping.items() if name not in OMIT}


def app_html(data):
    html = data.decode('utf-8')
    html = re.sub(r'<script\b[^>]*\bsrc="[^"]*/(?:heycatch|analytics|analytics-config)\.js"[^>]*>\s*</script>', '', html, flags=re.I)
    html = re.sub(r'<meta\b[^>]*\b(?:property|name)="(?:og:[^"]+|twitter:[^"]+)"[^>]*>', '', html, flags=re.I)
    def replace_map(match):
        mapping = json.dumps(app_map(json.loads(match[2])), separators=(',', ':'))
        return match[1] + mapping + match[3]
    return re.sub(r'(<script type="application/json" id="gs-asset-map">)([^<]+)(</script>)', replace_map, html).encode()


def fetch_file(record, stage):
    path = record['url']
    command = ['curl', '--fail', '--silent', '--show-error', '--proto', '=https',
               '--connect-timeout', '12', '--max-time', '60', '--retry', '2', ORIGIN + path]
    data = subprocess.check_output(command)
    if record.get('transform') == 'html':
        data = app_html(data)
    elif record.get('transform') == 'manifest':
        manifest = json.loads(data)
        for key in ('assets', 'sourceAssets', 'paths'):
            manifest[key] = app_map(manifest[key])
        data = (json.dumps(manifest, separators=(',', ':')) + '\n').encode()
    if hashlib.sha256(data).hexdigest() != record['sha256']:
        raise ValueError('Release file mismatch: ' + path)
    for name in record['files']:
        target = stage / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def main():
    lock_bytes = LOCK.read_bytes()
    lock = json.loads(lock_bytes)
    marker = '.codex-source'
    identity = hashlib.sha256(lock_bytes).hexdigest()
    if DEST.exists():
        stamped = DEST / marker
        if stamped.is_file() and stamped.read_text().strip() == identity:
            print('The app is already available in app/. Existing edits were kept.')
            return
        sys.exit('The app/ directory already exists. Use a fresh checkout to initialize this release.')
    with tempfile.TemporaryDirectory(prefix='.codex-app-', dir=ROOT) as tmp:
        stage = Path(tmp) / 'app'
        print(f"Loading Gold Standard {lock['version']} revision {lock['revision']}...", flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=7) as workers:
            for _ in workers.map(fetch_file, lock['files'], [stage] * len(lock['files'])):
                pass
        def git(*args):
            subprocess.run(['git', '-C', str(stage), *args], check=True)
        git('init', '--quiet')
        (stage / '.git/info/exclude').write_text('/' + marker + '\n')
        git('add', '--all')
        git('-c', 'user.name=Codex local baseline', '-c', 'user.email=baseline@localhost',
            '-c', 'commit.gpgSign=false', 'commit', '--quiet', '-m', 'Verified published browser app')
        patch = ROOT / 'app-changes.patch'
        if patch.is_file() and patch.stat().st_size:
            git('apply', '--index', '--binary', str(patch))
        (stage / marker).write_text(identity + '\n')
        stage.rename(DEST)
    print('Verified the browser app in app/. Run python3 preview.py to open it locally.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit('Setup could not finish. ' + str(error))
