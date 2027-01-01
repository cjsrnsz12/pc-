from PIL import Image
from judge import BattleGuide
from runda import plan, ring, heading
from math import hypot

def frame(cx=29,cy=20,obstacle=False,filled=False):
    im=Image.new('RGB',(64,64))
    for y in range(40):
        for x in range(40):
            d=hypot((x-cx)/6,(y-cy)/5)
            if (.0 if filled else .78)<=d<=1.1:
                im.putpixel((x+12,y+12),(255,201,30))
    if obstacle:im.paste((255,15,10),(35,30,38,35))
    return im

def test_stack():
    for x,y,d in [(29,20,2),(10,20,6),(20,10,0),(20,30,4),(29,29,3)]:
        g=BattleGuide(True)
        im=frame(x,y)
        assert g.evaluate(im,0,True)==-1
        assert g.evaluate(im,.3,True)==d
        assert g.evaluate(None,.4,False)==-1
        assert g.evaluate(im,.5,True)==-1

def test_negative():
    for im,on in [(frame(),False),(frame(20,20),True),(frame(obstacle=True),True),(frame(filled=True),True)]:
        g=BattleGuide(on)
        for t in (0,.2,.4):assert g.evaluate(im,t,True)==-1

def test_rules():
    assert plan('sigil',symbol='A',tiles={'A':(2,5)})==(2,5)
    assert plan('golem',source=(0,0),rune=(5,0),targeted=True)==(9,0)
    assert plan('projectile',source=(0,0),boss=(0,3),targeted=True)==(0,7)
    assert plan('orb',count=3,orb=(3,3)) is None
    assert plan('orb',count=2,orb=(3,3))==(3,3)
    assert plan('portal',inside=2,assigned=True,portal=(1,2)) is None
    assert plan('statue',used={'x'},statues={'x':(0,1),'y':(12,3)})==(12,3)
    assert plan('intercept',source=(0,0),ally=(4,4),targeted=False)==(2,2)
    for event in ('sigil','golem','intercept','orb','portal','statue'):assert plan(event) is None

def test_learning():
    g=BattleGuide()
    g.judge.pending=(3,0)
    g.evaluate(frame(),1.6,True)
    assert g.judge.bias[3]==1
    g.judge.pending=(3,2)
    g.evaluate(None,2.1,False)
    g.evaluate(frame(),3.6,True)
    assert g.judge.bias[3]==1
