import React from "react";
import {NavLink,Routes,Route} from "react-router-dom";
import IAMDashboard from "./IAMDashboard";
import IAMUsers from "./IAMUsers";
import IAMRoles from "./IAMRoles";
import IAMApiKeys from "./IAMApiKeys";
import IAMMfa from "./IAMMfa";
import IAMAudit from "./IAMAudit";
const T=[{to:"/iam",l:"Dashboard",i:"🛡️",e:true},{to:"/iam/users",l:"Utilisateurs",i:"👥"},{to:"/iam/roles",l:"Rôles RBAC",i:"🔑"},{to:"/iam/apikeys",l:"API Keys",i:"🗝️"},{to:"/iam/mfa",l:"MFA TOTP",i:"🔐"},{to:"/iam/audit",l:"Journal RGPD",i:"📋"}];
export default function IAMPortal(){return(<div className="flex h-screen bg-gray-950 overflow-hidden"><div className="w-64 min-h-screen bg-purple-950/30 border-r border-purple-500/20 flex flex-col"><div className="p-5 border-b border-purple-500/20"><div className="text-xl font-bold text-white">🛡️ IAM Service</div><div className="text-xs text-purple-300/60 mt-1">JWT · RBAC · MFA TOTP</div></div><nav className="flex-1 p-3 space-y-1">{T.map(t=><NavLink key={t.to} to={t.to} end={t.e} className={({isActive})=>`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition-all ${isActive?"bg-purple-500/20 text-purple-300 font-medium":"text-white/60 hover:text-white hover:bg-white/5"}`}><span>{t.i}</span><span>{t.l}</span></NavLink>)}</nav><div className="p-3 border-t border-purple-500/20 text-xs text-purple-300/40 px-4">JWT HS256 · Vault · RGPD</div></div><main className="flex-1 overflow-y-auto"><Routes><Route index element={<IAMDashboard/>}/><Route path="users" element={<IAMUsers/>}/><Route path="roles" element={<IAMRoles/>}/><Route path="apikeys" element={<IAMApiKeys/>}/><Route path="mfa" element={<IAMMfa/>}/><Route path="audit" element={<IAMAudit/>}/></Routes></main></div>);}
