from download_center import DOWNLOAD_CENTER_URL,open_download_center

def test_fixed_site_and_browser_failures():
    calls=[]
    assert open_download_center(lambda url,**kw:calls.append((url,kw)) or True)
    assert calls==[(DOWNLOAD_CENTER_URL,{'new':2})]
    assert not open_download_center(lambda *a,**kw:False)
    def blocked(*a,**kw):raise OSError('no browser')
    assert not open_download_center(blocked)
