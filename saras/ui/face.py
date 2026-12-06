"""
Pygame Kawaii animated face renderer.
"""

import time
import math
import pygame
from saras.config import (
    SKY_BLUE,
    FACE_BLUE,
    EYE_COLOR,
    EYE_SHINE,
    BLUSH_PINK,
    MOUTH_COLOR,
    MOUTH_INSIDE,
    EMOTIONS,
)


class SimpleKawaiiFace:
    def __init__(self, surface, w, h, state):
        self.surface = surface
        self.w = w
        self.h = h
        self.state = state

        self.cx = w // 2
        self.cy = int(h * 0.45)

        self.eye_spacing = int(w * 0.22)
        self.eye_y = int(h * 0.35)
        self.eye_radius = int(min(w, h) * 0.10)

        self.blink_time = time.time()
        self.blink_interval = 3.5
        self.blinking = False
        self.blink_start = 0.0
        self.blink_amount = 0.0

        self.breath_phase = 0.0
        self.bounce_phase = 0.0

    def update(self, dt):
        self.breath_phase += dt * 1.2
        self.bounce_phase += dt * 5.0

        now = time.time()
        if not self.blinking and (now - self.blink_time) > self.blink_interval:
            self.blinking = True
            self.blink_start = now

        if self.blinking:
            progress = (now - self.blink_start) / 0.12
            if progress >= 1.0:
                self.blinking = False
                self.blink_time = now
                self.blink_interval = 3.5 + (0.9 * (math.sin(now) * 0.5 + 0.5))
                self.blink_amount = 0.0
            else:
                if progress < 0.5:
                    self.blink_amount = progress * 2
                else:
                    self.blink_amount = max(0.0, (1.0 - progress) * 2)

    def draw(self):
        surf = self.surface
        w, h = self.w, self.h

        surf.fill(SKY_BLUE)

        with self.state.lock:
            emotion = self.state.emotion
            status = self.state.status_text
            is_speaking = self.state.speaking
            is_listening = self.state.listening

        breath = 1.0 + 0.015 * math.sin(self.breath_phase)
        bounce = 1.0
        if EMOTIONS[emotion] in ["Happy", "Excited"]:
            bounce = 1.0 + 0.01 * math.sin(self.bounce_phase * 2.0)

        face_w = int(w * 0.75 * breath * bounce)
        face_h = int(h * 0.60 * breath * bounce)
        face_rect = pygame.Rect(
            self.cx - face_w // 2,
            self.cy - face_h // 2,
            face_w,
            face_h,
        )
        pygame.draw.rect(surf, FACE_BLUE, face_rect, border_radius=30)

        left_eye_x = self.cx - self.eye_spacing
        right_eye_x = self.cx + self.eye_spacing
        eye_y = self.eye_y

        blink = max(0.0, min(1.0, self.blink_amount))
        eye_scale = 1.3 if is_listening else 1.0

        self._draw_simple_eye(left_eye_x, eye_y, int(self.eye_radius * eye_scale), blink)
        self._draw_simple_eye(right_eye_x, eye_y, int(self.eye_radius * eye_scale), blink)

        blush_radius = int(w * 0.045)
        blush_y = int(self.cy + h * 0.08)
        if EMOTIONS[emotion] == "Shy":
            blush_radius = int(blush_radius * 1.3)

        pygame.draw.circle(surf, BLUSH_PINK, (self.cx - int(w * 0.28), blush_y), blush_radius)
        pygame.draw.circle(surf, BLUSH_PINK, (self.cx + int(w * 0.28), blush_y), blush_radius)

        mouth_y = int(self.cy + h * 0.22)
        self._draw_mouth(mouth_y, emotion, is_speaking)

        font = pygame.font.SysFont(None, 28)
        status_text = font.render(status, True, (40, 40, 40))
        text_rect = status_text.get_rect(center=(self.cx, h - 40))
        surf.blit(status_text, text_rect)

    def _draw_simple_eye(self, x, y, radius, blink):
        surf = self.surface
        if blink > 0.8:
            line_w = int(radius * 1.8)
            pygame.draw.line(surf, EYE_COLOR, (x - line_w // 2, y), (x + line_w // 2, y), 4)
        else:
            eye_r = int(radius * (1.0 - blink * 0.5))
            pygame.draw.circle(surf, EYE_COLOR, (x, y), eye_r)

            shine_r = int(eye_r * 0.35)
            shine_x = x - int(eye_r * 0.3)
            shine_y = y - int(eye_r * 0.3)
            pygame.draw.circle(surf, EYE_SHINE, (shine_x, shine_y), shine_r)

    def _draw_mouth(self, mouth_y, emotion, is_speaking):
        surf = self.surface
        mouth_x = self.cx

        if is_speaking:
            mouth_w = int(self.w * 0.12)
            mouth_h = int(self.h * 0.10)
            pygame.draw.ellipse(
                surf, MOUTH_COLOR, (mouth_x - mouth_w // 2, mouth_y - mouth_h // 2, mouth_w, mouth_h)
            )
            pygame.draw.ellipse(
                surf, MOUTH_INSIDE, (mouth_x - mouth_w // 3, mouth_y, mouth_w // 1.5, mouth_h // 2)
            )
        else:
            if EMOTIONS[emotion] == "Happy":
                pygame.draw.arc(
                    surf, MOUTH_COLOR, (mouth_x - 60, mouth_y - 40, 120, 60),
                    math.radians(205), math.radians(335), 5
                )
            elif EMOTIONS[emotion] == "Sad":
                pygame.draw.arc(
                    surf, MOUTH_COLOR, (mouth_x - 60, mouth_y - 10, 120, 60),
                    math.radians(25), math.radians(155), 5
                )
            elif EMOTIONS[emotion] == "Surprised":
                pygame.draw.circle(surf, MOUTH_COLOR, (mouth_x, mouth_y), 15, 4)
            elif EMOTIONS[emotion] == "Excited":
                pygame.draw.arc(
                    surf, MOUTH_COLOR, (mouth_x - 70, mouth_y - 15, 140, 70),
                    math.radians(25), math.radians(155), 6
                )
            else:
                pygame.draw.line(surf, MOUTH_COLOR, (mouth_x - 40, mouth_y), (mouth_x + 40, mouth_y), 4)
