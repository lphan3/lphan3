from smartcard.System import readers
from smartcard.util import toHexString
from smartcard.Exceptions import NoCardException, CardConnectionException
import time
from datetime import datetime

# List all connected readers
r = readers()
if not r:
    print("No smart card readers detected.")
    exit()

reader = r[0]
connection = reader.createConnection()
print("Connected to:", reader)

# Helper function to transmit APDU commands
def transmit(apdu):
    try:
        data, sw1, sw2 = connection.transmit(apdu)
        if sw1 == 0x90 and sw2 == 0x00:
            return data
    except CardConnectionException:
        return None
    return None

# Read UID
def read_uid():
    try:
        connection.connect()
        GET_UID = [0xFF, 0xCA, 0x00, 0x00, 0x00]
        data = transmit(GET_UID)
        if data:
            return toHexString(data)
    except NoCardException:
        return None
    except Exception as e:
        print("Error reading UID:", e)
        return None

# Read blocks from start to end
def read_blocks(start=4, end=15):
    print("Reading memory blocks:")
    all_bytes = []
    for block in range(start, end + 1):
        READ_BLOCK = [0xFF, 0xB0, 0x00, block, 0x10]  # 16 bytes per block
        data = transmit(READ_BLOCK)
        if data:
            all_bytes.extend(data)
            text = ''.join(chr(b) if 32 <= b <= 126 else '.' for b in data)
            print(f"Block {block:02}: {toHexString(data)} | Text: {text}")
        else:
            print(f"Block {block:02}: Cannot read or authentication required")
    return all_bytes

# Parse NDEF text from raw bytes (TLV)
def parse_ndef(bytes_list):
    if not bytes_list:
        return
    i = 0
    while i < len(bytes_list):
        if bytes_list[i] == 0x03:  # NDEF TLV start
            length = bytes_list[i + 1]
            payload = bytes_list[i + 2:i + 2 + length]
            # Skip NDEF header (usually 3–5 bytes)
            # 0xD1 = NDEF record header, 0x01 = type length, 0x?? = payload length
            if payload[0] == 0xD1 and payload[1] > 0:
                type_length = payload[1]
                text_bytes = payload[3 + type_length:]  # Skip NDEF header and type
                text = ''.join(chr(b) for b in text_bytes if 32 <= b <= 126)
                print("NDEF Text:", text)
            i += 2 + length
        else:
            i += 1

print("Ready — place a tag on the reader.")
last_uid = None

while True:
    uid = read_uid()
    if uid and uid != last_uid:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n[{timestamp}] UID: {uid}")
        last_uid = uid

        # Read memory blocks
        raw_bytes = read_blocks(start=4, end=15)
        # Parse and print NDEF text
        parse_ndef(raw_bytes)
    elif not uid:
        last_uid = None

    time.sleep(0.5)
