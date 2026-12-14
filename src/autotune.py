# PID 계수 자동 튜닝 (베이지안 최적화, Optuna TPE)
# 한 번의 시도: 팬을 꺼서 공을 바닥에 내린 뒤, 목표 높이를 STEPS 대로 바꾸며 PID 를 돌리고
# 공 높이와 목표의 평균 오차(cm)를 점수로 삼음. Optuna 가 점수가 낮아지는 쪽으로 다음 Kp/Ki/Kd/hover 를 고름.
#
# 설치 (한 번만):  pip3 install --break-system-packages optuna
# 실행 예:
#   python3 autotune.py                 30 번 시도 (약 25 분)
#   python3 autotune.py --trials 10     10 번 더 시도
# 시도 결과는 autotune.db (이어하기용) 와 autotune.csv 에 쌓임. 같은 명령을 다시 실행하면 이어서 함.
# Ctrl+C 로 멈추면 팬이 꺼지고, 그때까지 끝난 시도는 남음.
import argparse
import csv
import os
from time import monotonic, sleep

import optuna

import config
from fan import Fan
from levitate import ball_height
from pid import PID
from sonar import Sonar

STEPS = [(15, 12), (25, 10), (15, 10)]   # (목표 높이 cm, 유지 시간 s). 25cm 는 라이너 이음매(24.5cm)를 지나도록 고름
DROP_S = 4          # 시도 사이에 팬을 꺼 두는 시간. 공이 바닥에 내려앉아 매번 같은 상태에서 시작함
TOP_HEIGHT = 40     # 공이 이 높이 위에 TOP_S 초 머물면 너무 세게 분 것으로 보고 중단
TOP_S = 1.0
BOTTOM_HEIGHT = 2   # 공이 이 높이 아래에 BOTTOM_S 초 머물면 못 띄운 것으로 보고 중단
BOTTOM_S = 5.0
PENALTY = 30.0      # 중단된 시도의 점수 (cm). 끝까지 간 시도보다 늘 나쁘게 잡음

DB_FILE = 'autotune.db'
CSV_FILE = 'autotune.csv'


def run_trial(fan, ball, kp, ki, kd, hover):
    """한 번 시도하고 (점수 cm, 결과) 를 돌려줌. 결과는 'ok', 'top', 'bottom', 'sensor'."""
    fan.off()
    sleep(DROP_S)

    pid = PID(kp, ki, kd, out_min=config.FAN_MIN - hover, out_max=1.0 - hover,
              i_limit=config.I_LIMIT, d_filter=config.D_FILTER)
    period = 1.0 / config.LOOP_HZ
    total_s = sum(s for _, s in STEPS)
    err_sum = 0.0
    n = 0
    misses = 0
    top_s = bottom_s = 0.0
    t0 = next_tick = monotonic()

    while True:
        now = monotonic() - t0
        if now >= total_s:
            break
        elapsed = 0.0
        for target, seconds in STEPS:
            elapsed += seconds
            if now < elapsed:
                break

        dist = ball.measure()
        if dist is not None and dist >= config.BALL_MAX_READING:
            dist = None
        if dist is None:
            misses += 1
            if misses >= config.MAX_MISSES:
                fan.off()
                return PENALTY, 'sensor'   # 공이 센서에 붙으면 이렇게 됨
        else:
            misses = 0
            height = ball_height(dist)
            fan.set(hover + pid.update(target, height, period))
            err_sum += abs(target - height)
            n += 1

            top_s = top_s + period if height > TOP_HEIGHT else 0.0
            bottom_s = bottom_s + period if height < BOTTOM_HEIGHT else 0.0
            if top_s >= TOP_S:
                fan.off()
                return PENALTY, 'top'
            if bottom_s >= BOTTOM_S:
                fan.off()
                return PENALTY, 'bottom'

        next_tick += period
        delay = next_tick - monotonic()
        if delay > 0:
            sleep(delay)
        else:
            next_tick = monotonic()

    fan.off()
    return err_sum / n, 'ok'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--trials', type=int, default=30, help='이번에 할 시도 횟수')
    args = ap.parse_args()

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    study = optuna.create_study(study_name='pid', storage=f'sqlite:///{DB_FILE}',
                                load_if_exists=True, direction='minimize')
    if not study.trials:
        # 첫 시도는 지금 config.py 값. 이 점수보다 좋아지는지 보면 됨
        study.enqueue_trial({'kp': config.KP, 'ki': config.KI, 'kd': config.KD, 'hover': config.FAN_HOVER})

    new_csv = not os.path.exists(CSV_FILE)
    csv_file = open(CSV_FILE, 'a', newline='')
    log = csv.writer(csv_file)
    if new_csv:
        log.writerow(['trial', 'kp', 'ki', 'kd', 'hover', 'score_cm', 'result'])

    fan = Fan()
    ball = Sonar(config.BALL_TRIG, config.BALL_ECHO, max_cm=config.BALL_SENSOR_HEIGHT + 10)

    def objective(trial):
        kp = trial.suggest_float('kp', 0.001, 0.02, log=True)
        ki = trial.suggest_float('ki', 0.0005, 0.02, log=True)
        kd = trial.suggest_float('kd', 0.001, 0.03, log=True)
        hover = trial.suggest_float('hover', 0.62, 0.82)
        score, result = run_trial(fan, ball, kp, ki, kd, hover)
        log.writerow([trial.number, f"{kp:.5f}", f"{ki:.5f}", f"{kd:.5f}", f"{hover:.3f}",
                      f"{score:.2f}", result])
        csv_file.flush()
        best = min(score, study.best_value) if study.best_trials else score
        print(f"시도 {trial.number:3d}  Kp={kp:.5f} Ki={ki:.5f} Kd={kd:.5f} hover={hover:.3f}"
              f"  -> 평균 오차 {score:5.2f}cm ({result})  지금까지 최고 {best:.2f}cm")
        return score

    print(f"{args.trials} 번 시도함. 한 번에 약 {DROP_S + sum(s for _, s in STEPS)} 초. Ctrl+C 로 멈춤")
    try:
        study.optimize(objective, n_trials=args.trials)
    except KeyboardInterrupt:
        pass
    finally:
        fan.close()
        ball.close()
        csv_file.close()

    if study.best_trials:
        b = study.best_params
        print(f"\n최고 점수 {study.best_value:.2f}cm (시도 {study.best_trial.number})")
        print(f"python3 levitate.py --target 15 --kp {b['kp']:.5f} --ki {b['ki']:.5f} "
              f"--kd {b['kd']:.5f} --hover {b['hover']:.3f}")


if __name__ == '__main__':
    main()
