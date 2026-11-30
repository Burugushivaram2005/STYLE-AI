
# STYLE AI – AI-Powered E-Commerce Recommendation System

## Project Overview

STYLE AI is an AI-powered fashion e-commerce website developed using Python, Flask, MySQL, HTML, CSS and JavaScript.

It allows customers to explore clothing products, add products to their shopping cart, place demo orders and receive personalized product recommendations.

## Features

- Customer Registration and Login
- 50 Fashion Products
- Five Product Categories:
  - T-Shirts
  - Shirts
  - Jeans
  - Dresses
  - Shoes
- Product Search and Category Filtering
- Shopping Cart
- Checkout and Demo Order Placement
- AI-Based Product Recommendations
- Personalized Recommendations
- Admin Login and Dashboard
- Admin Product Management
- Customer Order Management
- Order Status Updates

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web framework |
| MySQL | Database |
| HTML | Website structure |
| CSS | Website design |
| JavaScript | Frontend functionality |
| AI/ML | Product recommendation system |

## Project Structure

```text
AI_Ecommerce_Recommendation/
│
├── app.py
├── config.py
├── create_admin.py
├── .env
│
├── models/
│   ├── recommendation.py
│   └── test_recommendation.py
│
├── templates/
│   ├── index.html
│   ├── recommendations.html
│   ├── personalized.html
│   ├── cart.html
│   ├── checkout.html
│   ├── admin_login.html
│   ├── admin_dashboard.html
│   ├── admin_products.html
│   ├── admin_add_product.html
│   ├── admin_edit_product.html
│   └── admin_orders.html
│
├── static/
│   └── style.css
│
├── dataset/
├── database/
├── notebooks/
└── tests/
```

## Installation and Setup

### 1. Clone the Project

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### 2. Open the Project Folder

```bash
cd AI_Ecommerce_Recommendation
```

### 3. Create Virtual Environment

```bash
python -m venv venv
```

### 4. Activate Virtual Environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install Required Packages

```bash
pip install flask mysql-connector-python python-dotenv
```

### 6. Configure Database

Create a MySQL database named:

```sql
CREATE DATABASE style_ai;
```

Configure your database connection details in a local `.env` file.

Example:

```text
DB_HOST=localhost
DB_USER=your_mysql_username
DB_PASSWORD=your_mysql_password
DB_NAME=style_ai
```

Never upload your `.env` file or database password to GitHub.

### 7. Run the Application

```bash
python app.py
```

Open your browser:

http://127.0.0.1:5000

## AI Recommendation System

STYLE AI uses product information and customer interactions to generate product recommendations.

The system includes:

- Content-Based Filtering
- Collaborative Filtering
- Hybrid Recommendation Approach
- Similar Product Recommendations

## Future Enhancements

- Online Payment Gateway
- Cloud Deployment using AWS
- Improved Product Image Management
- Advanced Recommendation Models
- Customer Reviews and Ratings

## Project Purpose

This project was developed as an educational AI & ML e-commerce application to demonstrate web development, database integration and recommendation systems.

## Author

Developed as a B.Tech AI & ML project.
