import React, { useCallback, useEffect, useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { HomeDashboard } from "./pages/HomeDashboard";
import { LiveMonitor } from "./pages/LiveMonitor";
import { DriverAlerts } from "./pages/DriverAlerts";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { ModelCentre } from "./pages/ModelCentre";
import { SettingsPage } from "./pages/SettingsPage";
import { api } from "./services/api";

export default function App() {
  const [health, setHealth] = useState(null);
  const [backendOnline, setBackendOnline] = useState(false);
  const [activeAlertsCount, setActiveAlertsCount] = useState(0);

  const checkHealth = useCallback(async () => {
    try {
      const h = await api.getHealth();
      setHealth(h);
      setBackendOnline(h?.status === "ok");
      const al = await api.getAlerts(25);
      const unacked = (al.alerts || []).filter((a) => !a.acknowledged).length;
      setActiveAlertsCount(unacked);
    } catch {
      setBackendOnline(false);
    }
  }, []);

  useEffect(() => {
    checkHealth();
    const timer = setInterval(checkHealth, 8000);
    return () => clearInterval(timer);
  }, [checkHealth]);

  return (
    <BrowserRouter>
      <Layout backendOnline={backendOnline} activeAlertsCount={activeAlertsCount}>
        <Routes>
          <Route
            path="/"
            element={<HomeDashboard health={health} backendOnline={backendOnline} />}
          />
          <Route path="/monitor" element={<LiveMonitor />} />
          <Route path="/alerts" element={<DriverAlerts />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/models" element={<ModelCentre />} />
          <Route
            path="/settings"
            element={<SettingsPage backendOnline={backendOnline} onRefreshHealth={checkHealth} />}
          />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
