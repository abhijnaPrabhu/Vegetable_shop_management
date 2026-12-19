# 🌱 VeggieMart — Vegetable Shop Management System

VeggieMart is a full-stack, QR-based vegetable ordering and shop management application designed for local vegetable retailers. It simplifies customer ordering, daily inventory management and order processing while collecting transactional data for future business analytics.

## Problem Statement

Traditional vegetable shops often rely on manual order collection, handwritten records and verbal communication. This can lead to inefficient order processing, difficulty managing daily availability and limited visibility into historical sales.

VeggieMart provides a digital solution that simplifies these operations for both customers and shop administrators.

## Features

### Customer

- Simple entry using name and locality, without account registration.
- Browse vegetables and fruits available today.
- Real-time product search.
- Product photographs and responsive product cards.
- Shopping cart with quantity and unit selection.
- Automatic price calculations.
- Order submission and unique order confirmation number.

### Administrator

- Password-based authentication.
- Email OTP-based password recovery.
- Password change and recovery email management.
- Add, edit, activate and deactivate vegetables.
- Search and filter registered vegetables.
- Manage daily prices and product availability.
- Search and filter daily stock.
- Process incoming orders in chronological order.
- Manage Pending, Preparing and Completed order statuses.
- View purchase history using daily, weekly and monthly filters.
- Monitor total orders, revenue and average order value.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application and business logic |
| NiceGUI | Interactive web interface |
| SQLite | Relational database |
| CSS | Responsive UI styling |
| SMTP | Email OTP delivery |
| Git and GitHub | Version control |

## Application Workflow

### Customer Workflow

Scan QR Code (planned) → Enter Name and Place → Browse Available Products → Add to Cart → Submit Order → Order Confirmation

### Admin Workflow

Admin Login → Manage Vegetables and Daily Stock → View Incoming Orders → Prepare Orders → Mark Completed → Review Purchase History

## Database Design

The application uses a relational SQLite database to manage:

- Vegetable information
- Daily prices and availability
- Customer names and localities
- Order timestamps and statuses
- Individual order items
- Historical purchase prices and quantities
- Administrator authentication and OTP records

Each order is linked to its individual purchased items, preserving transactional information for future data analysis.

## Security Features

- Password hashing with salts.
- Email OTP expiration and verification limits.
- Login and OTP request rate limiting.
- Session invalidation following password changes and resets.
- Protected administrator pages and operations.
- Environment-based secret configuration.

Sensitive configuration files and private database records are excluded from version control.

## Project Structure

```text
vegetable_shop/
├── main.py
├── database.py
├── email_service.py
├── requirements.txt
├── README.md
├── .gitignore
└── static/
    ├── style.css
    └── images/
```

## Installation and Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/abhijnaPrabhu/Vegetable_shop_management.git
cd Vegetable_shop_management
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file containing the required application secrets, administrator setup key and SMTP configuration.

Never commit this file to GitHub.

### 5. Run the application

```bash
python main.py
```

Open `http://localhost:8080` in your browser.

## Future Enhancements

- Public deployment and QR code-based customer access.
- Real-world transactional data collection.
- Exploratory data analysis (EDA).
- Sales analytics and revenue visualization.
- Location-based demand analysis.
- Market basket analysis.
- Vegetable demand forecasting.
- Administrator-managed product image uploads.

Advanced analytics will be developed after sufficient genuine transactional data has been collected.

## Project Status

Core application development is complete. Production deployment and real-world shop integration are planned as the next phase.
