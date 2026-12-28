import ssl,certifi,updates

def test_bundled_trust_keeps_verification():
    c=updates.update_tls_context()
    assert c.verify_mode==ssl.CERT_REQUIRED and c.check_hostname
    assert c.cert_store_stats()['x509_ca']>50
    assert __import__('pathlib').Path(certifi.where()).is_file()

def test_download_passes_verified_context(tmp_path,monkeypatch):
    import hashlib,io
    calls=[];data=b'MZ-safe'
    class Response(io.BytesIO):
        headers={}
        def geturl(self):return 'https://release-assets.githubusercontent.com/file'
    def open_(*a,**kw):calls.append(kw);return Response(data)
    monkeypatch.setattr(updates,'urlopen',open_)
    r={'version':'v1.0.2','asset':{'browser_download_url':'https://github.com/cjsrnsz12/pc-/releases/download/v1.0.2/AbyssHelper.exe','size':len(data),'digest':'sha256:'+hashlib.sha256(data).hexdigest()}}
    updates.download_release(r,tmp_path/'test.exe')
    assert calls[0]['context'].verify_mode==ssl.CERT_REQUIRED and calls[0]['context'].check_hostname
