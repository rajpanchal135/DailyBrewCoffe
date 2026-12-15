import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import NavBar from "./components/NavBar.jsx";
import Chat from "./pages/Chat.jsx";
import Eval from "./pages/Eval.jsx";
import Orders from "./pages/Orders.jsx";
import Products from "./pages/Products.jsx";
import Tickets from "./pages/Tickets.jsx";

export default function App() {
  return (
    <div className="app-shell">
      <NavBar />
      <main className="main-container">
        <Routes>
          <Route path="/" element={<Navigate to="/chat" replace />} />
          <Route path="/products" element={<Products />} />
          <Route path="/chat" element={<Chat />} />
          <Route path="/eval" element={<Eval />} />
          <Route path="/orders" element={<Orders />} />
          <Route path="/tickets" element={<Tickets />} />
        </Routes>
      </main>
    </div>
  );
}
