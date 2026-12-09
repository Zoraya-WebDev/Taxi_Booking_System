# $\color{#3421B0}\textsf{Taxi Booking System (Street Wise Taxi App)}$  🚖 

##### A centralized, role-based desktop application built with **Python 3.13.15**, **Tkinter**, **CustomTkinter**, and **SQLite3**
##### Engineered for **Trinidad and Tobago** 🇹🇹 transit operations, the TBS automates taxi reservations, taxi driver allocation and dispatch administration 
<img width="1839" height="906" alt="Customer Log In" src="https://github.com/user-attachments/assets/1ed22fcd-e3fa-4e58-982b-49950e129316" />


## 🌟 $\color{#3421B0}\textsf{Key Features by User Role}$

### 👨‍💼 $\color{#4132CD}\textsf{Customer (Customer Dashboard)}$
##### 
#####
##### Book a Taxi
<img width="2560" height="1346" alt="Book a Taxi - Customer" src="https://github.com/user-attachments/assets/6fb13a27-2c39-4b29-8cce-d0fbbe569b6b" />
<img width="2560" height="1332" alt="Book a Taxi for Booking # 4- Customer" src="https://github.com/user-attachments/assets/c8ade932-04ac-46f7-86f1-dd550391e835" />

##### My Trips History Tab
<img width="2560" height="1329" alt="My Trips History" src="https://github.com/user-attachments/assets/16818816-8e5b-4e74-b33c-10e3a9089b61" />


### 🚕 $\color{#4132CD}\textsf{Driver (Driver Dashboard)}$

### 👨🏻‍💻 $\color{#4132CD}\textsf{Administrator (Administrator Dashboard)}$

##### Overview Tab
<img width="2560" height="1344" alt="Admin Dashboard - Overview Tab " src="https://github.com/user-attachments/assets/227dc57c-82b6-4171-a4e7-fc98d616581c" />

##### User and Fleet Tab
<img width="2560" height="1382" alt="User and Fleet Tab for AdminDashboard" src="https://github.com/user-attachments/assets/c6c543da-9b67-4a0a-b605-0adaca3d00b0" />

##### Dispatch Console Tab
<img width="2560" height="1381" alt="Dispatch Tab Admin Dashboard" src="https://github.com/user-attachments/assets/79a21a25-74f4-4d2d-854d-5d0083eb9451" />

##### Administrator assigned driver
<img width="2559" height="1382" alt="Admin Assigned Driver to a Booking with Pending Status" src="https://github.com/user-attachments/assets/3f943fd4-6ef7-476c-aac9-4c782ef55819" />

##### + New Booking Modal
<img width="1005" height="1263" alt="New Booking" src="https://github.com/user-attachments/assets/4738ae0e-71f1-43d3-b38d-ecbf8246b54e" />

##### ReportTab

<img width="2558" height="1383" alt="Reports Tab for Administrator" src="https://github.com/user-attachments/assets/2b8d639b-b230-4c5e-8c39-f59d8a5702ed" />


## 🌟 $\color{#3421B0}\textsf{Additional Features}$


## 🗃️ $\color{#3421B0}\textsf{Architecture and Engineering}$ 
##### Developed using an **Iterative Software Development Lifecycle (SDLC)**, the TBS follows the **Model-View-Controller (MVC)** architectural pattern to strictly separate GUI rendering, business rules, and relational data persistence of the Street Wise Taxi App. This is so the program is easier to test, read, and maintain.

##### *Start up and Database ($\color{#0000FF}\textsf{'main.py'}$, $\color{#0000FF}\textsf{'database/'}$): ** Initializes structured logging, enforces (with $\color{#0000FF}\textsf{'PRAGMA foreign}\_\textsf{keys=ON'}$ ) via $\color{#0000FF}\textsf{'DatabaseConnection'}$, and runs idempotent database seeding via $\color{#0000FF}\textsf{'DatabaseSchemaManager'}$, ($\color{#0000FF}\textsf{'data/taxi}\_\{booking.db'}$ is auto-created at runtime.
##### *Model ($\color{#0000FF}\textsf{'models/'}$:**Six(6) model classes encapsulate parameterized SQLite CRUD queries across $\color{#0000FF}\textsf{users}$, $\color{#0000FF}\textsf{drivers}$, $\color{#0000FF}\textsf{bookings}$, $\color{#0000FF}\textsf{locations}$, and $\color{#0000FF}\textsf{reports}$.
##### *View ($\color{#0000FF}\textsf{'views/'}$): ** Built with Tkinter, CustomTkinter, and Pillow to abstract raw SQLite queries behind dedicated role-specific dashboards ($\color{#0000FF}\textsf{'LoginView'}$, $\color{#0000FF}\textsf{'CustomerDashboard'}$, $\color{#0000FF}\textsf{'DriverDashboard'}$, $\color{#0000FF}\textsf{'AdminDashboard'}$).



## 🛠️ $\color{#3421B0}\textsf{Technical Stack}$


## 🔄 $\color{#3421B0}\textsf{Prerequisites}$ 


## 🖥️ $\color{#3421B0}\textsf{Usage}$


## 🧪 $\color{#3421B0}\textsf{Running Tests}$


## 📁 $\color{#3421B0}\textsf{Project Structure}$
## Project Structure
