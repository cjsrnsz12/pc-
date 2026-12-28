"""Local image matching, normalized to the 800 × 1000 game client."""
import base64
import json
from dataclasses import dataclass, replace
from pathlib import Path
import cv2
import numpy as np
from engine import Observation
from motion import Stillness
from detail_templates import DETAIL_TEMPLATES
from raid_templates import RAID_TEMPLATES
from hud_templates import HUD_TEMPLATES
from combat_templates import ALTERNATE_SKILL_BADGES, SKILL_BADGES
from functools import lru_cache
from survival_templates import SURVIVAL_TEMPLATES
from party_templates import PARTY_TEMPLATES
from wipe_templates import WIPE_TEMPLATES
from weekend_templates import WEEKEND_TEMPLATES
from wipe import observe_wipe
from restart_overlay import covers
from season_templates import SEASON_TEMPLATES
from food_templates import FOOD_TEMPLATES, FOOD_OPTIONS
from scene_templates import SCENE_TEMPLATES

DUNGEONS = {'허상의 정박지': 'harbor', '광기의 동굴': 'cave', '흩어진 물길': 'water'}
SEASON3_DUNGEONS = {'해저에 버려진 신전':'temple', '환영의 닻':'anchor', '진홍의 요람':'cradle'}
ALL_DUNGEONS = {**DUNGEONS, **SEASON3_DUNGEONS}
SEASON3_DIFFICULTIES = ['입문', '어려움']
DIFFICULTIES = ['입문', '어려움', '매우 어려움', '매우 어려움2']
DIFFICULTY_BOXES = [(26,170,80,205),(87,170,154,205),(160,170,256,205),(263,170,366,205)]


