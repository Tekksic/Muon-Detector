import serial
import signal
import sys
import csv
import time
from datetime import datetime

PORT = 'COM7'
BAUD = 115200
START_ANGLE = 0
END_ANGLE = 90
ANGLE_STEP = 10
RUNS_PER_ANGLE = 3
SETTLE_TIME = 2
MOTOR_STEP_DELAY = 0.1   # seconds between each 1 step - increase if motor stalls

ser = serial.Serial(PORT, BAUD, timeout=1)
if not ser.is_open:
    print("Failed to open serial port.")
    sys.exit(1)

def cleanup(sig=None, frame=None):
    print("\nClosing serial port...")
    ser.close()
    sys.exit(0)

signal.signal(signal.SIGINT, cleanup)

def send_motor(angle: int):
    angle = max(0, min(180, angle))
    ser.write(f"M{angle}\n".encode())

def move_motor_slow(target_angle: int, current_angle: int) -> int:
    """Step motor 1 degree at a time from current_angle to target_angle."""
    target_angle = max(0, min(180, target_angle))
    step = 1 if target_angle > current_angle else -1
    for a in range(current_angle, target_angle + step, step):
        ser.write(f"M{a}\n".encode())
        time.sleep(MOTOR_STEP_DELAY)
    return target_angle

def flush_serial():
    """Discard any buffered lines before starting a clean count window."""
    ser.reset_input_buffer()

def read_counts_per_minute() -> int:
    """Block until 60 count lines have been received and return their sum."""
    total = 0
    received = 0
    while received < 5:
        line = ser.readline().decode(errors='replace').strip()
        if not line or not line.startswith('C'):
            continue
        try:
            total += int(line[1:])
            received += 1
            print(f"  [{received:02d}/60] CPS: {int(line[1:]):>6}  running total: {total}", end='\r')
        except ValueError:
            continue
    print()
    return total

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
csv_filename = f"detector_scan_{timestamp}.csv"

with open(csv_filename, 'w', newline='') as csvfile:
    writer = csv.writer(csvfile)
    writer.writerow(['angle_deg', 'run', 'counts_per_minute'])

    current_angle = START_ANGLE
    send_motor(current_angle)
    time.sleep(SETTLE_TIME)
    flush_serial()

    for angle in range(START_ANGLE, END_ANGLE + 1, ANGLE_STEP):
        print(f"\n=== Moving to {angle} ==")
        current_angle = move_motor_slow(angle, current_angle)
        time.sleep(SETTLE_TIME)
        flush_serial()

        for run in range(1, RUNS_PER_ANGLE + 1):
            print(f"  Angle {angle} - run {run}/{RUNS_PER_ANGLE}")
            cpm = read_counts_per_minute()
            print(f"  Counts per minute: {cpm}")
            writer.writerow([angle, run, cpm])
            csvfile.flush()

print(f"\nScan complete. Data saved to {csv_filename}")
ser.close()