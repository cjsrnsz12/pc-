"""Explicitly consented public reports; independent of the retired player directory."""
import json
import os
import re
import tempfile
import unicodedata
import urllib.request
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ENDPOINT = 'https://tswtbtzprkorggdftauz.supabase.co/functions/v1/nyacro-errors'
PUBLISHABLE_KEY = 'sb_publishable_qGUedoBNgD8uPYFFTzxycQ_Hrf67fVy'
PUBLIC_NOTICE = '닉네임과 오류 내용·로그가 누구나 볼 수 있는 오류 보관함에 공개됩니다. 전송하시겠습니까?\n화면 사진과 설정 파일은 보내지 않습니다.'


def nickname(value):
    value = unicodedata.normalize('NFC', value.strip())
    if not 1 <= len(value) <= 20 or any(unicodedata.category(c).startswith('C') for c in value):
        raise ValueError('닉네임을 1~20자로 입력해 주세요. 제어 문자는 사용할 수 없습니다.')
    return value


def scrub(value, limit=8000):
    text = str(value)
    text = re.sub(r'(?i)bearer\s+[A-Za-z0-9._~+/-]+=*', 'Bearer [hidden]', text)
    text = re.sub(r'''(?ix)(["']?(?:token|password|passwd|secret|admin[_-]?key|api[_-]?key|authorization|cookie)["']?\s*[:=]\s*)[^\r\n,;}]+''', r'\1[hidden]', text)
    text = re.sub(r'(?i)(?:[a-z]:\\users\\|/home/|/Users/)[^\\/\s]+', '[user]', text)
    text = re.sub(r'[\w.+%-]+@[\w.-]+\.[A-Za-z]{2,}', '[hidden email]', text)
    text = re.sub(r'\b(?:sb_secret_[A-Za-z0-9_-]+|eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)\b', '[hidden]', text)
    return ''.join(c for c in text if c in '\n\t' or ord(c) >= 32)[-limit:]


def atomic_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as out:
            json.dump(data, out, ensure_ascii=False)
        Path(name).replace(path)
    finally:
        Path(name).unlink(missing_ok=True)


class ReportStore:
    def __init__(self, directory):
        self.path = Path(directory) / 'error-reports.json'
        try:
            self.data = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(self.data, dict): raise ValueError()
        except (OSError, ValueError):
            self.data = {}
        if not isinstance(self.data.get('reports'), list): self.data['reports'] = []

    def name(self):
        try: return nickname(self.data.get('nickname', ''))
        except (ValueError, AttributeError): return ''

    def save_name(self, value):
        self.data['nickname'] = nickname(value)
        atomic_json(self.path, self.data)
        return self.data['nickname']

    def record(self, reason, logs, version, content=''):
        report = dict(id=str(uuid.uuid4()), platform='pc', app_version=version,
                      stop_reason=scrub(reason, 240) or '실행 중 오류', logs=scrub(logs),
                      content=scrub(content, 80), occurred_at=datetime.now(timezone.utc).isoformat())
        # Coalesce repeated callbacks for the same failure, including queued ones.
        for old in self.data['reports'][:5]:
            if old.get('stop_reason') == report['stop_reason']:
                try:
                    age = datetime.now(timezone.utc) - datetime.fromisoformat(old['occurred_at'])
                    if age.total_seconds() < 120: return None
                except (KeyError, ValueError): pass
        report['status'] = 'pending'
        self.data['reports'] = [report] + self.data['reports'][:19]
        atomic_json(self.path, self.data)
        return report

    def pending(self):
        return next((r for r in self.data['reports'] if r.get('status') == 'pending'), None)

    def mark(self, report, status):
        report['status'] = status
        atomic_json(self.path, self.data)


class ErrorAPI:
    def __init__(self, opener=None):
        self.opener = opener or urllib.request.urlopen

    def call(self, op, **fields):
        request = urllib.request.Request(ENDPOINT, data=json.dumps(dict(op=op, **fields), ensure_ascii=False).encode(),
                                         headers={'apikey': PUBLISHABLE_KEY, 'Content-Type': 'application/json'}, method='POST')
        with self.opener(request, timeout=12) as response:
            raw = response.read(200001)
        if len(raw) > 200000: raise ValueError('서버 응답이 너무 큽니다.')
        data = json.loads(raw)
        if not isinstance(data, dict) or data.get('ok') is not True:
            raise ValueError('오류 보관함에 연결하지 못했습니다. 잠시 후 다시 시도해 주세요.')
        return data

    def submit(self, report, name, consent=False):
        if consent is not True: raise ValueError('공개 전송 확인이 필요합니다.')
        fields = {k: report[k] for k in ('platform', 'app_version', 'stop_reason', 'logs', 'content', 'occurred_at')}
        return self.call('errors_submit', report_id=str(uuid.UUID(report['id'])), nickname=nickname(name),
                         consent_public=True, report=fields)

    def listing(self, offset=0): return self.call('errors_list', offset=offset)

    def read(self, report_id):
        report = self.call('errors_read', report_id=str(uuid.UUID(report_id)))['report']
        if not isinstance(report, dict) or report.get('id') != report_id: raise ValueError('오류 기록을 확인할 수 없습니다.')
        return report


def download_name(report):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(report.get('nickname', '사용자'))).strip(' .')[:30] or '사용자'
    return f'냐크로_오류_{name}_{str(uuid.UUID(report["id"]))[:8]}.zip'


def export_report(report, destination):
    """Fixed entry names: the supplied nickname never becomes a ZIP member path."""
    safe = {k: report.get(k, '') for k in ('id', 'nickname', 'platform', 'app_version', 'content', 'stop_reason', 'logs', 'occurred_at', 'received_at')}
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('오류 정보.json', json.dumps(safe, ensure_ascii=False, indent=2))
        archive.writestr('오류 내용.txt', '\n'.join(f'{k}: {v}' for k, v in safe.items()))
    return Path(destination)
