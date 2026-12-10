import React, { createContext, useCallback, useContext, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { apiRequest } from "../api";

const CartContext = createContext(null);

const sessionSnapshot = () => Boolean(localStorage.getItem('access') || localStorage.getItem('access_token'));
const subscribe = (fn) => {
  window.addEventListener('session:changed', fn);
  window.addEventListener('storage', fn);
  return () => {
    window.removeEventListener('session:changed', fn);
    window.removeEventListener('storage', fn);
  };
};
export const useSignedIn = () => useSyncExternalStore(subscribe, sessionSnapshot);

export const CartProvider = ({ children }) => {
  const [totalItems, setTotalItems] = useState(0);

  const signedIn = useSignedIn();
  const generation = useRef(0);
  const refreshCart = useCallback(async () => {
    const request = ++generation.current;
    if (!signedIn) { setTotalItems(0); return; }
    try {
      const data = await apiRequest('/cart/');
      if (request === generation.current) setTotalItems(data.total_items || 0);
    } catch {
      if (request === generation.current) setTotalItems(0);
    }
  }, [signedIn]);

  useEffect(() => {
    refreshCart();
  }, [refreshCart]);

  useEffect(() => {
    const handleUpdate = () => refreshCart();
    window.addEventListener("cart:updated", handleUpdate);
    return () => window.removeEventListener("cart:updated", handleUpdate);
  }, [refreshCart]);

  return (
    <CartContext.Provider value={{ signedIn, totalItems, refreshCart }}>
      {children}
    </CartContext.Provider>
  );
};

export const useCart = () => {
  const ctx = useContext(CartContext);
  if (!ctx) throw new Error("useCart must be used inside <CartProvider>");
  return ctx;
};