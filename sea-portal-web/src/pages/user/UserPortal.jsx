import React from "react";
import {Routes,Route} from "react-router-dom";
import Sidebar from "../../components/common/Sidebar";
import UserDashboard from "./UserDashboard";
import UserAlerts from "./UserAlerts";
import UserAI from "./UserAI";
import UserPredictions from "./UserPredictions";
import UserMarket from "./UserMarket";
import UserReports from "./UserReports";
import UserProfile from "./UserProfile";
export default function UserPortal(){return(<div className="flex h-screen bg-gray-950 overflow-hidden"><Sidebar variant="user"/><main className="flex-1 overflow-y-auto"><Routes><Route index element={<UserDashboard/>}/><Route path="alerts" element={<UserAlerts/>}/><Route path="ai" element={<UserAI/>}/><Route path="predictions" element={<UserPredictions/>}/><Route path="market" element={<UserMarket/>}/><Route path="reports" element={<UserReports/>}/><Route path="profile" element={<UserProfile/>}/></Routes></main></div>);}
