import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading, queue, json, os, requests
from datetime import datetime, time
import schedule, time as time_module

WEBHOOK_URL = "https://script.google.com/macros/s/AKfycbw8gfHymmdt61tipoobxmLvNUQ1t2mABxsEzbbLWqMTQEt9f_2ZMjFss4UW9Ak7yyHlRA/exec"

# --- People Database (JSON) ---
PEOPLE_DB_FILE = "people_db.json"
if not os.path.exists(PEOPLE_DB_FILE):
    sample_db = {"12345678": "Leo", "87654321": "Alice", "ABCD1234": "John Doe"}
    with open(PEOPLE_DB_FILE, "w", encoding="utf-8") as f:
        json.dump(sample_db, f, indent=4)

with open(PEOPLE_DB_FILE, "r", encoding="utf-8") as f:
    PEOPLE_DB = json.load(f)

# --- Log file setup ---
LOG_FILE = "nfc_log.txt"
if not os.path.exists(LOG_FILE):
    open(LOG_FILE, "w", encoding="utf-8").close()

# --- Offline check-ins ---
OFFLINE_FILE = "offline_checkins.json"
if not os.path.exists(OFFLINE_FILE):
    with open(OFFLINE_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)

# --- Thread-safe log queue ---
log_queue = queue.Queue()
scan_locked = False  # Lock scanning before sync

# --- Queue log message ---
def queue_log(tagid, message):
    person_name = PEOPLE_DB.get(tagid, None)
    display_name = person_name if person_name else ("****" + tagid[-4:] if len(tagid) >= 4 else tagid)
    log_entry = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {display_name} - {message}"
    log_queue.put(log_entry)

# --- Process queued logs ---
def process_logs():
    while not log_queue.empty():
        log_entry = log_queue.get()
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(log_entry + "\n")
        except Exception as e:
            print(f"Log file write error: {e}")

        if log_text:
            log_text.config(state='normal')
            log_text.insert(tk.END, log_entry + "\n")
            log_text.see(tk.END)
            log_text.config(state='disabled')

    root.after(200, process_logs)

