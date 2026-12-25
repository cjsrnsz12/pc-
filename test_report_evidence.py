import base64,io,json,time,uuid,zipfile
import numpy as np
import pytest
from PIL import Image
from report_evidence import screenshot,image_bytes
from error_reports import ReportStore,ErrorAPI,export_report


def test_game_frame_is_resized_bounded_and_validated():
    photo=screenshot(np.zeros((2000,1600,3),dtype=np.uint8))
    assert (photo['width'],photo['height'])==(768,960)
    assert len(image_bytes(photo))<=131072
    with pytest.raises(ValueError): image_bytes(dict(photo,width=9600))
    with pytest.raises(ValueError): image_bytes(dict(photo,data='!'*100))


def test_pending_evidence_survives_restart_and_later_error(tmp_path):
    photo=screenshot(np.zeros((100,80,3),dtype=np.uint8));logs='처음 단계\n'+'x'*12000+'\n입장하기 클릭'
    r=ReportStore(tmp_path).record('오류',logs,'1.1.75',screenshot=photo)
    restored=ReportStore(tmp_path).pending()
    assert restored['logs']==logs and restored['screenshot']==photo
    export_report(dict(restored,nickname='차차'),tmp_path/'error.zip')
    with zipfile.ZipFile(tmp_path/'error.zip') as z:
        assert z.read('오류 화면.jpg')==image_bytes(photo)
        assert z.read('진행 기록.txt').decode()==logs
        assert json.loads(z.read('오류 정보.json'))['nickname']=='차차'
        assert json.loads(z.read('화면 정보.json'))['captured_at']==photo['captured_at']


def test_photo_is_only_sent_if_separately_selected(tmp_path):
    calls=[]
    def opener(req,timeout): calls.append(json.loads(req.data));return io.BytesIO(b'{"ok":true}')
    photo=screenshot(np.zeros((100,80,3),dtype=np.uint8))
    report=ReportStore(tmp_path).record('오류','로그','1.1.75',screenshot=photo)
    api=ErrorAPI(opener);api.submit(report,'차차',consent=True)
    assert 'screenshot' not in calls[-1]['report'] and not calls[-1]['consent_screenshot']
    api.submit(report,'차차',consent=True,include_screenshot=True)
    assert calls[-1]['report']['screenshot']==photo and calls[-1]['consent_screenshot']


def test_legacy_report_exports_logs_and_missing_photo_note(tmp_path):
    export_report(dict(id=str(uuid.uuid4()),logs='이전 로그'),tmp_path/'old.zip')
    with zipfile.ZipFile(tmp_path/'old.zip') as z:
        assert '오류 화면.jpg' not in z.namelist()
        assert z.read('진행 기록.txt').decode()=='이전 로그'
        assert '사진이 없습니다' in z.read('화면 안내.txt').decode()
