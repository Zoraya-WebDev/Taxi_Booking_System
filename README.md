<div align="center">

# $\color{#3421B0}\textsf{Taxi Booking System (Street Wise Taxi App)}$  🚖 

** A Centralized, Role-Based Taxi Booking System Desktop Application for Trinidad and Tobago**

![Python](https://img.shields.io/badge/Python-3.13.15-3776AB?style=for-the-badge&logo=python&logoColor=white)
![GUI](https://img.shields.io/badge/GUI-CustomTkinter_5.2.0-3421B0?style=for-the-badge)
![Database](https://img.shields.io/badge/Database-SQLite3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Architecture](https://img.shields.io/badge/Architecture-Strict_MVC-4132CD?style=for-the-badge)
![Tests](https://img.shields.io/badge/Tests-unittest_(In--Memory_SQLite)-16A34A?style=for-the-badge)

[Setup Instructions](#-step-by-step-setup--installation) • [Usage & Credentials](#-usage--default-credentials) • [Architecture](#-architecture--engineering) • [DatabaseSchema](#-relational-database-schema) • [Role Workflows & U.I.](#-role-based-workflows--ui-walkthrough) • [Testing](#-automated-testing)
</div>

--

# $\color(#3421B0)\textsf{Executive Overview}$
The Street Wise Taxi App (Taxi Booking System)** is a desktop application engineered with **Python 3.13.15**, **Tkinter**, **CustomTkinter**, and **SQLite3**

> [!NOTE]
> **Regional Coverage & Tariff Scrope:** Supports **93 pre-seeded pickup and drop-off hubs** spanning Trinidad (Zone 1-7) and Tobago (Zone 7)

---

## 🔄 $\color(#3421B0)\textsf{Step-by-Step Setup \& Installation}$



##### Engineered for **Trinidad and Tobago** 🇹🇹 transit operations, the TBS automates taxi reservations, taxi driver allocation and dispatch administration 

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🗃️ $\color{#3421B0}\textsf{Architecture and Engineering}$ 
##### Developed using an **Iterative Software Development Lifecycle (SDLC)**, the TBS follows the **Model-View-Controller (MVC)** architectural pattern to strictly separate GUI rendering, business rules, and relational data persistence of the Street Wise Taxi App. This is so the program is easier to test, read, and maintain.

##### *Start up and Database ($\color{#0000FF}\textsf{'main.py'}$, $\color{#0000FF}\textsf{'database/'}$): ** Initializes structured logging, enforces (with $\color{#0000FF}\textsf{'PRAGMA foreign(underscore)keys=ON'}$ ) via $\color{#0000FF}\textsf{'DatabaseConnection'}$, and runs idempotent database seeding via $\color{#0000FF}\textsf{'DatabaseSchemaManager'}$, ($\color{#0000FF}\textsf{'data/taxibooking.db'}$ is auto-created at runtime.
##### *Model ($\color{#0000FF}\textsf{'models/'}$:**Six(6) model classes encapsulate parameterized SQLite CRUD queries across $\color{#0000FF}\textsf{users}$, $\color{#0000FF}\textsf{drivers}$, $\color{#0000FF}\textsf{bookings}$, $\color{#0000FF}\textsf{locations}$, and $\color{#0000FF}\textsf{reports}$.
##### *View ($\color{#0000FF}\textsf{'views/'}$): ** Built with Tkinter, CustomTkinter, and Pillow to abstract raw SQLite queries behind dedicated role-specific dashboards ($\color{#0000FF}\textsf{'LoginView'}$, $\color{#0000FF}\textsf{'CustomerDashboard'}$, $\color{#0000FF}\textsf{'DriverDashboard'}$, $\color{#0000FF}\textsf{'AdminDashboard'}$).
##### *Controller ($\color{#0000FF}\textsf{'controllers/'}$): ** Enforces Role-Based Access Control (RBAC), $\color{#0000FF}\textsf{'SessionManager'}$ workspace routing, plain passwords, and conflict-free driver dispatching.
#### *Utilities ($\color{#0000FF}\textsf{'utils/'}$): ** Reusable helper modules for input validation ($\color{#0000FF}\textsf{'Validators'}$), TTD fare calculations ($\color{#0000FF}\textsf{'FareCalculator'}$), custom UI widgets ($\color{#0000FF}\textsf{'SearchableLocationBox'}$, $\color{#0000FF}\textsf{'StyleTreeview'}$), CSV/TXT report exporting ($\color{#0000FF}\textsf{'ReportExporter'}$).

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🌟 $\color{#3421B0}\textsf{Key Features by User Role}$

##### Please note that the images below are not the true image sizes. Click the images which will allow you to view the images accurately.

### 👨‍💼 $\color{#4132CD}\textsf{Customer (Customer Dashboard)}$
##### * **Self-Registration: ** Register securely via a validation modal form capturing full name, address, phone number, email, and national identification number ($\color{#0000FF}\textsf{'Validators'}$).

<img width="600" height="432" alt="Self-Registration Modal" src="https://github.com/user-attachments/assets/177ad7ad-c30f-498e-a24d-c12dbda0b8bf" />

#####
##### **Taxi Booking: ** Select tariff zone, active pickup and drop-off locations across Trinidad and Tobago, trip date, timeframe, and payment method ($\color{#0000FF}\textsf{'Cash'}$, $\color{#0000FF}\textsf{'Debit Card'}$, or $\color{#0000FF}\textsf{'Credit Card'}$). Before confirmation, ($\color{#0000FF}\textsf{'FareCalculator'}$) computes a TTD zone-based fare estimate, enforces intra-island boundaries, and verifies slot availability.

<img width="600" height="432" alt="Book a Taxi - Customer" src="https://github.com/user-attachments/assets/6fb13a27-2c39-4b29-8cce-d0fbbe569b6b" />

<img width="600" height="432" alt="Book a Taxi for Booking # 4- Customer" src="https://github.com/user-attachments/assets/c8ade932-04ac-46f7-86f1-dd550391e835" />

##### **Trip Management:** Monitor real-time booking statuses ($\color{#0000FF}\textsf{'Pending'}$, $\color{#0000FF}\textsf{'Assigned'}$, $\color{#0000FF}\textsf{'In-Progress'}$, $\color{#0000FF}\textsf{'Completed'}$, $\color{#0000FF}\textsf{'Cancelled'}$, review trip history, and cancel upcoming rides with a required cancellation reason.

<img width="600" height="432" alt="My Trips History" src="https://github.com/user-attachments/assets/16818816-8e5b-4e74-b33c-10e3a9089b61" />

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

### 🚕 $\color{#4132CD}\textsf{Driver (Driver Dashboard)}$
##### **Unified Authentication:** Sign in via $\color{#0000FF}\textsf{'LoginView'}$, where $\color{#0000FF}\textsf{'SessionManager'}$ verifies active credentials and routes drivers to their dedicated workspace.


##### **Schedule & Trip Execution:** View assigned schedules including customer contact details, pickup/drop-off points, timeframes, and TTD fare estimates. Start rides, confirm **Cash** or **Local Bank POS (Point of Sale)** card payments, mark trips as $\color{#0000FF}\textsf{'Completed'}$, or report last-minute cancellations. 

##### Login
<img width="600" height="432" alt="Login Driver Devon Maharaj" src="https://github.com/user-attachments/assets/b0b1329a-57a4-4a11-b748-7847481c1951" />

##### Assigned Trip Schedule & Operations
<img width="600" height="432" alt="Mark Trip as Completed" src="https://github.com/user-attachments/assets/6e69a2ec-145d-4be6-b705-583e25b862b6" />

<img width="600" height="432" alt="Confirm Cash Payment" src="https://github.com/user-attachments/assets/c6b49329-8c7f-409a-ae33-63189f1e0bed" />

##### Trip History

<img width="600" height="432" alt="Trip History for Driver" src="https://github.com/user-attachments/assets/c0bf5dfe-8ec2-4ac7-a455-bdb8f2ef9ad9" />

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

### 👨🏻‍💻 $\color{#4132CD}\textsf{Administrator (Administrator Dashboard)}$

##### **User and Fleet Management:**Sign in with elevated privileges to register Customer, Driver (including vehicle model, license plate, and driver's license number), or Administrator accounts with RBAC, and activate or suspend accounts.

##### **Conflict-Free Dispatching:**Assign available drivers to pending/unassigned bookings. Before saving, $\color{#0000FF}\textsf{'BookingModel's'}$ check driver conflict pads requested trip windows with $\color{#0000FF}\textsf{'BUFFER MINUTES'}$ (**15-minute** turnaround buffer) on both ends and evaluates strict interval intersection to strictly prevent double-booking.

##### **System Governance and Reports:** Create, update, or cancel booking, configure pickup/drop-off location hubs and tariff zone rates, audit immutable, and export monthly operational reports to CSV.

<img width="600" height="432" alt="Admin Dashboard - Overview Tab " src="https://github.com/user-attachments/assets/227dc57c-82b6-4171-a4e7-fc98d616581c" />

##### User and Fleet Tab
<img width="600" height="432" alt="User and Fleet Tab for AdminDashboard" src="https://github.com/user-attachments/assets/c6c543da-9b67-4a0a-b605-0adaca3d00b0" />

##### Dispatch Console Tab
<img width="600" height="432" alt="Dispatch Tab Admin Dashboard" src="https://github.com/user-attachments/assets/79a21a25-74f4-4d2d-854d-5d0083eb9451" />

##### Administrator assigned driver
<img width="600" height="432" alt="Admin Assigned Driver to a Booking with Pending Status" src="https://github.com/user-attachments/assets/3f943fd4-6ef7-476c-aac9-4c782ef55819" />

##### + New Booking Modal
<img width="600" height="432" alt="New Booking" src="https://github.com/user-attachments/assets/4738ae0e-71f1-43d3-b38d-ecbf8246b54e" />

##### ReportTab

<img width="600" height="432" alt="Reports Tab for Administrator" src="https://github.com/user-attachments/assets/2b8d639b-b230-4c5e-8c39-f59d8a5702ed" />

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🌟 $\color{#3421B0}\textsf{Additional Features}$

##### Beyond the baseline dispatch functionality, sever enhancement were engineered to strengthen usability, pricing transparency, and governance:

##### **Dual-Mode Location Selector ($\color{#0000FF}\textsf{'SearchableLocationBox'}$):** Combines cascading $\color{#0000FF}\textsf{'Zone -> City/Town -> Street'}$ dropdowns with a custom type-ahead search widget filtering in real time.

##### **7-Zone Tariff Engine ($\color{#0000FF}\textsf{'FareCalculator'}$:**Computes accurate **TT\$** fares via a $\color{#0000FF}\textsf{'7x7'}$ tariff matrix, applying same-area discounts, remote location hub surcharges, and **Tobago (Zone 7) intra-island boundary validation**.

##### **In-Taxi POS Support and Governance ($\color{#0000FF}\textsf{'ReportModel'}$, $\color{#0000FF}\textsf{'ReportExporter'}$):** Supports Local Bank POS card payments (**LINX / Visa / Mastercard**), logs all critical state transitions in an immutable $\color{#0000FF}\textsf{'audit logs'}$ table, and exports monthly reports to **UTF-8 CSV**.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🛠️ $\color{#3421B0}\textsf{Technical Stack}$
| Layer / Category | Technology / Package | Source | Purpose |
| :--- | :--- | :--- | :--- | 
| **Development Environment** | **Visual Studio Code (VS Code) | IDE | Code editing, integrated terminal, debugging, running 'unittest' |
| **Language** | Python '3.13.15' | Core runtime | Application logic and Model-View-Controller architecture |
| **GUI Frameworks** | tkinter | Python Standard Library | Base windowing and event loop |
| ** Modern UI** | customkkinter '5.2.0' | requirements.txt | Modern dark-mode widgets , glassmorphism cards, and styling | 
| **Imaging & Graphics** | Pillow '10.0.0'| requirements.txt | Loading and scaling images (e.g., tbs_login.jpg) | 
| **Database** | sqlite3 | Python Standard Library | Local relational database and foreign key enforcement |
| **Database Inspection Tool** | SQLite Viewer | VS Code Extension | Inspecting tables, schemas, and live records in the 'taxi_booking.db' file |
| **Logging and Config** | 'logging' / JSON | Python Standard Library | Base desktop windowing and event loop |
| **Testing Framework (Built-in)** | 'unittest' | Python Standard Library | Automated unit and integrated test suite for 'test_booking_workflows.py' file |

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🔄 $\color{#3421B0}\textsf{Prerequisites}$ 

##### Please view the $\color{#0000FF}\textsf{'requirements.txt'}$ file for the $\color{#0000FF}\textsf{'pip'}$ (Python packing installer) for:

##### 1. CustomTkinter 
##### 2. Pillow
##### 3. Unittest

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


## 🖥️ $\color{#3421B0}\textsf{Usage}$

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 🧪 $\color{#3421B0}\textsf{Running Tests}$

##### Key Test Cases (reference: test_booking_workflows.py, requirements.txt) 
<img width="600" height="450" alt="image" src="https://github.com/user-attachments/assets/7e65b259-985c-4a0a-ae57-1a66532240b1" />


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## 📁 $\color{#3421B0}\textsf{Project Structure}$

