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
    for a in range(current_angle, target_angle, step):  # excludes target
        ser.write(f"M{a}\n".encode())
        time.sleep(MOTOR_STEP_DELAY)
    
    # Always send the final target explicitly
    ser.write(f"M{target_angle}\n".encode())
    time.sleep(MOTOR_STEP_DELAY)
    
    current_angle = target_angle
    print(f"\nReached {current_angle}°")
    return current_angle

def count_reader_thread():
    s = 0
    t = 0
    while True:
        try:
            line = ser.readline().decode(errors='replace').strip()
        except serial.SerialException:
            break
        if not line or not line.startswith('C'):
            continue
        try:
            sample = int(line[1:])
        except ValueError:
            continue

        print(f"\nCPS: {sample}")
        s += sample
        t += 1
        if t >= 60:
            t = 0
            print('-----------------------------------------------------')
            print(f'CPM: {s}')
            s = 0

reader = threading.Thread(target=count_reader_thread, daemon=True)
reader.start()

print("Motor manual control. Enter an angle (0-180) or 'q' to quit.")
print(f"Step delay: {MOTOR_STEP_DELAY}s/° — change MOTOR_STEP_DELAY in script to adjust speed.")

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