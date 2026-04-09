import serial
import signal
import sys
import time
import threading

PORT = 'COM7'
BAUD = 115200
MOTOR_STEP_DELAY = 0.1

ser = serial.Serial(PORT, BAUD, timeout=1)
if not ser.is_open:
    print("Failed to open serial port.")
    sys.exit(1)

current_angle = 0

def cleanup(sig=None, frame=None):
    print("\nClosing serial port...")
    ser.close()
    sys.exit(0)

signal.signal(signal.SIGINT, cleanup)


def move_motor_slow(target_angle: int) -> int:
    global current_angle
    target_angle = max(0, min(180, target_angle))

    if current_angle == target_angle:
        ser.write(f"M{target_angle}\n".encode())
        return current_angle

    step = 1 if target_angle > current_angle else -1
    for a in range(current_angle, target_angle, step):
        ser.write(f"M{a}\n".encode())
        time.sleep(MOTOR_STEP_DELAY)

    ser.write(f"M{target_angle}\n".encode())
    time.sleep(MOTOR_STEP_DELAY)

    current_angle = target_angle
    print(f"\nReached {current_angle}°")
    return current_angle


lock = threading.Lock()
cpm_a = 0
cpm_b = 0
cpm_x = 0
second_count = 0


def count_reader_thread():
    global cpm_a, cpm_b, cpm_x, second_count

    while True:
        try:
            line = ser.readline().decode(errors='replace').strip()
        except serial.SerialException:
            break

        if not line or not line.startswith('D\t'):
            continue

        # Parse "D\t5\t3\t1"
        parts = line.split('\t')
        if len(parts) != 4:
            continue

        try:
            a = int(parts[1])
            b = int(parts[2])
            x = int(parts[3])
        except ValueError:
            continue

        with lock:
            cpm_a += a
            cpm_b += b
            cpm_x += x
            second_count += 1

            print(f"  A: {a}  |  B: {b}  |  Coinc: {x}")

            if second_count >= 60:
                print("\n-----------------------------------------------------")
                print(f"  Channel A CPM  : {cpm_a}")
                print(f"  Channel B CPM  : {cpm_b}")
                print(f"  Coincidence CPM: {cpm_x}")
                print("-----------------------------------------------------")
                cpm_a = 0
                cpm_b = 0
                cpm_x = 0
                second_count = 0


reader = threading.Thread(target=count_reader_thread, daemon=True)
reader.start()

print("Motor manual control. Enter an angle (0-180) or 'q' to quit.")
print(f"Step delay: {MOTOR_STEP_DELAY}s/°")
print("Coincidence detection running on Arduino (hardware-timed)")

while True:
    try:
        raw = input(f"\nCurrent: {current_angle}° → Target: ").strip().lower()
    except EOFError:
        cleanup()

    if raw == 'q':
        cleanup()

    try:
        target = int(raw)
    except ValueError:
        print("Enter an integer 0-180 or 'q' to quit.")
        continue  

    if not 0 <= target <= 180:
        print("Angle must be between 0 and 180.")
        continue

    travel = abs(target - current_angle)
    eta = travel * MOTOR_STEP_DELAY
    print(f"Moving {travel}° — ETA {eta:.1f}s")
    move_motor_slow(target)