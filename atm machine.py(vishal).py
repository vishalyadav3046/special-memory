import tkinter as tk
from tkinter import messagebox
import json
import os
from datetime import datetime, timedelta
import time

class ATM:
    def __init__(self):
        self.data_file = "atm_data.json"
        self.users = self.load_data()
        self.current_user = None
        self.transaction_history = []
        self.daily_withdrawn = 0
        self.last_reset_date = datetime.now().date()

    def load_data(self):
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    return json.load(f)
            except:
                pass
        return {
            "user1": {"pin": "1234", "balance": 125000.0, "history": [], "failed_attempts": 0, "locked_until": None},
            "user2": {"pin": "5678", "balance": 87500.0, "history": [], "failed_attempts": 0, "locked_until": None}
        }

    def save_data(self):
        with open(self.data_file, 'w') as f:
            json.dump(self.users, f, indent=4)

    def reset_daily_limit(self):
        today = datetime.now().date()
        if self.last_reset_date != today:
            self.daily_withdrawn = 0
            self.last_reset_date = today

    def login(self, username, pin):
        if username not in self.users:
            return False
        user = self.users[username]
        if user.get("locked_until"):
            if datetime.now() < datetime.fromisoformat(user["locked_until"]):
                return False
            else:
                user["locked_until"] = None
                user["failed_attempts"] = 0

        if user["pin"] == pin:
            self.current_user = username
            self.transaction_history = user.get("history", [])[-10:]
            self.daily_withdrawn = 0
            return True
        else:
            user["failed_attempts"] = user.get("failed_attempts", 0) + 1
            if user["failed_attempts"] >= 3:
                user["locked_until"] = (datetime.now() + timedelta(minutes=5)).isoformat()
                self.save_data()
            return False

    def change_pin(self, old_pin, new_pin):
        if self.users[self.current_user]["pin"] == old_pin and len(new_pin) == 4 and new_pin.isdigit():
            self.users[self.current_user]["pin"] = new_pin
            self.add_transaction("PIN Changed Successfully")
            self.save_data()
            return True
        return False

    def check_balance(self):
        return self.users[self.current_user]["balance"]

    def deposit(self, amount):
        if amount > 0:
            self.users[self.current_user]["balance"] += amount
            self.add_transaction(f"Deposit: +₹{amount:,.2f}")
            self.save_data()
            return True
        return False

    def withdraw(self, amount):
        self.reset_daily_limit()
        if amount > 20000 - self.daily_withdrawn:
            return False, "Daily withdrawal limit (₹20,000) exceeded"
        if amount > 0 and amount <= self.users[self.current_user]["balance"]:
            self.users[self.current_user]["balance"] -= amount
            self.daily_withdrawn += amount
            self.add_transaction(f"Withdrawal: -₹{amount:,.2f}")
            self.save_data()
            return True, None
        return False, "Insufficient balance"

    def transfer(self, target_user, amount):
        if target_user not in self.users or target_user == self.current_user:
            return False
        if amount > 0 and amount <= self.users[self.current_user]["balance"]:
            self.users[self.current_user]["balance"] -= amount
            self.users[target_user]["balance"] += amount
            self.add_transaction(f"Transfer to {target_user}: -₹{amount:,.2f}")
            self.users[target_user].setdefault("history", []).append(
                f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Transfer from {self.current_user}: +₹{amount:,.2f}")
            self.save_data()
            return True
        return False

    def add_transaction(self, description):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        transaction = f"{timestamp} | {description}"
        self.users[self.current_user].setdefault("history", []).append(transaction)
        self.transaction_history = self.users[self.current_user]["history"][-10:]
        self.save_data()

    def get_mini_statement(self):
        return self.transaction_history

    def generate_receipt(self, transaction_type, amount=None):
        lines = [
            "="*45,
            "     STATE BANK OF INDIA - ATM",
            "="*45,
            f"Date     : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Account  : {self.current_user}",
            "-"*45
        ]
        if amount:
            lines.append(f"Type     : {transaction_type}")
            lines.append(f"Amount   : ₹{amount:,.2f}")
        lines.extend([
            f"Balance  : ₹{self.check_balance():,.2f}",
            "="*45,
            "Thank You for Banking with SBI!",
            "="*45
        ])
        return "\n".join(lines)


class ATM_GUI:
    def __init__(self):
        self.atm = ATM()
        self.root = tk.Tk()
        self.root.title("🏧 STATE BANK OF INDIA - ATM")
        self.root.geometry("760x680")
        self.root.configure(bg="#001f3f")
        self.root.resizable(False, False)
        self.last_activity = time.time()
        self.create_login_screen()
        self.check_timeout()

    def check_timeout(self):
        if self.atm.current_user and time.time() - self.last_activity > 120:
            messagebox.showinfo("Session Timeout", "You have been logged out due to inactivity.")
            self.create_login_screen()
        self.root.after(10000, self.check_timeout)

    def update_activity(self):
        self.last_activity = time.time()

    def create_login_screen(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        # Header and login UI (same as before)
        header = tk.Frame(self.root, bg="#002b5c", height=90)
        header.pack(fill="x")
        tk.Label(header, text="🏧 SBI ATM", font=("Arial", 32, "bold"), fg="#00ff41", bg="#002b5c").pack(pady=20)

        frame = tk.Frame(self.root, bg="#001f3f")
        frame.pack(pady=50)

        tk.Label(frame, text="Username / Card No.", font=("Arial", 13), fg="#b0d4ff", bg="#001f3f").pack()
        self.username_entry = tk.Entry(frame, font=("Arial", 18), width=28, justify="center", bg="#e6f0ff")
        self.username_entry.pack(pady=12)
        self.username_entry.insert(0, "user1")

        tk.Label(frame, text="PIN", font=("Arial", 13), fg="#b0d4ff", bg="#001f3f").pack()
        self.pin_entry = tk.Entry(frame, font=("Arial", 18), width=28, show="*", justify="center", bg="#e6f0ff")
        self.pin_entry.pack(pady=12)
        self.pin_entry.insert(0, "1234")

        tk.Button(frame, text="INSERT CARD → LOGIN", command=self.login, 
                  font=("Arial", 15, "bold"), bg="#00cc00", fg="white", width=32, height=2).pack(pady=40)

    def login(self):
        self.update_activity()
        username = self.username_entry.get().strip()
        pin = self.pin_entry.get().strip()
        if self.atm.login(username, pin):
            messagebox.showinfo("Welcome", f"Welcome to SBI ATM\n{username.upper()}")
            self.create_main_menu()
        else:
            user = self.atm.users.get(username)
            if user and user.get("locked_until"):
                messagebox.showerror("Account Locked", "Account is locked for 5 minutes!")
            else:
                messagebox.showerror("Error", "Invalid Card or PIN!")

    def create_main_menu(self):
        for widget in self.root.winfo_children():
            widget.destroy()

        header = tk.Frame(self.root, bg="#002b5c", height=70)
        header.pack(fill="x")
        tk.Label(header, text="🏧 STATE BANK OF INDIA ATM", font=("Arial", 20, "bold"), fg="#00ff41", bg="#002b5c").pack(pady=15)

        frame = tk.Frame(self.root, bg="#001f3f")
        frame.pack(pady=20, padx=50, fill="both", expand=True)

        balance = self.atm.check_balance()
        tk.Label(frame, text=f"AVAILABLE BALANCE\n₹{balance:,.2f}", 
                font=("Arial", 18, "bold"), fg="#ffff00", bg="#001f3f").pack(pady=20)

        btn_frame = tk.Frame(frame, bg="#001f3f")
        btn_frame.pack(pady=10)

        options = [
            ("1. BALANCE ENQUIRY", self.show_balance),
            ("2. CASH DEPOSIT", self.deposit_money),
            ("3. CASH WITHDRAWAL", self.withdraw_money),
            ("4. MONEY TRANSFER", self.transfer_money),
            ("5. CHANGE PIN", self.change_pin_screen),
            ("6. MINI STATEMENT", self.show_mini_statement),
        ]

        for text, cmd in options:
            tk.Button(btn_frame, text=text, command=lambda c=cmd: (self.update_activity(), c()), 
                      font=("Arial", 13, "bold"), bg="#003366", fg="white", width=38, height=2).pack(pady=7)

        tk.Button(frame, text="EXIT / LOGOUT", command=self.create_login_screen,
                  font=("Arial", 12, "bold"), bg="#aa0000", fg="white", width=30, height=2).pack(pady=25)

    # Other methods (show_balance, deposit_money, etc.) remain similar with receipt and activity update

    def show_balance(self):
        self.update_activity()
        balance = self.atm.check_balance()
        receipt = self.atm.generate_receipt("Balance Enquiry")
        messagebox.showinfo("Balance", f"₹{balance:,.2f}\n\n{receipt}")

    def deposit_money(self):
        self.update_activity()
        amount = self.get_amount("Deposit")
        if amount and self.atm.deposit(amount):
            receipt = self.atm.generate_receipt("Cash Deposit", amount)
            messagebox.showinfo("Success", f"₹{amount:,.2f} deposited!\n\n{receipt}")
            self.create_main_menu()

    def withdraw_money(self):
        self.update_activity()
        amount = self.get_amount("Withdrawal")
        if amount:
            success, msg = self.atm.withdraw(amount)
            if success:
                receipt = self.atm.generate_receipt("Cash Withdrawal", amount)
                messagebox.showinfo("Success", f"₹{amount:,.2f} withdrawn!\n\n{receipt}")
                self.create_main_menu()
            else:
                messagebox.showerror("Failed", msg)

    def transfer_money(self):
        self.update_activity()
        # (Dialog for transfer - same as previous version)
        dialog = tk.Toplevel(self.root)
        dialog.title("Money Transfer")
        dialog.geometry("420x300")
        dialog.configure(bg="#001f3f")
        dialog.grab_set()

        tk.Label(dialog, text="Transfer to Username", fg="#ffff00", bg="#001f3f").pack(pady=10)
        target_entry = tk.Entry(dialog, font=("Arial", 14), justify="center")
        target_entry.pack(pady=5)

        tk.Label(dialog, text="Amount (₹)", fg="#ffff00", bg="#001f3f").pack(pady=10)
        amount_var = tk.StringVar()
        amount_entry = tk.Entry(dialog, textvariable=amount_var, font=("Arial", 14), justify="center")
        amount_entry.pack(pady=5)

        def submit():
            target = target_entry.get().strip()
            try:
                amount = float(amount_var.get())
                if self.atm.transfer(target, amount):
                    messagebox.showinfo("Success", f"₹{amount:,.2f} transferred to {target}!")
                    dialog.destroy()
                    self.create_main_menu()
                else:
                    messagebox.showerror("Failed", "Transfer failed!")
            except:
                messagebox.showerror("Error", "Invalid input")

        tk.Button(dialog, text="TRANSFER", command=submit, bg="#00aa00", fg="white").pack(pady=20)

    def get_amount(self, action):
        # Same as previous realistic dialog
        dialog = tk.Toplevel(self.root)
        dialog.title(f"{action}")
        dialog.geometry("420x240")
        dialog.configure(bg="#001f3f")
        dialog.grab_set()

        tk.Label(dialog, text=f"Enter {action} Amount (₹)", font=("Arial", 14, "bold"), fg="#00ff88", bg="#001f3f").pack(pady=20)
        amount_var = tk.StringVar()
        entry = tk.Entry(dialog, textvariable=amount_var, font=("Arial", 20), justify="center", bg="#ccffdd")
        entry.pack(pady=10)
        entry.focus()

        result = [None]
        def submit():
            try:
                result[0] = float(amount_var.get())
                if result[0] > 0:
                    dialog.destroy()
            except:
                messagebox.showerror("Error", "Invalid amount")
        tk.Button(dialog, text="CONFIRM", command=submit, bg="#00cc44", fg="white").pack(pady=20)
        dialog.wait_window()
        return result[0]

    def change_pin_screen(self):
        self.update_activity()
        # Same as before
        dialog = tk.Toplevel(self.root)
        dialog.title("Change PIN")
        dialog.geometry("440x280")
        dialog.configure(bg="#001f3f")
        dialog.grab_set()

        tk.Label(dialog, text="CHANGE PIN", font=("Arial", 16, "bold"), fg="#ffff00", bg="#001f3f").pack(pady=15)
        tk.Label(dialog, text="Old PIN", fg="#b0d4ff", bg="#001f3f").pack()
        old_entry = tk.Entry(dialog, show="*", font=("Arial", 14), justify="center")
        old_entry.pack(pady=5)
        tk.Label(dialog, text="New PIN", fg="#b0d4ff", bg="#001f3f").pack()
        new_entry = tk.Entry(dialog, show="*", font=("Arial", 14), justify="center")
        new_entry.pack(pady=5)

        def submit():
            if self.atm.change_pin(old_entry.get().strip(), new_entry.get().strip()):
                messagebox.showinfo("Success", "PIN changed!")
                dialog.destroy()
            else:
                messagebox.showerror("Error", "Failed to change PIN")
        tk.Button(dialog, text="UPDATE", command=submit, bg="#ff8800", fg="white").pack(pady=25)

    def show_mini_statement(self):
        self.update_activity()
        history = self.atm.get_mini_statement()
        if not history:
            messagebox.showinfo("Mini Statement", "No transactions yet.")
            return
        win = tk.Toplevel(self.root)
        win.title("Mini Statement")
        win.geometry("680x520")
        win.configure(bg="#001f3f")
        tk.Label(win, text="MINI STATEMENT", font=("Arial", 16, "bold"), fg="#ffff00", bg="#001f3f").pack(pady=10)
        text = tk.Text(win, font=("Courier", 11), bg="#112233", fg="#aaffaa")
        text.pack(padx=25, pady=10, fill="both", expand=True)
        for line in reversed(history):
            text.insert("end", "  " + line + "\n\n")
        text.config(state="disabled")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = ATM_GUI()
    app.run()