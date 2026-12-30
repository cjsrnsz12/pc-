from judge import BattleGuide
from PIL import Image
from threading import Event

def test_move_and_abort():
    guide=BattleGuide()
    im=Image.new('RGB',(800,1000));im.paste((220,20,20),(370,420,490,580))
    assert guide.evaluate(im,0,True)==-1
    i=guide.evaluate(im,.2,True)
    assert i in (5,6,7)
    assert guide.evaluate(None,.3,False)==-1
    assert guide.evaluate(im,.4,True)==-1
    assert guide.evaluate(im,3,True)==-1
    e=Event();calls=[]
    class Win:
        def active(self,h):return True
        def ensure_game(self,h):pass
        def GetAsyncKeyState(self,k):return 0
        def keybd_event(self,key,scan,flags,extra):calls.append((key,flags));e.set()
    w=Win();w.u=w
    guide.move(i,w,1,e,3)
    assert calls==[(calls[0][0],0),(calls[0][0],2)]
    assert guide.evaluate(im,3.1,True)==-1