@dataclass
class Hit:
    score: float
    box: tuple

    @property
    def center(self):
        x, y, w, h = self.box
        return (x + w // 2, y + h // 2)


class Vision:
    def __init__(self, asset_path: Path, food_kind="snack"):
        self.food_kind=food_kind if food_kind in dict(FOOD_OPTIONS) else "none"
        self.data = json.loads(asset_path.read_text(encoding='utf-8'))
        self.data.update(DETAIL_TEMPLATES)
        self.data.update(SEASON_TEMPLATES)
        self.data["solo_move"] = dict(RAID_TEMPLATES["r_move"])
        self.data["solo_wing"] = dict(RAID_TEMPLATES["r_wing"])
        self.data.update(HUD_TEMPLATES)
        self.data.update(SURVIVAL_TEMPLATES)
        self.data['s_dead'] = dict(self.data['s_dead'], roi=(195, 170, 605, 475))
        self.data['s_revive'] = dict(self.data['s_revive'], roi=(335, 680, 710, 955))
        self.data.update(PARTY_TEMPLATES)
        self.data.update(WIPE_TEMPLATES)
        self.data.update(WEEKEND_TEMPLATES)
        self.data.update(FOOD_TEMPLATES)
        self.data.update(SCENE_TEMPLATES)
        for name in ('abyss','abyss_collab','menu_field_boss','menu_raid'):
            self.data[name]=dict(self.data[name],roi=(350,180,760,870))
        # The food button sits beside the portrait, above the buff icon row.
        self.data['food']['roi'] = [65,45,250,180]
        for key in ALL_DUNGEONS.values():
            # All three card labels share this column, including the supplied newer list.
            self.data['list_'+key]['roi'] = [170,410,430,990]
        # Separate text searches so 어려움 cannot match inside 매우 어려움2.
        for title, box in zip(DIFFICULTIES, DIFFICULTY_BOXES):
            self.data['diff_'+title]['roi'] = list(box)
        for name in ('detail_harbor','detail_cave','detail_water'):
            self.data[name]=dict(self.data[name],roi=(5,95,400,210))
        self.templates = {}
        for name, item in self.data.items():
            png = cv2.imdecode(np.frombuffer(base64.b64decode(item['png']), np.uint8), cv2.IMREAD_GRAYSCALE)
            self.templates[name] = [cv2.resize(png, None, fx=s, fy=s) for s in item['scales']]
            if name in ('enter','together','solo','solo_move','solo_wing','encounter_label') or name.startswith(('diff_', 'detail_', 'season')):
                # Game UI scale is independent of the captured client dimensions.
                for scale in (.8,.85,.9,.95,1.05,1.1,1.125,1.15,1.2,1.25,1.3,1.4):
                    scaled=cv2.resize(png,None,fx=scale,fy=scale)
                    self.templates[name].extend([scaled,cv2.GaussianBlur(scaled,(3,3),.5)])
            if name.startswith('alt_'):
                for scale in (.85,.9,.95,1.05,1.1,1.15):
                    self.templates[name].append(cv2.resize(png,None,fx=scale,fy=scale))
            if name in ('s_dead','s_revive'):
                for scale in (.75,.8,.85,.9,1.1,1.15,1.2,1.25,1.3,1.35):
                    scaled=cv2.resize(png,None,fx=scale,fy=scale)
                    self.templates[name].extend([scaled,cv2.GaussianBlur(scaled,(3,3),.5)])
            if name.startswith('s_'):
                self.templates[name].append(cv2.GaussianBlur(png,(3,3),.5))
            if name.startswith('list_'):
                # A normalized smaller client has slightly softer glyph edges.
                self.templates[name].append(cv2.GaussianBlur(png,(3,3),.5))
                base=self.templates[name][0]
                for scale in (.7,.75,.8,.85,.9,1.1,1.15,1.2,1.25,1.3):
                    scaled=cv2.resize(base,None,fx=scale,fy=scale)
                    self.templates[name].extend([scaled,cv2.GaussianBlur(scaled,(3,3),.5)])
            if name in ('abyss','abyss_collab','menu_field_boss','menu_raid'):
                # Window sizing does not fix the game's independent UI scale.
                # Keep the existing variants first, then search larger/smaller
                # glyphs while still requiring the close button and a row anchor.
                base=self.templates[name][0]
                self.templates[name].extend(cv2.resize(base,None,fx=s,fy=s) for s in (.8,.85,.9,1.1,1.15,1.2,1.25,1.3))
        # Additional anti-aliased lettering from the Season 3 detail screen.
        self.templates['encounter_label'].extend(self.templates['season_encounter_label'])
        self.result_templates={name:[cv2.resize(self.templates[name][0],None,fx=s,fy=s) for s in (.8,.85,.9,.95,1.05,1.1,1.15,1.2,1.25,1.3)] for name in ('clear','touch','retry','exit','party_other')}
        self.stillness = Stillness()
        self.cache = {}
        self.scores = {}
        self.gray = None
        self.frame = None

    def hit(self, name):
        if name in self.cache:
            return self.cache[name]
        d = self.data[name]
        x1, y1, x2, y2 = d['roi']
        roi = self.gray[y1:y2, x1:x2]
        best = None
        for template in self.templates[name]:
            h, w = template.shape
            if h > roi.shape[0] or w > roi.shape[1]:
                continue
            scores = cv2.matchTemplate(roi, template, cv2.TM_CCOEFF_NORMED)
            _, score, _, pos = cv2.minMaxLoc(scores)
            if best is None or score > best.score:
                best = Hit(score, (x1 + pos[0], y1 + pos[1], w, h))
        self.scores[name]=round(best.score,4) if best else None
        result = best if best and best.score >= d['threshold'] else None
        if result is None and name in ('skip','clear','menu'):
            alternate='alt_'+name
            if self.data[alternate]['mode']=='white':
                ax,ay,bx,by=self.data[alternate]['roi']
                hsv=cv2.cvtColor(self.frame[ay:by,ax:bx],cv2.COLOR_BGR2HSV)
                search=((hsv[:,:,1]<100)&(hsv[:,:,2]>185)).astype(np.uint8)*255
                best_alt=None
                for template in self.templates[alternate]:
                    ah,aw=template.shape
                    if ah>search.shape[0] or aw>search.shape[1]:continue
                    _,score,_,pos=cv2.minMaxLoc(cv2.matchTemplate(search,template,cv2.TM_CCOEFF_NORMED))
                    if best_alt is None or score>best_alt.score:best_alt=Hit(score,(ax+pos[0],ay+pos[1],aw,ah))
                self.scores[alternate]=round(best_alt.score,4) if best_alt else None
                if best_alt and best_alt.score>=self.data[alternate]['threshold']:result=best_alt
            else:result=self.hit(alternate)
        self.cache[name] = result
        return result

    def selected_food(self):
        if self.food_kind=='none':return None
        if self.food_kind=='snack':return self.hit('food')
        hit=self.hit('f_egg')
        if hit is None:return None
        x,y,w,h=hit.box
        hsv=cv2.cvtColor(self.frame[y:y+h,x:x+w],cv2.COLOR_BGR2HSV)
        hue,saturation,value=cv2.split(hsv)
        yolk=(hue>=10)&(hue<=38)&(saturation>140)&(value>120)
        white=(saturation<65)&(value>170)
        return hit if float(np.mean(yolk))>.015 and float(np.mean(white))>.035 else None

    def result_hit(self,name):
        original=self.hit(name)
        if original:return original
        box={'clear':(100,100,700,370),'touch':(80,780,720,1000),'retry':(80,760,740,1000),'exit':(30,760,420,1000),'party_other':(430,760,780,1000)}[name]
        x,y,x2,y2=box;roi=self.gray[y:y2,x:x2];best=None
        for template in self.result_templates[name]:
            h,w=template.shape
            if h>roi.shape[0] or w>roi.shape[1]:continue
            _,score,_,pos=cv2.minMaxLoc(cv2.matchTemplate(roi,template,cv2.TM_CCOEFF_NORMED))
            if best is None or score>best.score:best=Hit(score,(x+pos[0],y+pos[1],w,h))
        self.scores['result_'+name]=round(best.score,4) if best else None
        return best if best and best.score>=self.data[name]['threshold'] else None

    def result_screen(self):
        if self.result_hit('clear') and self.result_hit('touch'):return Observation('clear')
        if (retry:=self.result_hit('retry')) and self.result_hit('exit'):
            return self.reward_observation(retry,recover=True)
        return None

    def reward_observation(self,retry,recover=False):
        points={'retry':retry.center}
        other=self.result_hit('party_other') if recover else self.hit('party_other')
        if other:points['other']=other.center
        return Observation('reward',points)

    def color_fraction(self, box, kind):
        x1, y1, x2, y2 = map(int, box)
        a = self.frame[max(0,y1):min(1000,y2), max(0,x1):min(800,x2)]
        if not a.size:
            return 0.
        hsv = cv2.cvtColor(a, cv2.COLOR_BGR2HSV)
        h, s, v = cv2.split(hsv)
        if kind == 'green':
            mask = (h >= 37) & (h <= 92) & (s > 90) & (v > 90)
        elif kind == 'orange':
            mask = ((h < 18) | (h > 170)) & (s > 160) & (v > 95)
        elif kind == 'purple':
            mask = (h > 120) & (h < 165) & (s > 105) & (v > 80)
        else:
            mask = (h > 75) & (h < 125) & (s > 100) & (v > 100)
        return float(np.mean(mask))

    def restart_entry(self, frame, notice, dungeon):
        enter = self.hit('enter')
        if enter is None or covers(notice, enter.center):
            return None
        names = [name for name, key in ALL_DUNGEONS.items() if self.hit('detail_'+key)]
        if names != [dungeon]:
            return None
        selected = self.visible_difficulty_outline(frame, notice)
        if not selected:
            return None
        return Observation('detail', {'enter': enter.center}, dungeon=dungeon,
                           difficulty=selected, restart_entry=True)

    @staticmethod
    def visible_difficulty_outline(frame, notice):
        # The colored bottom edge remains legible when the dialog covers the text.
        left, top, right, bottom = notice
        matches = []
        for name, (x1, y1, x2, y2) in zip(DIFFICULTIES, DIFFICULTY_BOXES):
            start = y2 - 9
            hsv = cv2.cvtColor(frame[start:y2+3, x1+4:x2-4], cv2.COLOR_BGR2HSV)
            h, s, v = cv2.split(hsv)
            if name == '입문':
                hue = (h >= 120) & (h <= 145)
            elif name == '어려움':
                hue = (h >= 15) & (h <= 35)
            else:
                hue = (h <= 12) | (h >= 173)
            edge = hue & (s > 160) & (v > 155)
            # The masking rectangle includes padding, so its last four pixels
            # belong to the exposed screen below the dialog.
            edge[max(0, top-start):max(0, bottom-start-4),
                 max(0, left-x1-4):max(0, right-x1-4)] = False
            spans = [np.diff(np.flatnonzero(np.diff(np.r_[False, row, False])))[::2] for row in edge]
            if any(np.any(lengths >= 13) for lengths in spans):
                matches.append(name)
        return matches[0] if len(matches) == 1 else ''

    def difficulty_selection(self, requested, scale=1.):
        candidates = []
        point = None
        for title, original in zip(DIFFICULTIES, DIFFICULTY_BOXES):
            box=tuple(round(n*scale) for n in original)
            name='diff_'+title
            self.data[name]['roi']=list(box)
            self.cache.pop(name,None)
            hit = self.hit(name)
            if title == requested and hit:
                point = hit.center
            x1,y1,x2,y2 = box
            hsv = cv2.cvtColor(self.frame[y1:y2,x1:x2], cv2.COLOR_BGR2HSV)
            h,s,v = cv2.split(hsv)
            if title == '입문': hue = (h >= 120) & (h <= 145)
            elif title == '어려움': hue = (h >= 15) & (h <= 35)
            else: hue = (h <= 12) | (h >= 173)
            # Selection outline and lettering are bright and saturated; grey tabs fail.
            fraction = float(np.mean(hue & (s > 140) & (v > 120)))
            if fraction > .12:
                candidates.append(title)
        # Ambiguous/transitional frames must never satisfy the entry condition.
        return (candidates[0] if len(candidates) == 1 else ''), point

    def list_target(self,dungeon):
        # Match only the white dungeon name. The difficulty label and card tint
        # underneath are deliberately excluded from both identity and selection.
        if self.hit('list_title'):
            return self.hit('list_'+ALL_DUNGEONS[dungeon])
        return None

    def menu_target(self):
        # Banner height is variable. Match the actual icon/label and corroborate its row.
        if self.hit('menu_close') is None:return None
        left=self.hit('menu_field_boss');right=self.hit('menu_raid')
        candidates=[]
        for name in ('abyss','abyss_collab'):
            hit=self.hit(name)
            if hit is None:continue
            x,y=hit.center
            left_ok=left is not None and 50<=x-left.center[0]<=95 and abs(y-left.center[1])<=13
            right_ok=right is not None and 115<=right.center[0]-x<=170 and abs(y-right.center[1])<=13
            if left_ok or right_ok:candidates.append(hit)
        return max(candidates,key=lambda h:h.score) if candidates else None

    @staticmethod
    @lru_cache(maxsize=1)
    def skill_badge_templates():
        patterns=[]
        for originals in zip(SKILL_BADGES, ALTERNATE_SKILL_BADGES):
            variants = []
            for encoded in originals:
                badge = cv2.imdecode(np.frombuffer(base64.b64decode(encoded), np.uint8), cv2.IMREAD_GRAYSCALE)
                variants.extend(cv2.resize(badge, None, fx=s, fy=s) for s in (.85, .9, 1., 1.1, 1.15))
            patterns.append(variants)
        return patterns

    @staticmethod
    def numbered_skill_row(gray):
        # Six ordered hotkeys establish the expanded combat HUD even while
        # cooldowns grey out the skills. A few circles in scenery do not.
        roi=gray[780:915,125:680]
        centers=[]
        for variants in Vision.skill_badge_templates():
            best=None
            for template in variants:
                _,score,_,point=cv2.minMaxLoc(cv2.matchTemplate(roi,template,cv2.TM_CCOEFF_NORMED))
                if best is None or score>best[0]:best=(score,point,template.shape)
            score,(x,y),(h,w)=best
            if score<.84:return False
            centers.append((x+w/2,y+h/2))
        gaps=np.diff([p[0] for p in centers])
        return bool(np.all((gaps>50)&(gaps<105)) and np.ptp([p[1] for p in centers])<12 and np.ptp(gaps)<18)

    @staticmethod
    def combat_hud(frame):
        # World objects alone must not latch the entire run into combat.
        gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
        if Vision.numbered_skill_row(gray):return True
        circles=cv2.HoughCircles(gray[820:940,160:640],cv2.HOUGH_GRADIENT,1.3,48,param1=100,param2=26,minRadius=23,maxRadius=44)
        if circles is None:return False
        hsv=cv2.cvtColor(frame[825:925,170:625],cv2.COLOR_BGR2HSV)
        yy,xx=np.indices(hsv.shape[:2]);colored=(hsv[:,:,1]>100)&(hsv[:,:,2]>120)&(((hsv[:,:,0]>70)&(hsv[:,:,0]<125))|((hsv[:,:,0]>10)&(hsv[:,:,0]<40)))
        matched=0
        for slot in (215,287,360,434,506,578):
            aligned=any(abs(float(x)+160-slot)<=17 and abs(float(y)+820-873)<=18 for x,y,r in circles[0])
            radius=np.sqrt((xx+170-slot)**2+(yy+825-873)**2);ring=(radius>28)&(radius<39)
            if aligned and np.mean(colored[ring])>.07:matched+=1
        return matched>=4

    def ultimate_target(self):
        if not self.combat_hud(self.frame):
            return None

        # Find the sixth hotkey badge and click the center of its skill icon.
        x0, y0 = 515, 816
        roi = self.gray[y0:879, x0:601]
        candidates = []
        for template in self.skill_badge_templates()[-1]:
            _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(roi, template, cv2.TM_CCOEFF_NORMED))
            height, width = template.shape
            candidates.append((score, x0+x+width//2, y0+y+height//2))
        score, x, y = max(candidates)
        if score >= .65:
            return x+23, y+22
        return None

    def observe(self, frame, dungeon, difficulty, after_clear=False, solo_travel=False):
        return self.with_survival(self.observe_scene(frame,dungeon,difficulty,after_clear,solo_travel))

    def with_survival(self, observed):
        if observed.screen in ('wipe','wipe_dialog'):return observed
        dead=self.hit('s_dead')
        if dead:
            button=self.hit('s_revive')
            points={}
            if button and button.center[0] > dead.center[0] and button.center[1] > dead.center[1]:
                x,y,w,h=button.box
                hsv=cv2.cvtColor(self.frame[y-3:y+h+4,x-4:x+w+4],cv2.COLOR_BGR2HSV)
                hue,saturation,value=cv2.split(hsv)
                if float(np.mean((hue>=5)&(hue<=30)&(saturation>110)&(value>100)))>.25:
                    points['revive']=button.center
            return Observation('dead',points)
        if observed.screen not in ('combat','field','raid_inside','unknown'):return observed
        if observed.screen=='unknown' and not self.hit('menu'):return observed
        # Only the player's fixed top-left HP row, never overhead enemy/party bars.
        hsv=cv2.cvtColor(self.frame[94:104,85:215],cv2.COLOR_BGR2HSV)
        hue,saturation,value=cv2.split(hsv)
        columns=np.mean((hue>=35)&(hue<=85)&(saturation>100)&(value>100),axis=0)>.3
        indices=np.flatnonzero(columns)
        low=bool(len(indices)>=2 and indices[0]<8 and indices[-1]<65)
        points={k:v for k,v in observed.points.items() if k!='potion'}
        if low and (label:=self.hit('s_f1')) and (potion:=self.hit('s_potion')):
            x,y,w,h=potion.box
            hsv=cv2.cvtColor(self.frame[y:y+h,x:x+w],cv2.COLOR_BGR2HSV)
            hue,saturation,value=cv2.split(hsv)
            ready=float(np.mean((hue<35)&(saturation>90)&(value>120)))>.20
            if ready and abs(potion.center[0]-label.center[0])<40 and 0<potion.center[1]-label.center[1]<60:
                points['potion']=potion.center
        # A nearly empty HP row can fail the ordinary live-HUD area threshold.
        # Menu + positive HP + F1 + ready potion still establish the action bar.
        return replace(observed,points=points,screen='combat' if observed.screen=='unknown' and 'potion' in points else observed.screen)

    def observe_scene(self, frame, dungeon, difficulty, after_clear=False, solo_travel=False):
        self.frame = cv2.resize(frame, (800, 1000))
        self.gray = cv2.cvtColor(self.frame, cv2.COLOR_BGR2GRAY)
        self.cache = {}
        self.scores = {}
        p = {}
        if (wiped:=observe_wipe(self)) is not None:return wiped
        if self.hit('weekend_abyss') and self.hit('weekend_clear'):
            button = self.hit('weekend_confirm')
            if button:
                x,y = button.center
                if self.color_fraction((x-85,y-14,x+85,y+14),'green') > .55:
                    p['confirm'] = button.center
            return Observation('abyss_weekend', p)
        if self.hit('mission') and (h := self.hit('confirm')):
            return Observation('mission', {'confirm': h.center})
        if self.hit('matching'):
            return Observation('matching')
        if self.hit('clear') and self.hit('touch'):
            return Observation('clear')
        if (h := self.hit('retry')) and self.hit('exit'):
            return self.reward_observation(h,recover=True)
        if after_clear:
            recovered=self.result_screen()
            if recovered is not None:return recovered
        if self.hit('list_title'):
            modern = bool(self.hit('season3_marker') or self.hit('season2_marker'))
            ready = modern and all(self.hit('list_'+key) for key in DUNGEONS.values())
            h=self.list_target(dungeon)
            # A partial Season 2 card below Season 3 must never be clicked.
            needs_scroll = modern and dungeon in DUNGEONS and not ready
            if needs_scroll:h=None
            return Observation('list', {'dungeon':h.center} if h else {}, dungeon=dungeon if h else '',
                               list_scroll_needed=needs_scroll)
        if self.hit('loading_name'):
            return Observation('loading')
        if (h := self.hit('skip')):
            return Observation('cutscene', {'skip': h.center})
        if (t := self.hit('together')) and ((e := self.hit('enter')) or self.hit('solo_move')):
            names = [title for title,key in ALL_DUNGEONS.items() if self.hit('detail_'+key)]
            detected = names[0] if len(names)==1 else ''
            p['together'] = t.center
            if e:
                p['enter'] = e.center
            else:
                p['move'] = self.hit('solo_move').center
            # Selection is the purple panel behind the text, not mere text presence.
            tx,ty,tw,th=t.box
            together = self.color_fraction((tx-10,ty-8,tx+tw+10,ty+th+8), 'purple') > .35
            solo = self.hit('solo')
            solo_selected = False
            if solo and solo.center[0] < t.center[0]:
                p['solo'] = solo.center
                sx,sy,sw,sh = solo.box
                # Check the bright green tab fill on both sides of the text.
                left = self.color_fraction((sx-15,sy,sx,sy+sh),'green')
                right = self.color_fraction((sx+sw,sy,sx+sw+15,sy+sh),'green')
                solo_selected = not together and left > .18 and right > .65
            scale = sw/self.templates['solo'][0].shape[1] if solo_selected else tw/self.templates['together'][0].shape[1]
            selected, target = self.difficulty_selection(difficulty,scale)
            if target is not None:p['difficulty'] = target
            toggle = None
            if (label := self.hit('encounter_label')):
                lx, ly, lw, lh = label.box
                tx, ty = lx+lw+32, ly+lh//2
                p['encounter'] = (tx, ty)
                # Distinguish green ON from grey OFF; unknown colors cause a wait.
                green = self.color_fraction((tx-19, ty-11, tx+20, ty+11),'green')
                region = self.frame[ty-10:ty+11, tx-18:tx+19]
                if green > .25:
                    toggle = True
                elif region.size:
                    hsv = cv2.cvtColor(region,cv2.COLOR_BGR2HSV)
                    white_right = float(np.mean(np.all(region[:,19:] > 210,axis=2)))
                    # Only a grey switch with its white thumb on the left is OFF.
                    white_left = float(np.mean(np.all(region[:,:18] > 210,axis=2)))
                    if white_left > .15 and white_left > white_right and float(np.median(hsv[:,:,1])) < 100:
                        toggle = False
            return Observation('detail',p,detected,together,selected,toggle,solo_selected=solo_selected)
        if solo_travel and (wing := self.hit('solo_wing')):
            return Observation('solo_travel', {'wing': wing.center})
        if (h := self.menu_target()):
            return Observation('menu', {'abyss': h.center})
        # Health bar and game menu together establish a live game HUD.
        hud = self.color_fraction((80,85,214,105),'green') > .10 or self.color_fraction((80,50,220,78),'green') > .10
        menu = self.hit('menu')
        if hud:
            if menu:
                p['menu'] = menu.center
            food = self.selected_food()
            if food:
                p['food'] = food.center
            combat=(self.combat_hud(self.frame) or self.hit('objective_harbor') is not None
                    or (dungeon=='해저에 버려진 신전' and menu is not None
                        and self.hit('quest_temple') is not None and self.hit('quest_revive') is not None))
            if not combat and not menu:
                self.stillness.reset()
                return Observation()
            still = self.stillness.update(self.frame)
            return Observation('combat' if combat else 'field',p,still=still,food=bool(food),motion_note=self.stillness.note)
        self.stillness.reset()
        recovered=self.result_screen()
        return recovered if recovered is not None else Observation()
