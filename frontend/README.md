# NexDesk - Help Desk Pro

A production-grade help desk application built with React 18, Vite, and FastAPI.

## Features

✅ **Role-Based Access Control** - Customer, Agent, Engineer, Manager roles  
✅ **AI-Powered Ticket Classification** - Automatic severity detection  
✅ **Real-Time Ticket Management** - Full CRUD with status workflows  
✅ **SLA Monitoring** - Track and report SLA breaches  
✅ **Analytics Dashboard** - Comprehensive metrics and charts  
✅ **Feedback System** - Customer satisfaction ratings  
✅ **Dark Mode** - Beautiful UI with theme switching  

## Tech Stack

- **Framework**: React 18 with Vite
- **Language**: JavaScript (JSX)
- **Styling**: Tailwind CSS
- **Routing**: React Router v6
- **Icons**: Lucide React
- **Charts**: Recharts
- **Notifications**: Sonner

## Project Structure

src/
├── lib/ # Core utilities & contexts
│ ├── utils.js
│ ├── mock-data.js # API integration layer
│ ├── theme-context.jsx
│ └── auth-context.jsx
├── components/ # Reusable components
│ ├── ui/ # Base UI components
│ ├── layout/ # Layout components
│ └── ... # App-specific components
├── pages/ # Page components
│ ├── LoginPage.jsx
│ ├── DashboardPage.jsx
│ ├── CreateTicketPage.jsx
│ └── ...
├── App.jsx # Main router
├── main.jsx # React entry point
└── index.css # Global styles

## Installation

1. **Install dependencies**: