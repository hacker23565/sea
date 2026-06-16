import React from "react";
import {useGlobalKPIs} from "../../hooks/useKPIs";
import {useAlertStore} from "../../store/alertStore";
import StatCard from "../../components/common/StatCard";
import PRChart from "../../components/charts/PRChart";
import AlertsDonut from "../../components/charts/AlertsDonut";
import AlertBadge from "../../components/common/AlertBadge";
import {fmt} from "../../utils/format";
const DEMO=[...Array(7)].map((_,i)=>({time:`2025-01-${String(i+1).padStart(2,"0")}T12:00:00Z`,pr_local:0.84+Math.random()*0.08}));
export default function AdminDashboard(){
  const{data:k,isLoading}=useGlobalKPIs();const{stats}=useAlertStore();const s=k?.site_stats;
  return(<div className="p-6 space-y-6"><div className="flex items-center justify-between"><div><h1 className="text-2xl font-bold text-white">⚡ Tableau de bord</h1><p className="text-white/50 text-sm">Smart Energy Africa — Lomé · {new Date().toLocaleDateString("fr-FR")}</p></div><div className="flex items-center gap-2"><div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"/><span className="text-green-400 text-sm">Opérationnel</span></div></div>
  {!isLoading&&<div className="grid grid-cols-2 md:grid-cols-4 gap-4"><StatCard title="Sites actifs" value={s?.active_sites??47} icon="🗺️" color="green" trend={2.1}/><StatCard title="Puissance totale" value={s?.total_kw??284} unit="kW" icon="⚡" color="blue" trend={-1.3}/><StatCard title="PR moyen" value={s?fmt.pct(s.avg_pr):"86.8%"} icon="📊" color="purple" subtitle="IEC 61724-1"/><StatCard title="Revenus marché" value={`${s?.market_rev??124}€`} icon="💰" color="yellow" trend={5.4}/></div>}
  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">{["CRITICAL","HIGH","WARNING","INFO"].map(sv=>(<div key={sv} className="flex items-center gap-3 bg-white/5 rounded-xl p-4 border border-white/10"><AlertBadge severity={sv} small/><span className="text-2xl font-bold text-white">{stats[sv]??0}</span></div>))}</div>
  <div className="grid grid-cols-1 lg:grid-cols-3 gap-6"><div className="lg:col-span-2"><PRChart data={DEMO}/></div><AlertsDonut data={k?.alerts||stats}/></div></div>);
}
