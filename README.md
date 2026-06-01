# Smart Campus Information System

A full-stack, modular Flask web application that integrates 8 distinct college Python Lab modules into a single, cohesive campus administration portal. Engineered using Flask, SQLite, Pandas, NumPy, and Matplotlib.

---

## 🚀 Key Features & Integrated Modules

1. **Student Registration & Grade Evaluation**: Handles student registration and automatically evaluates letter grades (`A` to `F`) and custom qualitative remarks based on raw numeric marks.
2. **Course Enrollment & Credits Load Validation**: Creates courses and maps enrollments. Enforces strict academic rules: maximum **5 courses** or **16 credits** load per student.
3. **Student Records Directory & Event Analysis**: Classic CRUD database controls (Edit/Delete). Includes a **Set Theory Analyzer** evaluating Venn-style relationships (Union `∪`, Intersection `∩`, Difference `A - B`, Symmetric Diff `Δ`) across campus club registries.
4. **Alphanumeric ID Search & Sort Engine**: Runs Bubble Sort and Selection Sort, and Linear and Binary Search algorithms. Includes an inline **Execution Console** displaying step-by-step variables, array changes, comparisons, and runtimes in milliseconds.
5. **Campus Billing & Fee Calculator**: Dynamically sums tuition, housing, and transit invoices on keypress (using reactive client-side JavaScript) and persists records in SQLite.
6. **Academic Flat-File Archiver**: Dumps database records into structured text logs (`academic_records.txt`), lets users view them inside a custom raw-text in-browser console, and generates customized printable report cards (`report_ID.txt`).
7. **System Directory Scanner & Exceptions Lab**: Scans workspace folders and recursively renders tree nodes. Implements custom Python exceptions:
   * `DirectoryNotFoundError` (for missing folders)
   * `EmptyDirectoryError` (for empty directories)
   * `RestrictedPathError` (security guardrail blocking access outside the workspace).
8. **Performance Statistics & Analytics Dashboard**: Uploads student CSV rosters, loads them using **Pandas**, calculates subject mean/median/std using **NumPy**, and outputs base64-encoded **Matplotlib** bar and histogram graphics directly inside the page.

---

## 🛠️ Tech Stack
* **Backend**: Python 3, Flask
* **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons
* **Database**: SQLite3
* **Data Science Libraries**: Pandas, NumPy, Matplotlib

---

## 📁 Directory Structure
```
smart-campus-system/
│
├── app.py                      # Flask main server application entrypoint
├── requirements.txt            # Python packages list
├── database.db                 # SQLite database (auto-generated on startup)
├── README.md                   # Setup and usage guide
│
├── modules/                    # Submodules and backend logic
│   ├── __init__.py
│   ├── database.py             # SQLite helper and auto-initializer
│   ├── registration/           # Module 1: Registration and grade limits
│   ├── enrollment/             # Module 2: Course credits constraints
│   ├── records/                # Module 3: Database CRUD and Set Theory
│   ├── sorting_searching/      # Module 4: Bubble/Selection sorts, Linear/Binary searches
│   ├── fees/                   # Module 5: Tuition/Hostel invoice sum
│   ├── file_handling/          # Module 6: Record backups and report generator
│   ├── directory_scan/         # Module 7: Directory trees and custom exceptions
│   └── analytics/              # Module 8: Pandas/NumPy stats and Matplotlib graphics
│
├── templates/                  # Frontend templates
│   ├── base.html               # Master structure layout
│   ├── landing.html            # Intro cover page
│   ├── dashboard.html          # Stats cards and recent logs
│   ├── registration.html       # Forms layout
│   ├── enrollment.html
│   ├── records.html
│   ├── sorting_searching.html
│   ├── fees.html
│   ├── file_handling.html
│   ├── directory_scan.html
│   └── analytics.html
│
├── static/                     # Shared static files
│   ├── css/
│   │   └── style.css           # Custom stylesheets (Dark & Light tokens)
│   └── js/
│       └── main.js             # Collapsible sidebars, sums and validations
│
├── uploads/                    # Folder storing uploaded grade CSVs
└── reports/                    # Folder storing database logs and report cards
```

---

## 💻 Installation & Setup Instructions

### 1. Prerequisites
Make sure you have **Python 3.8+** installed on your system.

### 2. Clone/Navigate to Workspace
Ensure you are running commands inside the project root folder:
```bash
cd "c:\Users\HP\OneDrive\文档\shrium8codeum"
```

### 3. Setup Virtual Environment (Recommended)
Create and activate a virtual environment:
```bash
# Create virtual environment
python -m venv venv

# Activate on Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# Activate on Windows (CMD):
.\venv\Scripts\activate.bat
```

### 4. Install Dependencies
Install all library components listed in `requirements.txt`:
```bash
pip install -r requirements.txt
```

---

## 🏃 Running the Application

1. Startup the development server:
```bash
python app.py
```

2. Open your web browser and navigate to:
```
http://127.0.0.1:5000/
```

3. The database file `database.db` will automatically initialize on first launch, seeding a default course syllabus.
4. Go to **Statistics & Analytics** page to check out the default seeded CSV report card analytics (`sample_student_grades.csv`), or upload your own spreadsheet!
