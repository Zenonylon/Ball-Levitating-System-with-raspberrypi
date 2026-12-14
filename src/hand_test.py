# 손 센서 (HY-SRF05 #2) 단독 확인 (팬은 켜지 않음)
# 실행: python3 hand_test.py   (Ctrl+C로 종료)
# 손바닥을 센서 위에서 천천히 올리고 내리며, 거리와 그에 따른 목표 공 높이를 봄.
# 손이 가장 낮을 때 · 높을 때 거리를 config.py 의 HAND_NEAR · HAND_FAR 에 적으면 됨.
from time import sleep

import config
from levitate import hand_to_target
from sonar import Sonar

hand = Sonar(config.HAND_TRIG, config.HAND_ECHO, max_cm=config.HAND_FAR * 1.5)

try:
    while True:
        cm = hand.measure()
        target = hand_to_target(cm)
        dist = "  못 읽음" if cm is None else f"{cm:6.1f}cm"
        tgt = "범위 밖 (목표 유지)" if target is None else f"{target:5.1f}cm"
        print(f"손 거리 {dist}   목표 공 높이 {tgt}")
        sleep(0.1)
except KeyboardInterrupt:
    pass
finally:
    hand.close()
    print("끝")