# --- Send NFC data ---
def send_nfc_data(tagid):
    if scan_locked:
        messagebox.showwarning("Sync in Progress", "Please wait, syncing in progress!")
        return

    popup = tk.Toplevel(root)
    popup.title("Processing...")
    popup.geometry("400x120")
    root.update_idletasks()
    x = root.winfo_x() + (root.winfo_width() // 2) - 200
    y = root.winfo_y() + (root.winfo_height() // 2) - 60
    popup.geometry(f"400x120+{x}+{y}")

    person_name = PEOPLE_DB.get(tagid, "Unknown")
    label = tk.Label(popup, text=f"Checking {tagid[-4:]}", font=("Arial", 16))
    label.pack(pady=30)

    popup.transient(root)
    popup.grab_set()
    root.update()

    current_time = datetime.now().strftime("%m/%d/%Y %H:%M:%S")
    data = {"tag_id": tagid, "timestamp": current_time}

    try:
        response = requests.post(WEBHOOK_URL, json=data, timeout=10)
        if response.status_code == 200:
            queue_log(tagid, "✅ Sent successfully | Status: 200")
            root.after(0, lambda: label.config(text=f"✅ {person_name} checked in!" if person_name != "Unknown" else "✅ Sent!", fg="green"))
        else:
            queue_log(tagid, f"❌ Error | Status: {response.status_code}")
            save_offline(tagid, current_time)
            root.after(0, lambda: label.config(text="Offline Check-in Saved", fg="orange"))
    except requests.exceptions.RequestException:
        queue_log(tagid, f"🌐 Network Error -> Saved Offline")
        save_offline(tagid, current_time)
        root.after(0, lambda: label.config(text="Offline Check-in Saved", fg="orange"))

    root.after(1500, popup.destroy)

# --- Save Offline Check-in ---
def save_offline(tagid, timestamp):
    try:
        with open(OFFLINE_FILE, "r+", encoding="utf-8") as f:
            data = json.load(f)
            data.append({"tag_id": tagid, "timestamp": timestamp})
            f.seek(0)
            json.dump(data, f, indent=4)
    except Exception as e:
        print(f"Error writing offline check-in: {e}")

# --- Sync Offline Data ---
def sync_offline_data():
    global scan_locked
    scan_locked = True
    nfc_entry.config(state='disabled')
    root.update()

    popup = tk.Toplevel(root)
    popup.title("Syncing...")
    popup.geometry("400x120")
    tk.Label(popup, text="Syncing offline data, please wait...", font=("Arial", 14)).pack(pady=30)
    root.update()

    try:
        with open(OFFLINE_FILE, "r+", encoding="utf-8") as f:
            offline_data = json.load(f)

            if not offline_data:
                popup.destroy()
                scan_locked = False
                nfc_entry.config(state='normal')
                nfc_entry.focus()
                return

            for record in offline_data:
                try:
                    response = requests.post(WEBHOOK_URL, json=record, timeout=10)
                    if response.status_code == 200:
                        queue_log(record["tag_id"], "✅ Synced successfully")
                    else:
                        queue_log(record["tag_id"], f"❌ Failed Sync | Status: {response.status_code}")
                except:
                    queue_log(record["tag_id"], "🌐 Failed to Sync (Network Error)")

            f.seek(0)
            json.dump([], f, indent=4)
            f.truncate()

    finally:
        popup.destroy()
        scan_locked = False
        nfc_entry.config(state='normal')
        nfc_entry.focus()

# --- Scheduled Sync (with cooldown) ---
def schedule_sync():
    current_time = datetime.now().time()
    if current_time >= time(8,30) and current_time <= time(8,32):  # cooldown period
        scan_locked = True
        nfc_entry.config(state='disabled')
    sync_offline_data()

def run_schedule():
    schedule.every().day.at("08:32").do(schedule_sync)
    schedule.every().day.at("09:32").do(schedule_sync)
    schedule.every().day.at("10:32").do(schedule_sync)
    schedule.every().day.at("13:02").do(schedule_sync)
    schedule.every().day.at("19:02").do(schedule_sync)

    while True:
        schedule.run_pending()
        time_module.sleep(1)

# --- Event: Enter pressed ---
def on_enter(event=None):
    tagid = nfc_entry.get().strip()
    if tagid:
        threading.Thread(target=send_nfc_data, args=(tagid,), daemon=True).start()
        nfc_entry.delete(0, tk.END)

# --- Show Log Window ---
log_window = None
log_text = None
def show_logs():
    global log_window, log_text
    if log_window and log_window.winfo_exists():
        log_window.lift()
        return
    log_window = tk.Toplevel(root)
    log_window.title("Logs")
    log_window.geometry("600x400")
    log_text = scrolledtext.ScrolledText(log_window, state='disabled', font=("Consolas", 12))
    log_text.pack(fill=tk.BOTH, expand=True)

    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            log_text.config(state='normal')
            log_text.delete("1.0", tk.END)
            log_text.insert(tk.END, f.read())
            log_text.config(state='disabled')
    except Exception as e:
        print(f"Error reading log file: {e}")

# --- GUI Setup ---
root = tk.Tk()
root.title("NFC Logger")
root.attributes('-fullscreen', True)
root.bind("<Escape>", lambda e: root.attributes("-fullscreen", False))

tk.Label(root, text="Scan NFC Tag ID:", font=("Arial", 32)).pack(pady=30)
nfc_entry = tk.Entry(root, font=("Arial", 48))
nfc_entry.pack(padx=50, pady=50, fill=tk.BOTH, expand=True)
nfc_entry.bind("<Return>", on_enter)
nfc_entry.focus()

tk.Button(root, text="Show Logs", font=("Arial", 16), command=show_logs).pack(pady=10)
tk.Button(root, text="Manual Sync", font=("Arial", 16), command=lambda: threading.Thread(target=sync_offline_data, daemon=True).start()).pack(pady=10)

threading.Thread(target=run_schedule, daemon=True).start()
process_logs()
root.mainloop()
