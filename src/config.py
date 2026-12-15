# 볼 부상 시스템 설정값
# 핀 번호는 BCM 번호. 저장소 루트 README.md 의 배선 요약과 같음.
# 장치에서 직접 재서 정해야 하는 값에는 "측정 필요" 라고 적어 둠.

# ---- 핀 ----
FAN_PIN = 18           # 물리 12번 핀
BALL_TRIG = 23         # HY-SRF05, 관 위에서 아래를 봄
BALL_ECHO = 24
HAND_TRIG = 17         # HY-SRF05 #2, 위를 봄 (손 높이)
HAND_ECHO = 27

# ---- 팬 ----
FAN_PWM_HZ = 100       # fan_test.py 와 같은 주파수
FAN_MIN = 0.10         # 2026-11-24 측정 (7.4V 직결): fan_test.py 에서 팬이 도는 최소 세기
FAN_HOVER = 0.627      # 2026-12-14 autotune.py 결과 (시도 29, 평균 오차 4.01cm). PID 의 기본값으로 씀
# 공이 바닥에 얹혀 있을 때는 hover 로는 안 뜸 (0.65 부터 뜨기 시작). 목표가 바닥보다 높으면
# 공이 LAUNCH_HEIGHT 를 넘을 때까지 PID 대신 이 세기로 띄움
FAN_LAUNCH = 0.75
LAUNCH_HEIGHT = 4.5    # cm. 공이 바닥에 있을 때 계산값이 3cm 쯤 나옴

# ---- 관 · 센서 위치 (cm) ----
BALL_SENSOR_HEIGHT = 52.3   # 2026-12-14 보정: 계산한 공 높이가 실제보다 3cm 낮게 나와서 49.3 에서 3cm 올림
BALL_DIAMETER = 4.0         # 탁구공 지름
# 공 높이 = 관 바닥에서 공 아랫면까지. 0 이면 팬 위에 얹힌 상태.

# ---- 목표 높이 ----
# 손이 HY-SRF05 #2 위 HAND_NEAR~HAND_FAR 에 있으면 목표 높이를 TARGET_LOW~TARGET_HIGH 로 비례 대응
# 2026-12-14: 손 센서값 8cm 일 때 공 높이 0. 손이 1cm 오르면 목표도 1cm 오르도록 맞춤
HAND_NEAR = 8.0
HAND_FAR = 52.0
TARGET_LOW = 0.0
TARGET_HIGH = 44.0    # 공 윗면이 공 센서에서 4cm 떨어진 높이. 더 가까우면 센서가 공을 못 잼 (값이 52cm 근처로 튐)

# ---- 제어 ----
LOOP_HZ = 20           # 제어 주기 (초당 횟수)
# 2026-12-14 autotune.py 결과 (시도 29). 이전 손 튜닝값: KP 0.0039, KI 0.004, KD 0.0072, hover 0.72
KP = 0.00561           # 단위는 「팬 세기 / cm」
KI = 0.00082
KD = 0.00227
D_FILTER = 0.3         # 미분 저역통과 계수 (0~1, 작을수록 부드러움)
I_LIMIT = 0.3          # 적분항이 팬 세기에 더할 수 있는 최대 크기

# ---- 안전 ----
MAX_MISSES = 10        # 공 거리를 연속 이만큼 못 재면 팬을 끔
BALL_MAX_READING = 50.5   # 공 센서값이 이 값 이상이면 잘못 잰 값으로 버림
