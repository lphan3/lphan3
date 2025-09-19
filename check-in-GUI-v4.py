import tkinter as tk
from tkinter import scrolledtext
from datetime import datetime
import threading
import requests
import queue
import os
import json

WEBHOOK_URL = "https://script.google.com/macros/s/AKfycbxMGsLS_06d_oLGuxy4PeI8fuZ6rknUr4qXvM-Je8Dsz9sTH8lZdbQLDVqRC0M_BX3fhw/exec"

# --- People Database (JSON) ---
PEOPLE_DB_FILE = "people_db.json"
if not os.path.exists(PEOPLE_DB_FILE):
    sample_db = {
        "12345678": "Leo",
        "87654321": "Alice",
        "ABCD1234": "John Doe"
    }
    with open(PEOPLE_DB_FILE, "w", encoding="utf-8") as f:
        json.dump(sample_db, f, indent=4)

with open(PEOPLE_DB_FILE, "r", encoding="utf-8") as f:
    PEOPLE_DB = json.load(f)

# --- Log file setup ---
LOG_FILE = "nfc_log.txt"
if not os.path.exists(LOG_FILE):
    open(LOG_FILE, "w", encoding="utf-8").close()

# --- Offline check-in storage ---
OFFLINE_FILE = "offline_checkins.json"
if not os.path.exists(OFFLINE_FILE):
    with open(OFFLINE_FILE, "w", encoding="utf-8") as f:
        json.dump([], f, indent=4)

# --- Helper: Save offline check-in ---
def save_offline_checkin(tagid, timestamp):
    try:
        with open(OFFLINE_FILE, "r", encoding="utf-8") as f:
            offline_data = json.load(f)
    except json.JSONDecodeError:
        offline_data = []

    offline_data.append({"tag_id": tagid, "timestamp": timestamp})

    with open(OFFLINE_FILE, "w", encoding="utf-8") as f:
        json.dump(offline_data, f, indent=4)

# --- Thread-safe log queue ---
log_queue = queue.Queue()

def queue_log(tagid, message):
    person_name = PEOPLE_DB.get(tagid, None)
    display_name = person_name if person_name else ("****" + tagid[-4:] if len(tagid) >= 4 else tagid)
    log_entry = f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {display_name} - {message}"
    log_queue.put(log_entry)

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
    popup = tk.Toplevel(root)
    popup.title("Processing...")
    popup.geometry("400x120")

    # Center popup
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
            root.after(0, lambda: label.config(
                text=f"✅ {person_name} checked in!" if person_name != "Unknown" else "✅ Sent!",
                fg="green"
            ))
        else:
            queue_log(tagid, f"❌ Error | Status: {response.status_code} | Response: {response.text.strip()}")
            root.after(0, lambda: label.config(text=f"Error {response.status_code}", fg="red"))
    except requests.exceptions.RequestException as e:
        # Save offline check-in
        save_offline_checkin(tagid, current_time)
        queue_log(tagid, f"🌐 Offline mode: recorded locally")
        root.after(0, lambda: label.config(
            text=f"📴 {person_name} checked in (offline)" if person_name != "Unknown" else "📴 Offline check-in recorded",
            fg="orange"
        ))

    root.after(1500, popup.destroy)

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

tk.Button(root, text="Show Logs", font=("Arial", 16), command=show_logs).pack(pady=20)

process_logs()
root.mainloop()
