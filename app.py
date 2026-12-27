import os
import sqlite3
import shutil
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, datetime
from calendar import monthrange

APP_NAME = "FinValue HR & Payroll"
DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
DB_PATH = os.path.join(DB_DIR, "finvalue_payroll.db")
NAVY = "#14243A"
BLUE = "#1E4D78"
BG = "#F2F5F9"

def db():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS employees (
        emp_id TEXT PRIMARY KEY, name TEXT NOT NULL, department TEXT,
        designation TEXT, doj TEXT, monthly_gross REAL NOT NULL DEFAULT 0,
        bank_account TEXT, ifsc TEXT, uan TEXT, esic_ip TEXT, active INTEGER NOT NULL DEFAULT 1)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT, emp_id TEXT NOT NULL,
        work_date TEXT NOT NULL, status TEXT NOT NULL,
        UNIQUE(emp_id, work_date),
        FOREIGN KEY(emp_id) REFERENCES employees(emp_id))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS payroll (
        id INTEGER PRIMARY KEY AUTOINCREMENT, emp_id TEXT NOT NULL,
        year INTEGER NOT NULL, month INTEGER NOT NULL, payable_days REAL NOT NULL,
        calendar_days INTEGER NOT NULL, gross REAL NOT NULL,
        deductions REAL NOT NULL DEFAULT 0, net REAL NOT NULL,
        UNIQUE(emp_id, year, month),
        FOREIGN KEY(emp_id) REFERENCES employees(emp_id))""")
    employee_cols={r["name"] for r in conn.execute("PRAGMA table_info(employees)").fetchall()}\n    for col in ("uan","esic_ip"):\n        if col not in employee_cols: conn.execute("ALTER TABLE employees ADD COLUMN {} TEXT".format(col))\n    payroll_cols={r["name"] for r in conn.execute("PRAGMA table_info(payroll)").fetchall()}
    for col, definition in {"employee_pf":"REAL NOT NULL DEFAULT 0","employee_esi":"REAL NOT NULL DEFAULT 0","employer_pf":"REAL NOT NULL DEFAULT 0","employer_esi":"REAL NOT NULL DEFAULT 0"}.items():
        if col not in payroll_cols: conn.execute("ALTER TABLE payroll ADD COLUMN {} {}".format(col,definition))
    conn.commit()
    return conn

class PayrollApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1120x720")
        self.minsize(950, 620)
        self.configure(bg=BG)
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("TNotebook", background=BG, borderwidth=0)
        self.style.configure("TNotebook.Tab", padding=(18, 10), font=("Segoe UI", 10, "bold"))
        self.style.configure("Treeview", rowheight=28, font=("Segoe UI", 9))
        self.style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        self.editing_emp_id = None
        self.build_ui()
        self.refresh_all()

    def build_ui(self):
        header = tk.Frame(self, bg=NAVY, height=76)
        header.pack(fill="x")
        brand_row = tk.Frame(header, bg=NAVY)
        brand_row.pack(fill="x", padx=22, pady=(9, 0))
        tk.Label(brand_row, text="FV", bg="#FFFFFF", fg=NAVY,
                 font=("Segoe UI", 14, "bold"), width=4, height=2).pack(side="left", padx=(0, 12))
        brand_text = tk.Frame(brand_row, bg=NAVY)
        brand_text.pack(side="left", fill="x", expand=True)
        tk.Label(brand_text, text=APP_NAME, bg=NAVY, fg="white",
                 font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(brand_text, text="Manish Gupta  |  HR Admin  |  FinValue Advisors",
                 bg=NAVY, fg="#C8D7E8", font=("Segoe UI", 9)).pack(anchor="w")
        tk.Label(header, text="Employee records  |  Attendance  |  Payroll  |  Payslips",
                 bg=NAVY, fg="#C8D7E8", font=("Segoe UI", 9)).pack(anchor="w", padx=26, pady=(2, 5))
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=18, pady=16)
        self.employee_tab = ttk.Frame(self.tabs, padding=14)
        self.attendance_tab = ttk.Frame(self.tabs, padding=14)
        self.payroll_tab = ttk.Frame(self.tabs, padding=14)
        self.monthly_tab = ttk.Frame(self.tabs, padding=14)
        self.tabs.add(self.employee_tab, text="Employee Master")
        self.tabs.add(self.attendance_tab, text="Daily Attendance")
        self.tabs.add(self.monthly_tab, text="Monthly Attendance")
        self.tabs.add(self.payroll_tab, text="Payroll & Payslips")
        self.build_employees()
        self.build_attendance()
        self.build_monthly_attendance()
        self.build_payroll()

    def tree(self, parent, columns, headings, widths=None):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, pady=(10, 0))
        tv = ttk.Treeview(frame, columns=columns, show="headings")
        for i, (col, heading) in enumerate(zip(columns, headings)):
            tv.heading(col, text=heading)
            tv.column(col, width=(widths[i] if widths else 130), anchor="w")
        sy = ttk.Scrollbar(frame, orient="vertical", command=tv.yview)
        tv.configure(yscrollcommand=sy.set)
        tv.pack(side="left", fill="both", expand=True)
        sy.pack(side="right", fill="y")
        return tv

    def field(self, parent, label, default=""):
        box = ttk.Frame(parent)
        box.pack(side="left", padx=(0, 12), pady=5)
        ttk.Label(box, text=label).pack(anchor="w")
        entry = ttk.Entry(box, width=18)
        entry.insert(0, default)
        entry.pack()
        return entry

    def build_employees(self):
        ttk.Label(self.employee_tab, text="Employee details", font=("Segoe UI", 15, "bold")).pack(anchor="w")
        row1 = ttk.Frame(self.employee_tab); row1.pack(fill="x", pady=(10, 0))
        self.eid = self.field(row1, "Employee ID")
        self.ename = self.field(row1, "Full name")
        dept_box = ttk.Frame(row1); dept_box.pack(side="left", padx=(0, 12), pady=5)
        ttk.Label(dept_box, text="Department").pack(anchor="w")
        self.dept = ttk.Combobox(dept_box, width=16, state="readonly",
            values=["HR Operations","Finance","Accounts","Operations","Technology","Sales","Administration","Other"])
        self.dept.pack()
        self.designation = self.field(row1, "Designation")
        row2 = ttk.Frame(self.employee_tab); row2.pack(fill="x")
        self.doj = self.field(row2, "Date of joining (YYYY-MM-DD)")
        self.salary = self.field(row2, "Monthly gross salary", "0")
        self.bank = self.field(row2, "Bank account")
        self.ifsc = self.field(row2, "IFSC")\n        row3 = ttk.Frame(self.employee_tab); row3.pack(fill="x")\n        self.uan = self.field(row3, "UAN Number (12 digits)")\n        self.esic_ip = self.field(row3, "ESIC IP Number")
        actions = ttk.Frame(self.employee_tab); actions.pack(fill="x", pady=8)
        ttk.Button(actions, text="Save employee", command=self.save_employee).pack(side="left", padx=(0, 8))
        ttk.Button(actions, text="Clear form", command=self.clear_employee).pack(side="left")
        ttk.Button(actions, text="Remove selected", command=self.deactivate_employee).pack(side="left", padx=8)
        ttk.Label(actions, text="Select a row to load it for editing. Remove keeps historical records.").pack(side="left", padx=10)
        self.employee_tree = self.tree(self.employee_tab,
            ("id","name","department","designation","salary","status"),
            ("Employee ID","Name","Department","Designation","Monthly Gross","Status"),
            (110,190,140,150,120,80))
        self.employee_tree.bind("<<TreeviewSelect>>", self.select_employee)

    def clear_employee(self):
        self.editing_emp_id = None
        for e in (self.eid,self.ename,self.designation,self.doj,self.salary,self.bank,self.ifsc,self.uan,self.esic_ip):
            e.delete(0,"end")
        self.dept.set("")
        self.eid.configure(state="normal")
        self.salary.insert(0,"0")

    def save_employee(self):
        emp_id, name = self.eid.get().strip().upper(), self.ename.get().strip()
        department = self.dept.get().strip()
        joining_date = self.doj.get().strip()
        if not emp_id or not name or not department or not joining_date:
            messagebox.showwarning("Required", "Employee ID, full name, Department and Date of Joining are required."); return
        raw_salary = self.salary.get().strip().replace("₹", "").replace(",", "").replace(" ", "")
        try:
            salary = float(raw_salary or "0")
            if salary <= 0: raise ValueError()
        except ValueError:
            messagebox.showwarning("Invalid salary", "Enter a valid monthly gross salary greater than zero, e.g. 18000."); return
        if self.editing_emp_id is None:
            with db() as c:
                exists = c.execute("SELECT 1 FROM employees WHERE emp_id=?", (emp_id,)).fetchone()
            if exists:
                messagebox.showwarning("Duplicate Employee ID", "This Employee ID already exists. Select the employee from the list to edit it, or enter a new ID."); return
        elif emp_id != self.editing_emp_id:
            messagebox.showwarning("Employee ID", "Employee ID cannot be changed while editing."); return
        try:
            with db() as c:
                if self.editing_emp_id is None:
                    c.execute("""INSERT INTO employees
                        (emp_id,name,department,designation,doj,monthly_gross,bank_account,ifsc,uan,esic_ip,active)
                        VALUES (?,?,?,?,?,?,?,?,?,?,1)""",
                        (emp_id,name,department,self.designation.get().strip(),
                         self.doj.get().strip(),salary,self.bank.get().strip(),self.ifsc.get().strip(),self.uan.get().strip(),self.esic_ip.get().strip()))
                else:
                    c.execute("""UPDATE employees SET name=?,department=?,designation=?,doj=?,
                        monthly_gross=?,bank_account=?,ifsc=?,uan=?,esic_ip=?,active=1 WHERE emp_id=?""",
                        (name,department,self.designation.get().strip(),self.doj.get().strip(),
                         salary,self.bank.get().strip(),self.ifsc.get().strip(),self.uan.get().strip(),self.esic_ip.get().strip(),self.editing_emp_id))
            self.refresh_all(); self.clear_employee()
            messagebox.showinfo("Saved", "Employee record saved successfully.")
        except sqlite3.Error as ex:
            messagebox.showerror("Database error", str(ex))

    def select_employee(self, _event=None):
        sel=self.employee_tree.selection()
        if not sel: return
        vals=self.employee_tree.item(sel[0],"values")
        with db() as c: r=c.execute("SELECT * FROM employees WHERE emp_id=?",(vals[0],)).fetchone()
        if r:
            self.clear_employee()
            self.editing_emp_id = r["emp_id"]
            self.eid.configure(state="normal")
            for e,v in zip((self.eid,self.ename,self.dept,self.designation,self.doj,self.salary,self.bank,self.ifsc,self.uan,self.esic_ip),
                (r["emp_id"],r["name"],r["department"],r["designation"],r["doj"],r["monthly_gross"],r["bank_account"],r["ifsc"],r["uan"],r["esic_ip"])):
                if isinstance(e, ttk.Combobox): e.set(str(v or ""))
                else: e.delete(0,"end"); e.insert(0,str(v or ""))

    def deactivate_employee(self):
        sel=self.employee_tree.selection()
        if not sel: messagebox.showwarning("Select", "Select an employee first."); return
        emp_id=self.employee_tree.item(sel[0],"values")[0]
        if messagebox.askyesno("Confirm", f"Deactivate {emp_id}? Historical records will remain."):
            with db() as c: c.execute("UPDATE employees SET active=0 WHERE emp_id=?",(emp_id,))
            self.refresh_all()

    def build_attendance(self):
        ttk.Label(self.attendance_tab,text="Daily attendance entry",font=("Segoe UI",15,"bold")).pack(anchor="w")
        row=ttk.Frame(self.attendance_tab); row.pack(fill="x",pady=12)
        self.a_emp=ttk.Combobox(row,width=22,state="readonly")
        self.a_date=self.field(row,"Date (YYYY-MM-DD)",date.today().isoformat())
        ttk.Label(row,text="Employee").pack(side="left",padx=(0,5))
        self.a_emp.pack(side="left",padx=(0,14))
        ttk.Label(row,text="Status").pack(side="left",padx=(0,5))
        self.a_status=ttk.Combobox(row,values=["Present","Absent","Paid Leave","Weekly Off","Holiday"],state="readonly",width=14)
        self.a_status.set("Present"); self.a_status.pack(side="left",padx=(0,12))
        ttk.Button(row,text="Save attendance",command=self.save_attendance).pack(side="left")
        self.att_tree=self.tree(self.attendance_tab,("date","id","name","status"),
            ("Date","Employee ID","Employee","Status"),(150,130,240,150))

    def save_attendance(self):
        emp=self.a_emp.get().split(" | ")[0] if self.a_emp.get() else ""
        work_date=self.a_date.get().strip()
        status=self.a_status.get()
        try: datetime.strptime(work_date,"%Y-%m-%d")
        except ValueError: messagebox.showwarning("Date", "Use YYYY-MM-DD format."); return
        if not emp: messagebox.showwarning("Employee","Add/select an employee first."); return
        with db() as c:
            c.execute("""INSERT INTO attendance(emp_id,work_date,status) VALUES(?,?,?)
                ON CONFLICT(emp_id,work_date) DO UPDATE SET status=excluded.status""",(emp,work_date,status))
        self.refresh_attendance()

    def build_monthly_attendance(self):
        ttk.Label(self.monthly_tab,text="Monthly attendance register",font=("Segoe UI",15,"bold")).pack(anchor="w")
        row=ttk.Frame(self.monthly_tab); row.pack(fill="x",pady=10)
        now=date.today()
        self.ma_month=self.field(row,"Month (1-12)",str(now.month))
        self.ma_year=self.field(row,"Year",str(now.year))
        ttk.Button(row,text="Load monthly register",command=self.refresh_monthly_attendance).pack(side="left",padx=8,pady=18)
        ttk.Label(self.monthly_tab,text="P = Present | A = Absent | PL = Paid Leave | WO = Weekly Off | H = Holiday").pack(anchor="w")
        frame=ttk.Frame(self.monthly_tab); frame.pack(fill="both",expand=True,pady=(8,0))
        self.month_tree=ttk.Treeview(frame,show="headings")
        sy=ttk.Scrollbar(frame,orient="vertical",command=self.month_tree.yview)
        sx=ttk.Scrollbar(frame,orient="horizontal",command=self.month_tree.xview)
        self.month_tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        self.month_tree.pack(side="top",fill="both",expand=True)
        sx.pack(side="bottom",fill="x"); sy.pack(side="right",fill="y")

    def refresh_monthly_attendance(self):
        try:
            month,year=int(self.ma_month.get()),int(self.ma_year.get())
            if month<1 or month>12 or year<2000 or year>2100: raise ValueError()
        except ValueError:
            messagebox.showwarning("Period","Enter a valid month and year."); return
        days=monthrange(year,month)[1]
        cols=["emp_id","name"]+[str(d) for d in range(1,days+1)]+["P","A","PL","WO","H","Payable"]
        self.month_tree["columns"]=cols
        for col in cols:
            self.month_tree.heading(col,text=col if col not in ("emp_id","name") else ("Employee ID" if col=="emp_id" else "Employee"))
            self.month_tree.column(col,width=95 if col in ("emp_id","name") else 48,stretch=False,anchor="center")
        for item in self.month_tree.get_children(): self.month_tree.delete(item)
        start="{:04d}-{:02d}-01".format(year,month); end="{:04d}-{:02d}-{:02d}".format(year,month,days)
        with db() as conn:
            emps=conn.execute("SELECT emp_id,name FROM employees ORDER BY active DESC,emp_id").fetchall()
            records=conn.execute("SELECT emp_id,work_date,status FROM attendance WHERE work_date BETWEEN ? AND ?",(start,end)).fetchall()
        lookup={(r["emp_id"],int(r["work_date"][-2:])):r["status"] for r in records}
        codes={"Present":"P","Absent":"A","Paid Leave":"PL","Weekly Off":"WO","Holiday":"H"}
        for e in emps:
            statuses=[lookup.get((e["emp_id"],d),"") for d in range(1,days+1)]
            counts={s:statuses.count(s) for s in ("Present","Absent","Paid Leave","Weekly Off","Holiday")}
            payable=sum(counts[s] for s in ("Present","Paid Leave","Weekly Off","Holiday"))
            vals=[e["emp_id"],e["name"]]+[codes.get(s,"") for s in statuses]+[counts["Present"],counts["Absent"],counts["Paid Leave"],counts["Weekly Off"],counts["Holiday"],payable]
            self.month_tree.insert("","end",values=vals)

    def build_payroll(self):
        ttk.Label(self.payroll_tab,text="Monthly payroll",font=("Segoe UI",15,"bold")).pack(anchor="w")
        row=ttk.Frame(self.payroll_tab); row.pack(fill="x",pady=12)
        now=date.today()
        self.p_month=self.field(row,"Month (1-12)",str(now.month))
        self.p_year=self.field(row,"Year",str(now.year))
        ttk.Button(row,text="Generate / refresh payroll",command=self.generate_payroll).pack(side="left",padx=8,pady=18)
        ttk.Button(row,text="Export selected payslip",command=self.export_payslip).pack(side="left",pady=18)
        ttk.Button(row,text="Backup database",command=self.backup).pack(side="left",padx=8,pady=18)
        ttk.Label(self.payroll_tab,text="Attendance rule: Present, Paid Leave, Weekly Off and Holiday count as payable days. Absent does not.").pack(anchor="w")
        ttk.Label(self.payroll_tab,text="Demo assumptions: PF employee 12%, employer 13%; ESIC employee 0.75%, employer 3.25% when gross payable is up to ₹21,000. Verify current rules before live payroll.").pack(anchor="w",pady=(3,0))
        self.esi_summary=ttk.Label(self.payroll_tab,text="ESIC eligible: 0 | Not eligible: 0 | Employee ESIC: ₹0.00 | Employer ESIC: ₹0.00",font=("Segoe UI",10,"bold"))
        self.esi_summary.pack(anchor="w",pady=6)
        self.pay_tree=self.tree(self.payroll_tab,("id","name","days","gross","pfemp","esemp","ded","net","pfempr","esempr"),
            ("Employee ID","Name","Payable days","Gross","Employee PF","Employee ESIC","Other Ded.","Net Pay","Employer PF","Employer ESIC"),
            (95,150,85,100,95,100,95,100,95,100))
        self.pay_tree.bind("<<TreeviewSelect>>",self.select_payroll)

    def generate_payroll(self):
        try:
            month,year=int(self.p_month.get()),int(self.p_year.get())
            if month<1 or month>12 or year<2000 or year>2100: raise ValueError()
        except ValueError:
            messagebox.showwarning("Period","Enter a valid month (1-12) and year."); return
        total=monthrange(year,month)[1]
        start=f"{year:04d}-{month:02d}-01"; end=f"{year:04d}-{month:02d}-{total:02d}"
        with db() as c:
            employees=c.execute("SELECT * FROM employees WHERE active=1 ORDER BY emp_id").fetchall()
            for e in employees:
                rows=c.execute("SELECT status FROM attendance WHERE emp_id=? AND work_date BETWEEN ? AND ?",
                               (e["emp_id"],start,end)).fetchall()
                payable=sum(1 for r in rows if r["status"] in ("Present","Paid Leave","Weekly Off","Holiday"))
                gross=round(float(e["monthly_gross"])*payable/total,2)
                old=c.execute("SELECT deductions FROM payroll WHERE emp_id=? AND year=? AND month=?",
                              (e["emp_id"],year,month)).fetchone()
                deductions=float(old["deductions"]) if old else 0.0
                pf_wage=min(round(gross*0.50,2),15000.0)
                employee_pf=round(pf_wage*0.12,2)
                employer_pf=round(pf_wage*0.13,2)
                esi_eligible=float(e["monthly_gross"])<=21000
                employee_esi=round(gross*0.0075,2) if esi_eligible else 0.0
                employer_esi=round(gross*0.0325,2) if esi_eligible else 0.0
                net=round(gross-deductions-employee_pf-employee_esi,2)
                c.execute("""INSERT INTO payroll(emp_id,year,month,payable_days,calendar_days,gross,deductions,net,employee_pf,employee_esi,employer_pf,employer_esi)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(emp_id,year,month) DO UPDATE SET
                    payable_days=excluded.payable_days,calendar_days=excluded.calendar_days,gross=excluded.gross,net=excluded.net,
                    employee_pf=excluded.employee_pf,employee_esi=excluded.employee_esi,employer_pf=excluded.employer_pf,employer_esi=excluded.employer_esi""",
                    (e["emp_id"],year,month,payable,total,gross,deductions,net,employee_pf,employee_esi,employer_pf,employer_esi))
        self.refresh_payroll()
        messagebox.showinfo("Payroll ready","Payroll calculated. Review attendance and enter any approved deductions before issuing payslips.")

    def select_payroll(self,_event=None):
        sel=self.pay_tree.selection()
        if not sel:return
        emp_id=self.pay_tree.item(sel[0],"values")[0]
        val=simpledialog_prompt(self, "Manual deductions", "Enter approved total deductions for "+emp_id+":", "0")
        if val is None:return
        try:
            deduction=float(val)
            if deduction<0:raise ValueError()
        except ValueError:
            messagebox.showwarning("Invalid","Enter a non-negative number.");return
        period=(int(self.p_year.get()),int(self.p_month.get()))
        with db() as c:
            r=c.execute("SELECT gross,employee_pf,employee_esi FROM payroll WHERE emp_id=? AND year=? AND month=?", (emp_id,*period)).fetchone()
            if r:
                c.execute("UPDATE payroll SET deductions=?,net=? WHERE emp_id=? AND year=? AND month=?",
                          (deduction,round(r["gross"]-deduction-r["employee_pf"]-r["employee_esi"],2),emp_id,*period))
        self.refresh_payroll()

    def export_payslip(self):
        sel=self.pay_tree.selection()
        if not sel: messagebox.showwarning("Select","Select a payroll row first.");return
        emp_id=self.pay_tree.item(sel[0],"values")[0]
        year,month=int(self.p_year.get()),int(self.p_month.get())
        with db() as c:
            r=c.execute("""SELECT p.*,e.name,e.department,e.designation,e.doj,e.bank_account,e.ifsc
                FROM payroll p JOIN employees e ON e.emp_id=p.emp_id
                WHERE p.emp_id=? AND p.year=? AND p.month=?""",(emp_id,year,month)).fetchone()
        if not r: messagebox.showerror("Not found","Payroll row not found.");return
        path=filedialog.asksaveasfilename(defaultextension=".html",initialfile=f"Payslip_{emp_id}_{year}_{month:02d}.html",
                                           filetypes=[("HTML payslip","*.html")])
        if not path:return
        html=f"""<!doctype html><html><head><meta charset="utf-8"><title>Payslip</title>
        <style>@page{{size:A4;margin:15mm}}body{{font-family:Arial;margin:40px;color:#17263b;max-width:800px}}h1{{color:#14243A}}
        table{{border-collapse:collapse;width:100%;margin-top:24px}}td,th{{border:1px solid #ccd5df;padding:12px;text-align:left}}
        .muted{{color:#667}}</style></head><body><h1>FinValue HR & Payroll</h1><h2>Salary Slip - {month:02d}/{year}</h2>
        <p><b>Employee:</b> {r['name']} &nbsp; <b>ID:</b> {r['emp_id']}</p>
        <p><b>Department:</b> {r['department'] or ''} &nbsp; <b>Designation:</b> {r['designation'] or ''}</p>
        <p><b>Date of Joining:</b> {r['doj'] or 'Not entered'}</p>
        <table><tr><th>Payable days</th><td>{r['payable_days']} / {r['calendar_days']}</td></tr>
        <tr><th>Gross payable</th><td>INR {r['gross']:.2f}</td></tr>
        <tr><th>Employee PF</th><td>INR {r['employee_pf']:.2f}</td></tr>
        <tr><th>Employee ESIC</th><td>INR {r['employee_esi']:.2f}</td></tr>
        <tr><th>Other approved deductions</th><td>INR {r['deductions']:.2f}</td></tr>
        <tr><th>Net payable</th><td><b>INR {r['net']:.2f}</b></td></tr>
        <tr><th>Employer PF</th><td>INR {r['employer_pf']:.2f}</td></tr>
        <tr><th>Employer ESIC</th><td>INR {r['employer_esi']:.2f}</td></tr></table>
        <p class="muted">Illustrative assumptions only. Verify applicable statutory rules and wage definitions before payment.</p>
        </body></html>"""
        with open(path,"w",encoding="utf-8") as f:f.write(html)
        import webbrowser
        webbrowser.open("file://" + os.path.abspath(path))
        messagebox.showinfo("Payslip ready",f"Individual payslip saved and opened:\n{path}\nIn the browser press Ctrl+P and choose Save as PDF or Print.")

    def backup(self):
        if not os.path.exists(DB_PATH):
            messagebox.showinfo("Backup","No database exists yet.");return
        dest=filedialog.asksaveasfilename(defaultextension=".db",initialfile=f"FinValue_Backup_{date.today().isoformat()}.db",
                                         filetypes=[("SQLite database","*.db")])
        if dest:
            shutil.copy2(DB_PATH,dest)
            messagebox.showinfo("Backup complete","Database backup saved.")

    def refresh_all(self):
        self.refresh_employees(); self.refresh_attendance(); self.refresh_payroll(); self.refresh_employee_choices()

    def refresh_employees(self):
        for i in self.employee_tree.get_children():self.employee_tree.delete(i)
        with db() as c: rows=c.execute("SELECT * FROM employees ORDER BY emp_id").fetchall()
        for r in rows:self.employee_tree.insert("","end",values=(r["emp_id"],r["name"],r["department"],r["designation"],
            f"{r['monthly_gross']:.2f}","Active" if r["active"] else "Inactive"))

    def refresh_employee_choices(self):
        with db() as c: rows=c.execute("SELECT emp_id,name FROM employees WHERE active=1 ORDER BY emp_id").fetchall()
        self.a_emp["values"]=[f"{r['emp_id']} | {r['name']}" for r in rows]
        if rows and not self.a_emp.get():self.a_emp.current(0)

    def refresh_attendance(self):
        for i in self.att_tree.get_children():self.att_tree.delete(i)
        with db() as c: rows=c.execute("""SELECT a.work_date,a.emp_id,e.name,a.status FROM attendance a
            JOIN employees e ON e.emp_id=a.emp_id ORDER BY a.work_date DESC,a.emp_id LIMIT 300""").fetchall()
        for r in rows:self.att_tree.insert("","end",values=(r["work_date"],r["emp_id"],r["name"],r["status"]))

    def refresh_payroll(self):
        for i in self.pay_tree.get_children():self.pay_tree.delete(i)
        try: year,month=int(self.p_year.get()),int(self.p_month.get())
        except ValueError:return
        with db() as c: rows=c.execute("""SELECT p.emp_id,e.name,p.payable_days,p.gross,p.deductions,p.net
            FROM payroll p JOIN employees e ON e.emp_id=p.emp_id
            WHERE p.year=? AND p.month=? ORDER BY p.emp_id""",(year,month)).fetchall()
        for r in rows:self.pay_tree.insert("","end",values=(r["emp_id"],r["name"],r["payable_days"],
            f"{r['gross']:.2f}",f"{r['employee_pf']:.2f}",f"{r['employee_esi']:.2f}",
            f"{r['deductions']:.2f}",f"{r['net']:.2f}",f"{r['employer_pf']:.2f}",f"{r['employer_esi']:.2f}"))
        with db() as conn:
            summary=conn.execute("SELECT COUNT(*) eligible,COALESCE(SUM(employee_esi),0) emp,COALESCE(SUM(employer_esi),0) empr FROM payroll p JOIN employees e ON e.emp_id=p.emp_id WHERE p.year=? AND p.month=? AND e.monthly_gross<=21000",(year,month)).fetchone()
            active=conn.execute("SELECT COUNT(*) FROM employees WHERE active=1").fetchone()[0]
        self.esi_summary.config(text=f"ESIC eligible: {summary['eligible']} | Not eligible: {active-summary['eligible']} | Employee ESIC: ₹{summary['emp']:.2f} | Employer ESIC: ₹{summary['empr']:.2f}")
        self.refresh_monthly_attendance()

def simpledialog_prompt(parent,title,prompt,initial):
    import tkinter.simpledialog as sd
    return sd.askstring(title,prompt,initialvalue=initial,parent=parent)

if __name__ == "__main__":
    PayrollApp().mainloop()
