"""Recognize and repeat the selected very-hard Depths zone."""
import base64

import cv2
import numpy as np

from depth_templates import DEPTH_TEMPLATES
from engine import Controller, Observation, State
from vision import Vision


class DepthVision(Vision):
    def __init__(self, asset_path, food_kind='none'):
        super().__init__(asset_path, food_kind)
        for name, (roi, png) in DEPTH_TEMPLATES.items():
            image = cv2.imdecode(np.frombuffer(base64.b64decode(png), np.uint8), cv2.IMREAD_GRAYSCALE)
            self.data[name] = {'roi': roi, 'threshold': .83}
            self.templates[name] = [
                cv2.resize(image, None, fx=scale, fy=scale)
                for scale in (1., .85, .9, .95, 1.05, 1.1, 1.2)
            ]

    def footer_color(self, button):
        x, y = button.center
        sample = self.frame[y-12:y+12, x+45:x+75]
        hue, saturation, value = cv2.split(cv2.cvtColor(sample, cv2.COLOR_BGR2HSV))
        if np.mean((hue >= 155) & (saturation >= 135) & (value >= 160)) > .65:
            return 'red'
        if np.mean((hue >= 145) & (saturation >= 55) & (saturation < 135) & (value >= 65) & (value < 150)) > .65:
            return 'disabled'
        return 'unknown'

    def observe(self, frame, dungeon, difficulty, after_clear=False, solo_travel=False):
        self.frame = cv2.resize(frame, (800, 1000))
        self.gray = cv2.cvtColor(self.frame, cv2.COLOR_BGR2GRAY)
        self.cache = {}
        self.scores = {}

        if self.hit('weekend_clear') and self.hit('depth_quest'):
            button = self.hit('depth_confirm')
            if button and self.green_footer(button):
                return Observation('depth_quest', {'confirm': button.center})
            return Observation('depth_quest')
        if self.hit('depth_clear') and self.hit('depth_touch'):
            return Observation('clear')
        if self.hit('depth_loot'):
            button = self.hit('depth_retry')
            if button and self.green_footer(button):
                return Observation('reward', {'retry': button.center})
            return Observation('depth_reward')

        if self.hit('depth_header') and self.selected_difficulty('depth_hard'):
            button = self.hit('depth_enter') or self.hit('depth_enter_disabled')
            if button:
                color = self.footer_color(button)
                if color == 'red':
                    return Observation('depth_enter', {'enter': button.center})
                if color == 'disabled':
                    return Observation('depth_no_offering')
            return Observation('depth_detail')
        if self.hit('depth_card') and self.selected_difficulty('depth_card_hard'):
            button = self.hit('depth_zone')
            if button and self.footer_color(button) == 'red':
                return Observation('depth_zone', {'zone': button.center})
            return Observation('depth_detail')
        if button := self.hit('depth_skip') or self.hit('skip'):
            return Observation('cutscene', {'skip': button.center})
        return Observation()

    def selected_difficulty(self, name):
        hit = self.hit(name)
        if not hit:
            return False
        x, y, width, height = hit.box
        return self.color_fraction((x, y, x+width, y+height), 'orange') > .10

    def green_footer(self, button):
        x, y = button.center
        return self.color_fraction((x-70, y-13, x+70, y+13), 'green') > .55


class DepthController(Controller):
    def __init__(self):
        super().__init__()
        self.advance_cycle = False
        self.depth_skip_sent = False

    def step(self, observed, now):
        if self.state == State.BLOCKED:
            return None
        screen = observed.screen
        if screen == 'depth_no_offering':
            self.state = State.BLOCKED
            self.reason = '입장할 공물이 부족해 심층 반복을 정지했습니다.'
            return None
        if screen not in ('cutscene', 'unknown'):
            self.depth_skip_sent = False
        if screen == 'clear':
            self.state, self.reason = State.CLEAR, '심층 클리어 · 화면 터치 안내 확인'
            if self.clear_clicked:
                return None
            action = self.emit('clear', (400, 500), self.reason, now)
            if action:
                self.clear_clicked = True
                self.advance_cycle = True
            return action
        if screen == 'cutscene':
            self.state, self.reason = State.WAIT, '심층 · 장면 넘기기'
            if self.depth_skip_sent:
                return None
            action = self.emit('skip', observed.points.get('skip'), self.reason, now)
            self.depth_skip_sent = action is not None
            return action
        controls = {
            'depth_zone': (State.DETAIL, 'zone', '심층 매우 어려움 · 구역 진입'),
            'depth_enter': (State.ENTERING, 'enter', '심층 · 입장하기'),
            'depth_quest': (State.REWARD, 'confirm', '고난도 심층 공략 · 확인'),
            'reward': (State.REWARD, 'retry', '심층 보상 · 다시 하기'),
        }
        control = controls.get(screen)
        if control is None:
            self.reason = '심층 화면 확인 중'
            return None
        self.state, key, self.reason = control
        action = self.emit(key, observed.points.get(key), self.reason, now)
        if action and key == 'retry':
            self.advance_cycle = True
        if action and key == 'enter':
            self.clear_clicked = False
            if self.advance_cycle:
                self.repeats += 1
                self.advance_cycle = False
        return action
