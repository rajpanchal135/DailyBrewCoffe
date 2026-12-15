import React from "react";
import { NavLink } from "react-router-dom";

function CoffeeLogo() {
  return (
    <svg width="36" height="36" viewBox="0 0 64 64" aria-hidden="true">
      <defs>
        <linearGradient id="navLogoGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#4f46e5" />
          <stop offset="100%" stopColor="#7c3aed" />
        </linearGradient>
      </defs>
      <rect width="64" height="64" rx="16" fill="url(#navLogoGrad)" />
      <path d="M18 26h22v12a11 11 0 0 1-22 0V26z" fill="#ffffff" />
      <path
        d="M40 28h5a4.5 4.5 0 0 1 0 9h-5"
        fill="none"
        stroke="#ffffff"
        strokeWidth="3.2"
        strokeLinecap="round"
      />
      <path
        d="M24 19c0-3 3.5-3.5 3.5-6.5M32 19c0-3 3.5-3.5 3.5-6.5"
        fill="none"
        stroke="#67e8f9"
        strokeWidth="2.8"
        strokeLinecap="round"
      />
    </svg>
  );
}

export default function NavBar() {
  return (
    <header className="navbar">
      <div className="brand">
        <CoffeeLogo />
        <div>
          <span>Daily Brew Support Suite</span>
          <span className="brand-sub">Brew Buddy AI &amp; WISMO Operations</span>
        </div>
      </div>
      <div className="nav-right">
        <nav className="nav-links">
          <NavLink to="/products">Products</NavLink>
          <NavLink to="/chat">Chat</NavLink>
          <NavLink to="/eval">Eval</NavLink>
          <NavLink to="/orders">Orders</NavLink>
          <NavLink to="/tickets">Tickets</NavLink>
        </nav>
      </div>
    </header>
  );
}
