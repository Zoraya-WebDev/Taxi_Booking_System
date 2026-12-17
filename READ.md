<div align="center">

# $\color{#3421B0}\textsf{Street Wise Taxi App â€” Taxi Booking System (TBS)}$ ðŸš–

**A Centralized, Role-Based Desktop Reservation, Dispatch & Fleet Management System for Trinidad and Tobago** ðŸ‡¹ðŸ‡¹

![Python](https://img.shields.io/badge/Python-3.13.15-3776AB?style=for-the-badge&logo=python&logoColor=white)
![GUI](https://img.shields.io/badge/GUI-CustomTkinter_5.2.0-3421B0?style=for-the-badge)
![Database](https://img.shields.io/badge/Database-SQLite3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Architecture](https://img.shields.io/badge/Architecture-Strict_MVC-4132CD?style=for-the-badge)
![Tests](https://img.shields.io/badge/Tests-unittest_(In--Memory_SQLite)-16A34A?style=for-the-badge)

[Setup Instructions](#-step-by-step-setup--installation) â€¢ [Usage & Credentials](#-usage--default-credentials) â€¢ [Architecture](#-architecture--engineering) â€¢ [Database Schema](#-relational-database-schema) â€¢ [Role Workflows & UI](#-role-based-workflows--ui-walkthrough) â€¢ [Testing](#-automated-testing)

</div>

---

## ðŸ“‹ $\color{#3421B0}\textsf{Executive Overview}$

The **Street Wise Taxi App (Taxi Booking System)** is a desktop application engineered with **Python 3.13.15**, **Tkinter**, **CustomTkinter**, and **SQLite3** to modernize taxi reservations, fare estimation, and fleet dispatch across **Trinidad and Tobago**. Built using an **Iterative Software Development Lifecycle (SDLC)** and a strict **Modelâ€“Viewâ€“Controller (MVC)** architecture, the system eliminates scheduling conflicts, enforces regional tariff rules across **93 active location hubs**, and maintains an immutable governance audit trail.

> [!NOTE]
> **Regional Coverage & Tariff Scope:** Supports **93 pre-seeded pickup and drop-off hubs** spanning Trinidad ($\color{#0000FF}\textsf{Zones 1â€“6}$) and Tobago ($\color{#0000FF}\textsf{Zone 7}$), complete with automated intra-island boundary validation and **TT\$** zone-based fare calculation.

---

## ðŸ”„ $\color{#3421B0}\textsf{Step-by-Step Setup \& Installation}$

Follow the steps below to configure, install, and launch the **Street Wise Taxi App** locally.

### Step 1: Verify System Prerequisites
* **Python `3.13.15`** (or Python `3.13+`) installed with both `python` and `pip` added to your system `PATH`.
  Verify your installation in a terminal:
  ```bash
  python --version
  pip --version
  ```
* **Operating System:** Windows 10/11 recommended (enables native per-monitor DPI scaling via `ctypes` `SetProcessDpiAwareness(1)`), though compatible with macOS and Linux.
* **IDE (Optional):** **Visual Studio Code** with the **Python** (`ms-python.python`) and **SQLite Viewer** (`qwtel.sqlite-viewer`) extensions.

### Step 2: Clone or Download the Project
Clone the repository using Git, or extract the downloaded project ZIP folder, then navigate into the root `Taxi_Booking_System` directory:
```bash
git clone <your-repository-url>
cd Taxi_Booking_System
```

### Step 3: Create a Python Virtual Environment (`.venv`)
Create an isolated virtual environment inside the project root so third-party UI libraries do not conflict with global Python packages:
```bash
python -m venv .venv
```

### Step 4: Activate the Virtual Environment
Activate `.venv` according to your operating system and terminal:

* **Windows (Command Prompt):**
  ```cmd
  .venv\Scripts\activate.bat
  ```
* **Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
  *(If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once, then re-run the activation command.)*
* **macOS / Linux (Bash / Zsh):**
  ```bash
  source .venv/bin/activate
  ```
Once active, your terminal prompt will display `(.venv)`.

### Step 5: Install Required Dependencies (`requirements.txt`)
With the virtual environment active, upgrade `pip` (optional) and install the third-party dependencies listed in `requirements.txt` (`customtkinter==5.2.0` and `Pillow==10.0.0`):
```bash
pip install -r requirements.txt
```
*(Alternatively, install directly via `pip install customtkinter==5.2.0 Pillow==10.0.0`.)*

> [!TIP]
> **Built-in Standard Libraries:** Core modules including `tkinter`, `sqlite3`, `logging`, `json`, `csv`, `ctypes`, and `unittest` are bundled directly with **Python 3.13.15** and require no separate `pip` installation.

### Step 6: Launch the Application & Verify First-Run Setup
Run the entry point from the project root directory:
```bash
python main.py
```
**What happens automatically on first launch:**
1. **Logging Initialization:** `main.py` reads `logger_config.json` and creates a rotating runtime log file (`app.log`).
2. **Database Creation:** `DatabaseConnection` creates the `data/` directory and initializes `data/taxi_booking.db` with `PRAGMA foreign_keys = ON`.
3. **Schema & Seed Population:** `DatabaseSchemaManager` builds all **6 relational tables** and **7 performance indexes**, then idempotently seeds **9 user accounts** and **93 Trinidad & Tobago location hubs**.
4. **GUI Launch:** `TaxiBookingApp` opens the **LoginView** window ready for authentication or customer self-registration.

---

## ðŸ–¥ï¸ $\color{#3421B0}\textsf{Usage \& Default Credentials}$

### Pre-Seeded Test Accounts
Sign in using any of the default accounts automatically seeded into `data/taxi_booking.db` on first startup:

| Role | Full Name | Email | Password | Vehicle / Profile Metadata |
| :--- | :--- | :--- | :--- | :--- |
| **Administrator** | System Dispatcher | `admin@tbs.tt` | `admin123` | Port of Spain |
| **Customer** | Alicia Ramnarine | `alicia.cust@tbs.tt` | `cust123` | National ID: `19960412008` |
| **Driver** | Devon Maharaj | `devon.driver@tbs.tt` | `driver123` | Toyota Corolla (`PCD 1234`) |
| **Driver** | Keron Baptiste | `keron.driver@tbs.tt` | `driver124` | Nissan AD Wagon (`PBG 5678`) |
| **Driver** | Marcus Ali | `marcus.driver@tbs.tt` | `driver125` | Nissan Tiida (`HDE 2109`) |
| **Driver** | Cassidy Faith Baksh | `cassidy.driver@tbs.tt` | `driver126` | Hyundai Elantra (`HDP 4482`) |
| **Driver** | Meghan Sawyer | `meghan.driver@tbs.tt` | `driver127` | Toyota Hilux (`HBT 1947`) |
| **Driver** | Timothy Mohammed | `timothy.driver@tbs.tt` | `driver128` | Kia Cerato (`HCK 6129`) |
| **Driver** | Suresh Pierre | `suresh.driver@tbs.tt` | `driver129` | Nissan Note (`HDB 5023`) â€” Tobago |

> [!WARNING]
> **Academic & Development Environment Notice:** The seeded credentials above are provided strictly for local demonstration and automated testing.

---

## ðŸ—ƒï¸ $\color{#3421B0}\textsf{Architecture \& Engineering}$

The codebase strictly decouples presentation, business rules, and relational data access so each layer can be independently tested, maintained, and extended.

### MVC Data Flow
```text
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚                    PRESENTATION LAYER (App & Views)                     â”‚
â”‚  TaxiBookingApp â€¢ LoginView â€¢ CustomerDashboard â€¢ DriverDashboard â€¢ Adminâ”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
                                     â”‚ User Actions & Events
                                     â–¼
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚                BUSINESS LOGIC & RBAC LAYER (Controllers)                â”‚
â”‚   AuthController â€¢ CustomerController â€¢ DriverController â€¢ AdminControllerâ”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
                   â”‚ Parameterized CRUD                â”‚ Shared Services
                   â–¼                                   â–¼
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â” â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚   DATA ACCESS LAYER (Models)         â”‚ â”‚ INFRASTRUCTURE & UTILITIES     â”‚
â”‚ User â€¢ Customer â€¢ Driver â€¢ Location  â”‚ â”‚ SessionManager â€¢ Validators    â”‚
â”‚ Booking â€¢ Report                     â”‚ â”‚ FareCalculator â€¢ ReportExporterâ”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜ â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
                   â”‚ SQLite3 Transactions (PRAGMA foreign_keys = ON)
                   â–¼
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚                 RELATIONAL PERSISTENCE (data/taxi_booking.db)           â”‚
â”‚       DatabaseConnection â€¢ DatabaseSchemaManager (6 Tables, 7 Indexes)  â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

### UML Class Architecture
![Taxi Booking System UML Class Diagram](docs/class_diagram.png)

### Layer Responsibilities
* **Application Entry & Configuration ($\color{#0000FF}\textsf{main.py}$, $\color{#0000FF}\textsf{config.py}$):** Configures Windows per-monitor DPI awareness (`ctypes`), initializes rotating file logging ($\color{#0000FF}\textsf{logger\_config.json}$ $\rightarrow$ $\color{#0000FF}\textsf{app.log}$), bootstraps the database, and launches the centralized view router ($\color{#0000FF}\textsf{TaxiBookingApp}$).
* **Database Layer ($\color{#0000FF}\textsf{database/}$):** $\color{#0000FF}\textsf{DatabaseConnection}$ manages SQLite connections with enforced foreign keys ($\color{#0000FF}\textsf{PRAGMA foreign\_keys = ON}$), while $\color{#0000FF}\textsf{DatabaseSchemaManager}$ executes DDL creation and idempotent seed population into $\color{#0000FF}\textsf{data/taxi\_booking.db}$.
* **Model Layer ($\color{#0000FF}\textsf{models/}$):** Six (6) domain models ($\color{#0000FF}\textsf{UserModel}$, $\color{#0000FF}\textsf{CustomerModel}$, $\color{#0000FF}\textsf{DriverModel}$, $\color{#0000FF}\textsf{LocationModel}$, $\color{#0000FF}\textsf{BookingModel}$, $\color{#0000FF}\textsf{ReportModel}$) encapsulate parameterized SQLite queries against SQL injection.
* **Controller Layer ($\color{#0000FF}\textsf{controllers/}$):** Enforces Role-Based Access Control (RBAC), coordinates $\color{#0000FF}\textsf{SessionManager}$ state transitions, validates inputs, and prevents overlapping driver schedules.
* **View Layer ($\color{#0000FF}\textsf{views/}$):** Renders responsive CustomTkinter interfaces ($\color{#0000FF}\textsf{LoginView}$, $\color{#0000FF}\textsf{CustomerDashboard}$, $\color{#0000FF}\textsf{DriverDashboard}$, $\color{#0000FF}\textsf{AdminDashboard}$) with Pillow branding assets.
* **Utilities ($\color{#0000FF}\textsf{utils/}$):** Provides regex and business-rule validation ($\color{#0000FF}\textsf{Validators}$), dynamic tariff computation ($\color{#0000FF}\textsf{FareCalculator}$), custom search/table widgets ($\color{#0000FF}\textsf{SearchableLocationBox}$, $\color{#0000FF}\textsf{StyleTreeview}$), session state ($\color{#0000FF}\textsf{SessionManager}$), and RFC-4180 CSV exports ($\color{#0000FF}\textsf{ReportExporter}$).

---

## ðŸ—„ï¸ $\color{#3421B0}\textsf{Relational Database Schema}$

$\color{#0000FF}\textsf{DatabaseSchemaManager}$ initializes **6 normalized SQLite3 tables** and **7 composite performance indexes** with strict `CHECK` constraints and referential integrity rules:

| Table | Primary & Foreign Keys | Integrity Rules & Constraints |
| :--- | :--- | :--- |
| **`users`** | `PK: user_id` | Unique `email`; `role IN ('Administrator', 'Driver', 'Customer')`; `is_active IN (0, 1)`. |
| **`customers`** | `PK: customer_id`, `FK: user_id` $\rightarrow$ `users(user_id)` | 1:1 passenger profile (`ON DELETE CASCADE`); Unique `national_id`. |
| **`drivers`** | `PK: driver_id`, `FK: user_id` $\rightarrow$ `users(user_id)` | 1:1 fleet profile (`ON DELETE CASCADE`); Unique `license_plate` & `license_number`. |
| **`locations`** | `PK: location_id` | Unique hub `name`; `zone >= 1`; `is_active IN (0, 1)`; stores `city_town`, `street`, and `area_code`. |
| **`bookings`** | `PK: booking_id`, `FK: customer_id`, `driver_id`, `pickup_location_id`, `dropoff_location_id` | `ON DELETE RESTRICT`; enforces `pickup_location_id <> dropoff_location_id`, `end_time > start_time`, `fare >= 0`, valid lifecycle `status`, and `payment_method` / `payment_status`. |
| **`audit_logs`** | `PK: log_id`, `FK: actor_user_id` $\rightarrow$ `users(user_id)` | Immutable governance trail (`ON DELETE SET NULL`) recording `timestamp`, `actor_role`, `action_type`, `target_entity`, and `details`. |

---

## ðŸŒŸ $\color{#3421B0}\textsf{Role-Based Workflows \& UI Walkthrough}$

The system implements **15 core use cases (`UC-01` â€“ `UC-15`)** segmented across three authenticated user roles.

![Taxi Booking System Use Case Diagram](docs/use_case_diagram.png)

> **Tip:** Interface screenshots below are scaled to `600Ã—432` for clean documentation layout. Click any image to inspect it at full resolution.

### ðŸ‘¨â€ðŸ’¼ $\color{#4132CD}\textsf{1. Customer Workspace (CustomerDashboard)}$

* **Self-Registration (`UC-01`):** Prospective passengers self-register via a validated modal form capturing full name, email address, password (minimum 6 characters), phone number, residential address, and National ID ($\color{#0000FF}\textsf{Validators}$).

<img width="600" height="432" alt="Self-Registration Modal" src="https://github.com/user-attachments/assets/177ad7ad-c30f-498e-a24d-c12dbda0b8bf" />

* **Taxi Reservation & Live Fare Preview (`UC-03`, `UC-04`):** Passengers filter hubs by **Zone â†’ City/Town â†’ Street** or type-ahead search, select trip date, time window, and payment method ($\color{#0000FF}\textsf{Cash}$, $\color{#0000FF}\textsf{Card}$, $\color{#0000FF}\textsf{Debit Card}$, $\color{#0000FF}\textsf{Credit Card}$, or $\color{#0000FF}\textsf{Bank Transfer}$), and preview the calculated **TT\$** zone fare and fleet availability before confirming.

<img width="600" height="432" alt="Book a Taxi - Customer" src="https://github.com/user-attachments/assets/6fb13a27-2c39-4b29-8cce-d0fbbe569b6b" />

<img width="600" height="432" alt="Book a Taxi for Booking #4 - Customer" src="https://github.com/user-attachments/assets/c8ade932-04ac-46f7-86f1-dd550391e835" />

* **Booking History & Cancellation (`UC-05`, `UC-06`):** Customers monitor real-time trip states ($\color{#0000FF}\textsf{Pending}$, $\color{#0000FF}\textsf{Assigned}$, $\color{#0000FF}\textsf{In-Progress}$, $\color{#0000FF}\textsf{Completed}$, $\color{#0000FF}\textsf{Cancelled}$), inspect assigned driver details, and cancel upcoming rides with a mandatory cancellation reason.

<img width="600" height="432" alt="My Trips History" src="https://github.com/user-attachments/assets/16818816-8e5b-4e74-b33c-10e3a9089b61" />

---

### ðŸš• $\color{#4132CD}\textsf{2. Driver Workspace (DriverDashboard)}$

* **Role-Based Authentication (`UC-02`):** Drivers sign in via $\color{#0000FF}\textsf{LoginView}$; $\color{#0000FF}\textsf{SessionManager}$ verifies active account status and routes directly to the driver's operational console.

<img width="600" height="432" alt="Login Driver Devon Maharaj" src="https://github.com/user-attachments/assets/b0b1329a-57a4-4a11-b748-7847481c1951" />

* **Active Schedule, Trip Execution & Payment Settlement (`UC-07`, `UC-08`, `UC-09`, `UC-10`):** Drivers view assigned trips with vehicle/permit metadata, start rides, transition trips to $\color{#0000FF}\textsf{Completed}$, confirm **Cash** or **Local Bank POS (LINX Debit / Visa / Mastercard)** payments, or report last-minute cancellations.

<img width="600" height="432" alt="Mark Trip as Completed" src="https://github.com/user-attachments/assets/6e69a2ec-145d-4be6-b705-583e25b862b6" />

<img width="600" height="432" alt="Confirm Cash Payment" src="https://github.com/user-attachments/assets/c6b49329-8c7f-409a-ae33-63189f1e0bed" />

* **Completed Trip Log & Fare Totals:** Tracks completed trips alongside cumulative confirmed **TT\$** fares collected.

<img width="600" height="432" alt="Trip History for Driver" src="https://github.com/user-attachments/assets/c0bf5dfe-8ec2-4ac7-a455-bdb8f2ef9ad9" />

---

### ðŸ‘¨ðŸ»â€ðŸ’» $\color{#4132CD}\textsf{3. Administrator Workspace (AdminDashboard)}$

* **Operations Overview:** Real-time executive KPIs displaying monthly collected revenue (**TT\$**), pending dispatch queue counts, active fleet size, and total monthly bookings.

<img width="600" height="432" alt="Admin Dashboard - Overview Tab" src="https://github.com/user-attachments/assets/227dc57c-82b6-4171-a4e7-fc98d616581c" />

* **Multi-Role User & Fleet Management (`UC-11`):** Register Customer, Driver (vehicle model, license plate, permit number), or Administrator accounts, and toggle active or suspended user status.

<img width="600" height="432" alt="User and Fleet Tab for AdminDashboard" src="https://github.com/user-attachments/assets/c6c543da-9b67-4a0a-b605-0adaca3d00b0" />

* **Conflict-Free Dispatch Console (`UC-13`, `UC-14`):** Assign available drivers to pending reservations or create new administrative bookings while enforcing a **15-minute turnaround buffer** ($\color{#0000FF}\textsf{BUFFER\_MINUTES = 15}$) to prevent overlapping driver assignments.

<img width="600" height="432" alt="Dispatch Tab Admin Dashboard" src="https://github.com/user-attachments/assets/79a21a25-74f4-4d2d-854d-5d0083eb9451" />

<img width="600" height="432" alt="Admin Assigned Driver to a Booking with Pending Status" src="https://github.com/user-attachments/assets/3f943fd4-6ef7-476c-aac9-4c782ef55819" />

<img width="600" height="432" alt="New Booking Modal" src="https://github.com/user-attachments/assets/4738ae0e-71f1-43d3-b38d-ecbf8246b54e" />

* **Tariff Zones, Governance Audit & CSV Reports (`UC-12`, `UC-15`):** Manage active location hubs and zone classifications, inspect immutable security audit logs, and export monthly operational reports to UTF-8 CSV.

<img width="600" height="432" alt="Reports Tab for Administrator" src="https://github.com/user-attachments/assets/2b8d639b-b230-4c5e-8c39-f59d8a5702ed" />

---

## âš™ï¸ $\color{#3421B0}\textsf{Key Engineering \& Algorithmic Highlights}$

1. **7Ã—7 Tariff Pricing & Intra-Island Boundary Validation ($\color{#0000FF}\textsf{FareCalculator}$):**
   Computes dynamic **TT\$** fares across Trinidad (Zones 1â€“6) and Tobago (Zone 7), applying same-area reductions, remote hub surcharges, and strict boundary rules prohibiting cross-sea ground taxi bookings between Trinidad and Tobago.
2. **Interval-Intersection Conflict Detection ($\color{#0000FF}\textsf{BookingModel}$):**
   Pads every candidate trip window `[start_time, end_time]` by $\color{#0000FF}\textsf{BUFFER\_MINUTES = 15}$ on both boundaries and evaluates strict interval overlap against existing active bookings (`Pending`, `Assigned`, `In-Progress`) to guarantee conflict-free fleet dispatch.
3. **Dual-Mode Cascading & Type-Ahead Location Widget ($\color{#0000FF}\textsf{SearchableLocationBox}$):**
   Synchronizes hierarchical `Zone -> City/Town -> Street` dropdowns with instant substring search across all 93 seeded hubs.
4. **Immutable Governance Trail & RFC-4180 Exports ($\color{#0000FF}\textsf{ReportModel}$, $\color{#0000FF}\textsf{ReportExporter}$):**
   Records every authentication, booking, dispatch, cancellation, and administrative modification in $\color{#0000FF}\textsf{audit\_logs}$ and exports cleanly escaped monthly reports to UTF-8 CSV.

---

## ðŸ› ï¸ $\color{#3421B0}\textsf{Technical Stack}$

| Layer / Category | Technology / Package | Source | Role in System |
| :--- | :--- | :--- | :--- |
| **IDE & Tooling** | Visual Studio Code | Development Environment | Code authoring, integrated terminal, debugging, and test execution |
| **Core Language** | Python `3.13.15` | Core Runtime | Application runtime and strict MVC architecture |
| **Base GUI** | `tkinter` | Python Standard Library | Root window management, native dialogs, and event loop |
| **Modern UI** | `customtkinter` `5.2.0` | `requirements.txt` | Dark-mode widgets, cards, segmented tabs, and custom styling |
| **Imaging** | `Pillow` `10.0.0` | `requirements.txt` | Rendering and scaling branding graphics (`tbs_login.jpg`) |
| **Database** | `sqlite3` | Python Standard Library | Embedded relational database with `PRAGMA foreign_keys = ON` |
| **DB Inspection** | SQLite Viewer | VS Code Extension | Live inspection of tables, indexes, and records in `data/taxi_booking.db` |
| **Logging & Config** | `logging` / `json` | Python Standard Library | Rotating file logging (`app.log`) configured via `logger_config.json` |
| **Automated Testing** | `unittest` | Python Standard Library | Automated unit and end-to-end workflow test suite |

---

## ðŸ§ª $\color{#3421B0}\textsf{Automated Testing}$

The test suite uses Python's built-in `unittest` framework backed by isolated **in-memory SQLite databases (`:memory:`)** with `PRAGMA foreign_keys = ON`, ensuring zero side effects on production data.

Run all tests from the root directory:
```bash
python -m unittest discover -s tests -v
```

Or run the end-to-end booking workflow suite directly:
```bash
python -m unittest tests/test_booking_workflows.py -v
```

### Verified Test Coverage (`TestBookingWorkflows`)
* **`TC-001` â€” Customer Booking Creation:** Validates end-to-end reservation creation, fare persistence, and `Pending` initial status.
* **`TC-002A / TC-002B / TC-002C` â€” Role-Based Cancellations:** Verifies Customer, Driver, and Administrator cancellation workflows, status transitions to `Cancelled`, and required reason auditing.
* **`TC-003` â€” Driver Dispatch Assignment:** Confirms valid driver assignment updates booking status from `Pending` to `Assigned`.
* **`TC-004` â€” Schedule Overlap & Buffer Enforcement:** Verifies that overlapping reservations or assignments within the **15-minute turnaround buffer** are blocked.

---

## ðŸ“‚ $\color{#3421B0}\textsf{Repository Structure}$

```text
Taxi_Booking_System/
â”œâ”€â”€ main.py                      # Entry point: logging, DB initialization, view router (TaxiBookingApp)
â”œâ”€â”€ config.py                    # Centralized application constants and configuration paths
â”œâ”€â”€ logger_config.json           # Rotating file and console logging rules
â”œâ”€â”€ app.log                      # Auto-generated runtime log file
â”œâ”€â”€ requirements.txt             # External dependencies (customtkinter==5.2.0, Pillow==10.0.0)
â”‚
â”œâ”€â”€ data/
â”‚   â””â”€â”€ taxi_booking.db          # Auto-generated SQLite3 relational database
â”‚
â”œâ”€â”€ docs/
â”‚   â”œâ”€â”€ use_case_diagram.png     # UML Use Case Diagram (UC-01 â€“ UC-15)
â”‚   â””â”€â”€ class_diagram.png        # UML MVC Class Architecture Diagram
â”‚
â”œâ”€â”€ database/
â”‚   â”œâ”€â”€ db_connection.py         # SQLite3 connection manager with PRAGMA enforcement (DatabaseConnection)
â”‚   â””â”€â”€ schema.py                # DDL schema creation, 7 indexes, and idempotent seed data (DatabaseSchemaManager)
â”‚
â”œâ”€â”€ models/
â”‚   â”œâ”€â”€ user.py                  # User authentication and account queries (UserModel)
â”‚   â”œâ”€â”€ customer.py              # Customer profile CRUD operations (CustomerModel)
â”‚   â”œâ”€â”€ driver.py                # Driver fleet and license CRUD operations (DriverModel)
â”‚   â”œâ”€â”€ booking.py               # Booking CRUD, status transitions, and conflict checks (BookingModel)
â”‚   â”œâ”€â”€ location.py              # Trinidad & Tobago hubs and tariff zones (LocationModel)
â”‚   â””â”€â”€ report.py                # Operational KPIs, revenue analytics, and audit logs (ReportModel)
â”‚
â”œâ”€â”€ controllers/
â”‚   â”œâ”€â”€ auth_controller.py       # Login, logout, and customer registration (AuthController)
â”‚   â”œâ”€â”€ admin_controller.py      # User/fleet management, dispatch, locations, and reports (AdminController)
â”‚   â”œâ”€â”€ customer_controller.py   # Fare previews, trip bookings, and cancellations (CustomerController)
â”‚   â””â”€â”€ driver_controller.py     # Assigned trips, completion, payment confirmation, cancellations (DriverController)
â”‚
â”œâ”€â”€ views/
â”‚   â”œâ”€â”€ login_view.py            # Authentication and self-registration modal (LoginView)
â”‚   â”œâ”€â”€ admin_dashboard.py       # Administrator multi-tab console (AdminDashboard)
â”‚   â”œâ”€â”€ customer_dashboard.py    # Customer booking and trip history workspace (CustomerDashboard)
â”‚   â””â”€â”€ driver_dashboard.py      # Driver active schedule and trip log workspace (DriverDashboard)
â”‚
â”œâ”€â”€ utils/
â”‚   â”œâ”€â”€ validators.py            # Input, email, phone, National ID, and date/time validation (Validators)
â”‚   â”œâ”€â”€ fare_calculator.py       # 7x7 zone tariff matrix and intra-island boundary checks (FareCalculator)
â”‚   â”œâ”€â”€ report_exporter.py       # RFC-4180 compliant UTF-8 CSV report generator (ReportExporter)
â”‚   â””â”€â”€ session.py               # Active user session and RBAC state manager (SessionManager)
â”‚
â””â”€â”€ tests/
    â””â”€â”€ test_booking_workflows.py # Automated unittest suite for end-to-end booking and dispatch workflows
```
