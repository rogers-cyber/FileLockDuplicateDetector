import os
import hashlib
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import tkinter.ttk as ttk
import ttkbootstrap as tb
import time
import concurrent.futures
import subprocess
import sys
import shutil

# ---------------- INFO ----------------
APP_NAME = "File Lock & Duplicate Detector"
APP_VERSION = "2.0"
APP_AUTHOR = "Mate Technologies"
APP_WEBSITE = "https://matetools.gumroad.com"

class FileScannerApp:
    def __init__(self, master):
        self.master = master
        self.master.title(f"{APP_NAME} {APP_VERSION}")
        self.master.geometry("1000x650")
        self.style = tb.Style(theme="superhero")

        # ================= VARIABLES =================
        self.folder_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Idle")
        self.progress_val = tk.DoubleVar(value=0)
        self.filter_var = tk.StringVar(value="all")
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.hash_map = {}  # SHA1 -> first occurrence

        # ================= UI =================
        self.create_ui()

    def create_ui(self):

        # App Title
        tb.Label(
            self.master,
            text=f"{APP_NAME}",
            font=("Segoe UI", 18, "bold")
        ).pack(pady=(10, 2))

        # App Subtitle
        tb.Label(
            self.master,
            text="Scan folders, detect locked files, and highlight duplicates",
            font=("Segoe UI", 10, "italic"),
            foreground="#9ca3af"
        ).pack(pady=(0, 10))

        # Top Buttons
        top_frame = tb.Frame(self.master, padding=10)
        top_frame.pack(fill="x")
        tb.Button(top_frame, text="Select Folder", bootstyle="primary", command=self.select_folder).pack(side="left", padx=5)
        tb.Button(top_frame, text="Highlight Duplicates", bootstyle="warning", command=self.highlight_duplicates).pack(side="left", padx=5)
        tb.Button(top_frame, text="Pause Scan", bootstyle="secondary", command=self.pause_scan).pack(side="left", padx=5)
        tb.Button(top_frame, text="Resume Scan", bootstyle="success", command=self.resume_scan).pack(side="left", padx=5)
        tb.Button(top_frame, text="Stop Scan", bootstyle="danger", command=self.stop_scan).pack(side="left", padx=5)
        tb.Button(top_frame, text="About", bootstyle="info", command=self.show_about).pack(side="right", padx=5)
        tb.Label(top_frame, textvariable=self.status_var, bootstyle="info").pack(side="right", padx=5)


        # Filter Buttons
        filter_frame = tb.Frame(self.master, padding=5)
        filter_frame.pack(fill="x")
        tb.Button(filter_frame, text="All", bootstyle="secondary", command=lambda: self.filter_files("all")).pack(side="left", padx=5)
        tb.Button(filter_frame, text="Safe", bootstyle="success", command=lambda: self.filter_files("safe")).pack(side="left", padx=5)
        tb.Button(filter_frame, text="Locked", bootstyle="danger", command=lambda: self.filter_files("locked")).pack(side="left", padx=5)
        tb.Button(filter_frame, text="Unknown", bootstyle="warning", command=lambda: self.filter_files("unknown")).pack(side="left", padx=5)

        # Treeview
        table_frame = tb.Frame(self.master)
        table_frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.tree = ttk.Treeview(table_frame, columns=("status", "size", "hash"), show="headings")
        self.tree.heading("status", text="Status")
        self.tree.heading("size", text="Size (MB)")
        self.tree.heading("hash", text="SHA1 Hash")
        self.tree.column("status", width=180, anchor="center")
        self.tree.column("size", width=100, anchor="center")
        self.tree.column("hash", width=250, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<Double-1>", self.copy_path)
        self.tree.bind("<Button-3>", self.show_context_menu)

        # Scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        # Progress Bar
        self.progress_bar = tb.Progressbar(self.master, variable=self.progress_val, maximum=100)
        self.progress_bar.pack(fill="x", padx=10, pady=5)

        # Context Menu
        self.menu = tk.Menu(self.master, tearoff=0)
        self.menu.add_command(label="Copy Path", command=self.copy_path)
        self.menu.add_command(label="Open File", command=self.open_file)
        self.menu.add_command(label="Open Containing Folder", command=self.open_folder)
        self.menu.add_command(label="Delete File", command=self.delete_file)

    # ================= BUTTON ACTIONS =================
    def select_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_var.set(folder)
            self.start_scan(folder)

    def pause_scan(self):
        self.pause_event.set()
        self.status_var.set("Scan paused...")

    def resume_scan(self):
        self.pause_event.clear()
        self.status_var.set("Resuming scan...")

    def stop_scan(self):
        self.stop_event.set()
        self.pause_event.clear()
        self.status_var.set("Stopping scan...")

    def show_about(self):
        messagebox.showinfo(
            f"About {APP_NAME}",
            f"{APP_NAME} v{APP_VERSION}\n\n"
            f"{APP_NAME} is a fast, lightweight tool to detect locked, safe, and duplicate files in any folder. "
            "It uses multi-threaded scanning, hash-based duplicate detection, and a responsive modern UI.\n\n"

            "Key Features:\n"
            "• Detect locked or undeletable files safely\n"
            "• Highlight duplicate files in gold\n"
            "• Real-time scanning progress with pause/resume/stop\n"
            "• Multi-threaded hashing for speed\n"
            "• Batch updates to avoid GUI freezing on large folders\n"
            "• Copy file paths or open files/folders directly from the UI\n"
            "• Context menu with delete support\n"
            "• Filter files by status: Safe, Locked, Unknown\n"
            "• Clean, modern UI using ttkbootstrap\n\n"

            "Use Cases:\n"
            "• Quickly find locked or undeletable files on your system\n"
            "• Identify duplicate files to free up storage\n"
            "• Inspect folder contents before cleaning or archiving\n"
            "• Copy or open files easily from within the app\n\n"

            "Tips:\n"
            "1. Click 'Select Folder' to choose the folder to scan.\n"
            "2. Use 'Highlight Duplicates' to see duplicates in gold.\n"
            "3. Pause/Resume or Stop scanning as needed.\n"
            "4. Right-click any file for additional actions (Copy path, Open, Delete).\n"
            "5. Use filters to view only Safe, Locked, or Unknown files.\n\n"

            f"{APP_NAME} – Fast, Safe, and Easy File Analysis.\n"
            f"{APP_AUTHOR} / Website: {APP_WEBSITE}"
        )

    # ================= SCANNING =================
    def start_scan(self, folder):
        self.stop_event.clear()
        self.pause_event.clear()
        self.tree.delete(*self.tree.get_children())
        self.progress_val.set(0)
        self.hash_map = {}
        threading.Thread(target=self.scan_folder_thread, args=(folder,), daemon=True).start()

    def scan_folder_thread(self, folder):
        self.status_var.set("Scanning...")
        file_list = []
        for root, _, files in os.walk(folder):
            for f in files:
                file_list.append(os.path.join(root, f))
        total_files = len(file_list)
        if total_files == 0:
            self.status_var.set("No files found")
            return

        scanned = 0
        status_counts = {"red": 0, "orange": 0, "green": 0}
        batch = []

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
            futures = {executor.submit(self.process_file, path): path for path in file_list}
            for future in concurrent.futures.as_completed(futures):
                if self.stop_event.is_set():
                    self.status_var.set("Scan stopped.")
                    return
                while self.pause_event.is_set():
                    time.sleep(0.2)
                full_path, status, color, size_mb, sha1, dup_tag = future.result()
                status_counts[color] += 1
                batch.append((full_path, status, color, size_mb, sha1, dup_tag))
                scanned += 1

                # Update GUI every 50 files
                if len(batch) >= 50 or scanned == total_files:
                    self.master.after(0, lambda b=batch.copy(): self.update_tree_batch(b))
                    batch.clear()

                progress = (scanned / total_files) * 100
                self.master.after(0, lambda p=progress: self.progress_val.set(p))

        self.master.after(0, lambda: self.status_var.set(
            f"Locked: {status_counts['red']} | Unknown: {status_counts['orange']} | Safe: {status_counts['green']} | Total: {total_files}"
        ))

    def process_file(self, path):
        status, color = self.get_file_status(path)
        size_mb = os.path.getsize(path) / 1024 / 1024
        sha1 = self.file_hash(path)
        dup_tag = ""
        if sha1 in self.hash_map:
            dup_tag = "duplicate"
        else:
            self.hash_map[sha1] = path
        return path, status, color, size_mb, sha1, dup_tag

    def update_tree_batch(self, batch):
        for full_path, status, color, size_mb, sha1, dup_tag in batch:
            self.tree.insert("", "end", values=(status, f"{size_mb:.2f}", sha1), tags=(color, dup_tag), text=full_path)
        self.tree.tag_configure("red", foreground="#ff4d4d")      # bright red
        self.tree.tag_configure("orange", foreground="#ff9900")   # bright orange
        self.tree.tag_configure("green", foreground="#33cc33")    # bright green
        self.tree.tag_configure("duplicate", background="#FFD700")# gold highlight

    # ================= FILE HELPERS =================
    def get_file_status(self, path):
        ext = os.path.splitext(path)[1].lower()
        try:
            if not ext:
                return "Unknown Extension", "orange"
            with open(path, "r+"):
                pass
            return "Safe/Deletable", "green"
        except (PermissionError, OSError):
            return "Locked/Undeletable", "red"

    def file_hash(self, path, block_size=65536):
        sha1 = hashlib.sha1()
        try:
            with open(path, "rb") as f:
                for block in iter(lambda: f.read(block_size), b""):
                    sha1.update(block)
        except Exception:
            return "ERROR"
        return sha1.hexdigest()

    def highlight_duplicates(self):
        items = self.tree.get_children()
        hash_map = {}
        for item in items:
            sha1 = self.tree.item(item, "values")[2]
            if sha1 in hash_map:
                current_tags = self.tree.item(item, "tags")
                self.tree.item(item, tags=current_tags + ("duplicate",))
            else:
                hash_map[sha1] = item
        self.tree.tag_configure("duplicate", background="#FFD700")
        messagebox.showinfo("Duplicates Highlighted", "Duplicate files are highlighted in gold.\nNo files were deleted.")

    # ================= FILTER =================
    def filter_files(self, filter_type):
        for item in self.tree.get_children():
            tags = self.tree.item(item, "tags")
            if filter_type == "all":
                self.tree.reattach(item, "", "end")
            elif filter_type == "locked" and "red" in tags:
                self.tree.reattach(item, "", "end")
            elif filter_type == "unknown" and "orange" in tags:
                self.tree.reattach(item, "", "end")
            elif filter_type == "safe" and "green" in tags:
                self.tree.reattach(item, "", "end")
            else:
                self.tree.detach(item)
        self.filter_var.set(filter_type)

    # ================= CONTEXT MENU =================
    def show_context_menu(self, event):
        iid = self.tree.identify_row(event.y)
        if iid:
            self.tree.selection_set(iid)
            self.menu.post(event.x_root, event.y_root)

    def copy_path(self, event=None):
        item = self.tree.focus()
        if item:
            path = self.tree.item(item, "text")
            self.master.clipboard_clear()
            self.master.clipboard_append(path)
            messagebox.showinfo("Copied", f"File path copied to clipboard:\n{path}")

    def open_file(self):
        item = self.tree.focus()
        if item:
            path = self.tree.item(item, "text")
            try:
                if sys.platform == "win32":
                    os.startfile(path)
                elif sys.platform == "darwin":
                    subprocess.call(["open", path])
                else:
                    subprocess.call(["xdg-open", path])
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def open_folder(self):
        item = self.tree.focus()
        if item:
            path = os.path.dirname(self.tree.item(item, "text"))
            try:
                if sys.platform == "win32":
                    os.startfile(path)
                elif sys.platform == "darwin":
                    subprocess.call(["open", path])
                else:
                    subprocess.call(["xdg-open", path])
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def delete_file(self):
        item = self.tree.focus()
        if item:
            path = self.tree.item(item, "text")
            if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete:\n{path}?"):
                try:
                    os.remove(path)
                    self.tree.delete(item)
                    messagebox.showinfo("Deleted", "File deleted successfully.")
                except Exception as e:
                    messagebox.showerror("Error", str(e))

# ================= RUN =================
if __name__ == "__main__":
    root = tk.Tk()
    app = FileScannerApp(root)
    root.mainloop()
