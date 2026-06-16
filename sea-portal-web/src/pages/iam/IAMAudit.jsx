import React,{useEffect,useState} from "react";
import axios from "axios";
import DataTable from "../../components/common/DataTable";
import {fmt} from "../../utils/format";
export default function IAMAudit(){
  const[events,setEvents]=useState([]);const[loading,setLoading]=useState(true);
  useEffect(()=>{const a=JSON.parse(localStorage.getItem("sea-auth")||"{}");const token=a?.state?.token;axios.get("http://localhost:8095/api/v1/audit",{headers:{Authorization:`Bearer ${token}`}}).then(r=>setEvents(r.data.events||[])).catch(()=>{}).finally(()=>setLoading(false));},[]);
  const cols=[{key:"event_type",label:"Événement",render:v=><code className={`text-xs ${v.includes("FAILURE")||v.includes("LOCKOUT")?"text-red-400":"text-purple-300"}`}>{v}</code>},{key:"actor",label:"Acteur"},{key:"resource",label:"Ressource"},{key:"outcome",label:"Résultat",render:v=><span className={`text-xs px-2 py-0.5 rounded-full ${v==="success"?"bg-green-500/20 text-green-400":"bg-red-500/20 text-red-400"}`}>{v}</span>},{key:"ip_address",label:"IP"},{key:"timestamp",label:"Date",render:v=>fmt.date(v)}];
  const fails=events.filter(e=>e.outcome==="failure").length;
  return(<div className="p-6 space-y-6"><div className="flex items-center justify-between"><h1 className="text-2xl font-bold text-white">📋 Journal d'audit RGPD</h1><span className="text-xs bg-purple-500/20 text-purple-300 px-3 py-1.5 rounded-lg">ANSIP Togo · Loi n°2019-014 · RGPD Art.30</span></div><div className="grid grid-cols-3 gap-4">{[{l:"Total événements",v:events.length,c:"text-white"},{l:"Échecs auth",v:fails,c:"text-red-400"},{l:"Taux échec",v:`${events.length?((fails/events.length)*100).toFixed(1):0}%`,c:"text-orange-400"}].map(c=>(<div key={c.l} className="bg-white/5 border border-white/10 rounded-xl p-4"><div className="text-white/50 text-sm">{c.l}</div><div className={`text-2xl font-bold mt-1 ${c.c}`}>{c.v}</div></div>))}</div><DataTable columns={cols} rows={events} loading={loading} emptyMessage="Journal vide"/></div>);
}
