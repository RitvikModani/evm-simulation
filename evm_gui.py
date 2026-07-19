import tkinter as tk
from tkinter import ttk, messagebox

from evm_simulation import ControlUnit

LOCK_COLOR = "#c0392b"
UNLOCK_COLOR = "#27ae60"


class EVMApp:
    """Two-window EVM simulation: a Control Unit (officer) and a Ballot Unit (voter),
    mirroring the two physically separate devices used in real Indian EVMs.
    """

    def __init__(self):
        self.control = ControlUnit()
        self.ballot_win = None
        self.ballot_status_label = None
        self.vote_buttons = []

        self.root = tk.Tk()
        self.root.title("EVM - Control Unit")
        self.root.geometry("420x480+80+80")
        self.root.protocol("WM_DELETE_WINDOW", self._on_power_off)

        self._build_setup_ui()
        self.root.mainloop()

    # ---------- setup screen ----------

    def _build_setup_ui(self):
        header = tk.Label(
            self.root,
            text="ELECTION COMMISSION OF INDIA\nEVM - CONTROL UNIT",
            font=("Segoe UI", 12, "bold"),
            justify="center",
        )
        header.pack(pady=(12, 8))

        form = ttk.Frame(self.root)
        form.pack(pady=4, padx=16, fill="x")

        ttk.Label(form, text="Candidate name:").grid(row=0, column=0, sticky="w")
        self.name_entry = ttk.Entry(form)
        self.name_entry.grid(row=0, column=1, sticky="ew", padx=4, pady=2)

        ttk.Label(form, text="Party / symbol:").grid(row=1, column=0, sticky="w")
        self.party_entry = ttk.Entry(form)
        self.party_entry.grid(row=1, column=1, sticky="ew", padx=4, pady=2)
        form.columnconfigure(1, weight=1)

        self.party_entry.bind("<Return>", lambda e: self._add_candidate())
        self.name_entry.bind("<Return>", lambda e: self.party_entry.focus())

        ttk.Button(self.root, text="Add Candidate", command=self._add_candidate).pack(pady=4)

        self.candidate_list = tk.Listbox(self.root, height=8)
        self.candidate_list.pack(padx=16, pady=4, fill="both", expand=True)

        ttk.Button(self.root, text="Remove Selected", command=self._remove_candidate).pack(pady=(0, 4))

        self.setup_status = tk.Label(self.root, text="Add 2-8 candidates. NOTA is added automatically.")
        self.setup_status.pack(pady=(0, 4))

        ttk.Button(self.root, text="Finish Setup", command=self._finish_setup).pack(pady=(0, 12))

    def _add_candidate(self):
        name = self.name_entry.get().strip()
        party = self.party_entry.get().strip()

        if len(self.control.candidates) >= 8:
            messagebox.showwarning("EVM", "Cannot register more than 8 candidates.")
            return
        if not name:
            messagebox.showwarning("EVM", "Candidate name cannot be empty.")
            return

        self.control.add_candidate(name, party)
        n = len(self.control.candidates)
        self.candidate_list.insert("end", f"{n}. {name} ({party})")
        self.name_entry.delete(0, "end")
        self.party_entry.delete(0, "end")
        self.name_entry.focus()

    def _remove_candidate(self):
        selection = self.candidate_list.curselection()
        if not selection:
            return
        index = selection[0]
        del self.control.candidates[index]
        self._refresh_candidate_list()

    def _refresh_candidate_list(self):
        self.candidate_list.delete(0, "end")
        for i, c in enumerate(self.control.candidates):
            self.candidate_list.insert("end", f"{i + 1}. {c.name} ({c.party})")

    def _finish_setup(self):
        success, message = self.control.finalize_candidates()
        if not success:
            messagebox.showerror("EVM", message)
            return

        for widget in self.root.winfo_children():
            widget.destroy()

        self._build_operational_ui()
        self._open_ballot_window()

    # ---------- operational (control unit) screen ----------

    def _build_operational_ui(self):
        header = tk.Label(
            self.root,
            text="ELECTION COMMISSION OF INDIA\nEVM - CONTROL UNIT",
            font=("Segoe UI", 12, "bold"),
            justify="center",
        )
        header.pack(pady=(12, 4))

        self.vote_count_label = tk.Label(self.root, text="Total votes cast: 0", font=("Segoe UI", 10, "bold"))
        self.vote_count_label.pack(pady=(0, 8))

        button_frame = ttk.Frame(self.root)
        button_frame.pack(pady=4)

        self.ballot_btn = ttk.Button(button_frame, text="1. Ballot", command=self._on_ballot)
        self.ballot_btn.grid(row=0, column=0, padx=4, pady=4)
        ttk.Button(button_frame, text="2. Close Poll", command=self._on_close_poll).grid(row=0, column=1, padx=4, pady=4)
        ttk.Button(button_frame, text="3. Result", command=self._on_result).grid(row=1, column=0, padx=4, pady=4)
        ttk.Button(button_frame, text="4. Power Off", command=self._on_power_off).grid(row=1, column=1, padx=4, pady=4)

        tk.Label(self.root, text="Log:").pack(anchor="w", padx=16)
        log_frame = ttk.Frame(self.root)
        log_frame.pack(padx=16, pady=(0, 12), fill="both", expand=True)

        self.log_text = tk.Text(log_frame, height=12, state="disabled", wrap="word")
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _log(self, message):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    # ---------- ballot unit window ----------

    def _open_ballot_window(self):
        self.ballot_win = tk.Toplevel(self.root)
        self.ballot_win.title("EVM - Ballot Unit")
        self.ballot_win.geometry("320x420+560+80")
        self.ballot_win.protocol("WM_DELETE_WINDOW", lambda: None)  # voters can't close their own booth

        tk.Label(self.ballot_win, text="BALLOT UNIT", font=("Segoe UI", 12, "bold")).pack(pady=(12, 4))

        self.ballot_status_label = tk.Label(
            self.ballot_win, text="LOCKED", font=("Segoe UI", 11, "bold"), fg="white", bg=LOCK_COLOR,
        )
        self.ballot_status_label.pack(pady=4, ipadx=10, ipady=4)

        candidates_frame = ttk.Frame(self.ballot_win)
        candidates_frame.pack(padx=12, pady=8, fill="both", expand=True)

        self.vote_buttons = []
        for i, c in enumerate(self.control.candidates):
            btn = ttk.Button(
                candidates_frame,
                text=f"{i + 1}. {c.name} ({c.party})",
                command=lambda choice=i + 1: self._on_vote(choice),
                state="disabled",
            )
            btn.pack(fill="x", pady=2)
            self.vote_buttons.append(btn)

        self.ballot_feedback = tk.Label(self.ballot_win, text="", wraplength=280, justify="center")
        self.ballot_feedback.pack(pady=8)

    def _set_ballot_locked(self, locked):
        state = "disabled" if locked else "normal"
        for btn in self.vote_buttons:
            btn.configure(state=state)
        self.ballot_status_label.configure(
            text="LOCKED" if locked else "UNLOCKED",
            bg=LOCK_COLOR if locked else UNLOCK_COLOR,
        )

    # ---------- control unit actions ----------

    def _on_ballot(self):
        success, message = self.control.press_ballot_button()
        self._log(message)
        if not success:
            messagebox.showwarning("EVM", message)
            return
        self.ballot_btn.configure(state="disabled")
        self._set_ballot_locked(False)
        self.ballot_feedback.configure(text="")
        self.ballot_win.lift()

    def _on_vote(self, choice):
        success, message = self.control.cast_vote(choice)
        self.ballot_feedback.configure(text=message)
        self._log(message)
        if success:
            self.vote_count_label.configure(text=f"Total votes cast: {self.control.total_votes}")
            self._set_ballot_locked(True)
            self.ballot_btn.configure(state="normal")

    def _on_close_poll(self):
        success, message = self.control.close_poll()
        self._log(message)
        if success:
            self.ballot_btn.configure(state="disabled")

    def _on_result(self):
        success, message, ranked = self.control.get_results()
        if not success:
            messagebox.showwarning("EVM", message)
            return

        win = tk.Toplevel(self.root)
        win.title("EVM - Result")
        win.geometry("360x360+320+200")

        tk.Label(win, text="RESULTS", font=("Segoe UI", 12, "bold")).pack(pady=(12, 4))

        table = ttk.Treeview(win, columns=("party", "votes"), show="tree headings", height=len(ranked))
        table.heading("#0", text="Candidate")
        table.heading("party", text="Party")
        table.heading("votes", text="Votes")
        table.column("#0", width=140)
        table.column("party", width=110)
        table.column("votes", width=60, anchor="center")
        for c in ranked:
            table.insert("", "end", text=c.name, values=(c.party, c.votes))
        table.pack(padx=12, pady=4, fill="both", expand=True)

        tk.Label(win, text=f"Total votes cast: {self.control.total_votes}").pack(pady=(4, 0))
        tk.Label(
            win, text=self.control.winner_summary(ranked), font=("Segoe UI", 10, "bold"), wraplength=320, justify="center",
        ).pack(pady=8)

    def _on_power_off(self):
        if not messagebox.askokcancel("EVM", "Power off the EVM?"):
            return
        self.root.destroy()


if __name__ == "__main__":
    EVMApp()
