import csv
import time
from datetime import datetime
from smartcard.System import readers
from smartcard.Exceptions import NoCardException
from smartcard.util import toHexString

r = readers()
print("Readers detected:", r)

if not r:
    print("No smart card readers detected.")
    exit()

reader = r[0]  # Use the first reader
connection = reader.createConnection()

def read_uid():
    try:
        connection.connect()  # Default shared mode
        GET_UID = [0xFF, 0xCA, 0x00, 0x00, 0x00]
        data, sw1, sw2 = connection.transmit(GET_UID)
        if sw1 == 0x90 and sw2 == 0x00:
            return toHexString(data)
    except NoCardException:
        return None
    except Exception as e:
        print("Error:", e)
        return None

print("Ready — place a tag on the reader.")
last_uid = None

while True:
    uid = read_uid()
    if uid and uid != last_uid:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] Tag detected: {uid}")
        with open("checkins.csv", mode="a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([timestamp, uid])
        last_uid = uid
    elif not uid:
        last_uid = None

    time.sleep(0.2)
