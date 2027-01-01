"""Screen grid coordinates are relative to the player, positive Y down."""
from math import atan2, pi, hypot

def heading(x,y):
    return -1 if hypot(x,y)<2 else round(atan2(x,-y)*4/pi)%8

def ring(pixels):
    # Require a single hollow ellipse with support in at least 10 of 12 sectors.
    gold={(j%41-20,j//41-20) for j,(r,g,b) in enumerate(pixels)
          if r>=180 and .65*r<=g<=.94*r and b<g*.55}
    if not 15<=len(gold)<=180:return None
    xs,ys=zip(*gold)
    x,y=(max(xs)+min(xs))/2,(max(ys)+min(ys))/2
    a,b=max(xs)-x,max(ys)-y
    if not (4<=a<=13 and .48*a<=b<=1.1*a):return None
    sectors=set()
    for u,v in gold:
        dx,dy=(u-x)/a,(v-y)/b
        if not .57<=hypot(dx,dy)<=1.25:return None
        sectors.add(int((atan2(dy,dx)+pi)*6/pi)%12)
    return (x,y) if len(sectors)>=10 else None

def plan(event, player=(0,0), **data):
    """Return a target relative to player, or None for unresolved events."""
    def point(key):
        return data.get(key)
    if event in ('golem','projectile') and data.get('targeted'):
        source=point('source')
        anchor=point('rune' if event=='golem' else 'boss')
        if source and anchor:
            x,y=anchor[0]-source[0],anchor[1]-source[1]
            d=hypot(x,y)
            if d:return anchor[0]+4*x/d,anchor[1]+4*y/d
    if event=='sigil' and data.get('symbol'):
        return data.get('tiles',{}).get(data['symbol'])
    if event=='stack':return point('ring')
    if event=='orb' and 0<=data.get('count',4)<3:return point('orb')
    if event=='intercept' and data.get('targeted') is False and point('ally') and point('source'):
        return tuple((a+b)/2 for a,b in zip(point('ally'),point('source')))
    if event=='portal' and data.get('assigned') and 0<=data.get('inside',2)<2:return point('portal')
    if event=='statue' and 'used' in data:
        return min((p for name,p in data.get('statues',{}).items() if name not in data['used']),
                   key=lambda p:hypot(p[0]-player[0],p[1]-player[1]),default=None)
    if event in ('trap','crystal','slab') and data.get('assigned'):return point(event)
    return None
