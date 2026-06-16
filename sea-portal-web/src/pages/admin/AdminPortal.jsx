import React from "react";
import {Routes,Route} from "react-router-dom";
import Sidebar from "../../components/common/Sidebar";
import AdminDashboard from "./AdminDashboard";
import AdminSites from "./AdminSites";
import AdminDevices from "./AdminDevices";
import AdminRules from "./AdminRules";
import AdminAlerts from "./AdminAlerts";
import AdminAI from "./AdminAI";
import AdminMarket from "./AdminMarket";
import AdminOTA from "./AdminOTA";
import AdminAudit from "./AdminAudit";
export default function AdminPortal(){return(<div className="flex h-screen bg-gray-950 overflow-hidden"><Sidebar variant="admin"/><main className="flex-1 overflow-y-auto"><Routes><Route index element={<AdminDashboard/>}/><Route path="sites" element={<AdminSites/>}/><Route path="devices" element={<AdminDevices/>}/><Route path="rules" element={<AdminRules/>}/><Route path="alerts" element={<AdminAlerts/>}/><Route path="ai" element={<AdminAI/>}/><Route path="market" element={<AdminMarket/>}/><Route path="ota" element={<AdminOTA/>}/><Route path="audit" element={<AdminAudit/>}/></Routes></main></div>);}
