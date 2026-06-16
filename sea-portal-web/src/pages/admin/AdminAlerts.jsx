import React,{useState,useEffect} from "react";
import {analyticsApi} from "../../utils/api";
import AlertBadge from "../../components/common/AlertBadge";
import DataTable from "../../components/common/DataTable";
import {fmt} from "../../utils/format";
export default function AdminAlerts(){
  const[alerts,setAlerts]=useState([]);const[loading,setLoading]=useState(true);
  useEffect(()=>{analyticsApi.get("/api/v1/monitoring/alerts/global").then(r=>setAlerts(r.data.alerts||[])).catch(()=>{}).finally(()=>setLoading(false));},[]);
  const stats={CRITICAL:alerts.filter(a=>a.severity==="CRITICAL").length,HIGH:alerts.filter(a=>a.severity==="HIGH").length,WARNING:alerts.filter(a=>a.severity==="WARNING").length,INFO:alerts.filter(a=>a.severity==="INFO").length};
  const cols=[{key:"severity",label:"Sévérité",render:v=><AlertBadge severity={v} small/>},{key:"site_id",label:"Site"},{key:"module",label:"Module"},{key:"message",label:"Message"},{key:"value",label:"Valeur",render:(v,r)=>`${fmt.num(v,2)} ${r.unit||""}`},{key:"norm",label:"Norme"},{key:"timestamp",label:"Date",render:v=>fmt.date(v)}];
  return(<div className="p-6 space-y-6"><h1 className="text-2xl font-bold text-white">🚨 Alertes — Plateforme</h1><div className="grid grid-cols-4 gap-3">{["CRITICAL","HIGH","WARNING","INFO"].map(sv=>(<div key={sv} className="bg-white/5 border border-white/10 rounded-xl p-3 flex items-center justify-between"><AlertBadge severity={sv} small/><span className="text-xl font-bold text-white">{stats[sv]}</span></div>))}</div><DataTable columns={cols} rows={alerts} loading={loading} emptyMessage="✅ Aucune alerte"/></div>);
}
