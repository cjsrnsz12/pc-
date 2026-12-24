import io
import json
import uuid
import zipfile
import pytest
from error_reports import ReportStore, ErrorAPI, nickname, scrub, download_name, export_report


def test_name_saved_independent_of_player_settings(tmp_path):
    store = ReportStore(tmp_path)
    assert store.name() == ''
    store.save_name(' 냥이 ')
    assert ReportStore(tmp_path).name() == '냥이'
    assert not (tmp_path / 'settings.json').exists()


@pytest.mark.parametrize('value', ['', ' ', 'a'*21, 'cat\nname', 'cat\u200b'])
def test_invalid_name(value):
    with pytest.raises(ValueError): nickname(value)


def test_error_dedup_pending_cancel_and_restart(tmp_path):
    store = ReportStore(tmp_path)
    report = store.record('클릭 실패', '로그', '1.1.67', '어비스')
    assert store.record('클릭 실패', '반복 로그', '1.1.67') is None
    assert ReportStore(tmp_path).pending()['id'] == report['id']
    store.mark(report, 'cancelled')
    assert ReportStore(tmp_path).pending() is None


def test_scrubs_credentials_and_private_user_paths():
    value = 'Bearer abc.def.ghi\ntoken=TOPSECRET\npassword: PASSWORD\nC:\\Users\\Alice\\test\n/home/bob/a\na@b.com\nnormal log'
    cleaned = scrub(value)
    for secret in ('abc.def.ghi', 'TOPSECRET', 'PASSWORD', 'Alice', 'bob', 'a@b.com'):
        assert secret not in cleaned
    assert 'normal log' in cleaned
    assert len(scrub('x'*9000)) == 8000


def test_never_sends_without_explicit_consent(tmp_path):
    calls = []
    api = ErrorAPI(lambda *a, **kw: calls.append(a))
    report = ReportStore(tmp_path).record('오류', '로그', '1.1.67')
    with pytest.raises(ValueError): api.submit(report, '냥이')
    assert calls == []


def test_public_report_payload_has_name_without_private_settings(tmp_path):
    calls = []
    def opener(request, timeout):
        calls.append(json.loads(request.data))
        return io.BytesIO(b'{"ok":true}')
    report = ReportStore(tmp_path).record('오류', '로그', '1.1.67')
    report['private_setting'] = 'NEVER SEND'
    ErrorAPI(opener).submit(report, '냥이', consent=True)
    sent = calls[0]
    assert sent['nickname'] == '냥이' and sent['consent_public'] is True
    assert 'private_setting' not in sent['report'] and 'status' not in sent['report']


def test_zip_has_sender_in_filename_and_metadata(tmp_path):
    report = dict(id=str(uuid.uuid4()), nickname='테스트냥', logs='터치 실패', stop_reason='화면 대기')
    path = tmp_path / download_name(report)
    export_report(report, path)
    assert '테스트냥' in path.name
    with zipfile.ZipFile(path) as archive:
        assert json.loads(archive.read('오류 정보.json'))['nickname'] == '테스트냥'
        assert 'nickname: 테스트냥' in archive.read('오류 내용.txt').decode()


def test_filename_cannot_escape_download_folder():
    report = dict(id=str(uuid.uuid4()), nickname='../../evil:*?')
    filename = download_name(report)
    assert '/' not in filename and '\\' not in filename and ':' not in filename


def test_bounded_server_response():
    with pytest.raises(ValueError): ErrorAPI(lambda *a, **kw: io.BytesIO(b'x'*200001)).listing()
